"""TA lead replay: the Paldea map opens in Paldea through the release launch path on the selected host (mh-25).

The env is what a release install seals: W21_launch.declared() switches + W21_launch.map_env(host manifest) (bb-map-travel
renderer/pad/live-player; no LARECOMP_SP_MAP on a host without sp-map) + the Lumiose/Paldea atlas paths (the release
layer binds them under host/map when staged). Arrival is RW_qa's verified W4 Paldea route (SP_qa.CASES), map opened with
PLUS, closed with B. Readback: own atlas bound while open and one [bb-map-pin] sample; captures for the lead's review.

  python -B TA_qa.py --specs      write TA_map-pal-a01{,-spec}.json + D:/Games/Paldea/temp/ta-new-specs.txt
  python -B TA_qa.py <plan.json>  lead only (native)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import MH_module_run as mh  # noqa: E402
import SP_qa as sp  # noqa: E402

HERE = Path(__file__).resolve().parent
HOST = 'mh-25'
LABEL = 'ta-mp-a01'
OPEN, CLOSE, STOP = 6200, 7600, 8200
CAPTURES = [3300, 5600, 6500, 7000, 7400]


def env_for():
    import W21_launch
    import za_map_region_render as render
    env, _ = W21_launch.declared()
    env = dict(env, **W21_launch.map_env(W21_launch.host_manifest(HOST)))
    import TC_map_atlas as tc   # TC: the release atlases are the W21 tc-map-atlas stage (host/map/<region>.bc1)
    tc.check(tc.REFERENCE_OUT)
    env[render.ASSET_ENV[1]] = str(tc.REFERENCE_OUT / tc.MAP_DIR / 'lumiose.bc1')
    env[render.ASSET_ENV[2]] = str(tc.REFERENCE_OUT / tc.MAP_DIR / 'paldea.bc1')
    return env


def generate():
    area, region, xyz = sp.CASES['paldea']
    slot = 'paldea-unified-za-' + LABEL
    mh.require(not (mh.QA / LABEL).exists() and not (mh.PRIVATE / 'runs' / slot).exists(), f'Used label {slot}')
    control, spec = HERE / f'TA_{LABEL}.json', HERE / f'TA_{LABEL}-spec.json'
    plan = {'label': LABEL, 'stop_frame': STOP, 'supplied_save_seed': 'lumiose-open-01', 'trace_reads': True,
            'input': f'{sp.ARRIVE},{OPEN}:PLUS:10,{CLOSE}:B:10', 'capture_frames': CAPTURES,
            'w4_area_ingredient': {'area': area, 'travel_position': list(xyz), 'link_readonly_w4_assets': True},
            'ta_map': {'host_label': 'za-' + HOST, 'region': region, 'open': OPEN, 'close': CLOSE}}
    config = {'label': slot,
              'purpose': 'Hidden muted Paldea map in Paldea on mh-25 via the W21 release launch env: atlas bound while the '
                         'map is open and a Player pin. Review captures for registration.',
              'cwd': HERE.as_posix(), 'timeout_seconds': 1200,
              'command': [Path(sys.executable).as_posix(), '-B', (HERE / 'TA_qa.py').as_posix(), control.as_posix()]}
    for path, value in ((control, plan), (spec, config)):
        mh.require(len(str(path)) < 260, f'QA path too long: {path}')
        raw = json.dumps(value, indent=2) + '\n'
        if path.is_file():
            mh.require(path.read_text(encoding='utf-8') == raw, f'Existing TA plan differs: {path}')
        else:
            with path.open('x', encoding='utf-8') as stream:
                stream.write(raw)
    return [spec.as_posix()]


def readback(plan, directory):
    body = (directory / 'game.log').read_text(encoding='utf-8', errors='replace')
    region, lo, hi = plan['ta_map']['region'], plan['ta_map']['open'] + 60, plan['ta_map']['close']
    mh.require('[sp-map] installed' not in body, 'sp-map must not be active on mh-25')
    bound = [int(f) for f, a, b, s in sp.RENDER.findall(body) if s == 'bound' and int(a) == region and int(b) == region and lo <= int(f) < hi]
    pins = [int(f) for f, _, _ in sp.PIN.findall(body) if lo <= int(f) < hi]
    mh.require(bound and pins, f'map not bound on the Paldea page with a pin: bound={len(bound)} pins={len(pins)}')
    import TC_map_atlas as tc
    atlas = {r: tc.EXPECTED[r][1] for r in ('lumiose', 'paldea')}   # sha256 the stage was validated against
    return {'atlas_sha256': atlas, 'region': region, 'bound_frames': len(bound), 'pin_samples': len(pins), 'native_visual_review': 'pending'}


def replay(path):
    from types import SimpleNamespace
    from za_w4_area_layer import mount as mount_world
    import W21_host
    plan = json.loads(path.read_bytes())
    out = mh.QA / plan['label']
    host = W21_host.select_host()['job']
    mh.require(host == HOST and plan['ta_map']['host_label'] == 'za-' + HOST and not out.exists() and
               not (mh.PRIVATE / 'runs' / ('paldea-unified-za-' + plan['label'])).exists(),
               f'selected host {host} or fresh label mismatch')
    env = env_for()
    for key, value in env.items():
        mh.require(not value.endswith('.bc1') or Path(value).is_file(), f'{key}: missing private atlas {value}')
    mh.HOST_JOB, mh.HOST_DIR = HOST, 'za-' + HOST
    scope = mh.runner(env)
    original = scope['import_module']
    scope['LAYERS']['w4_area_ingredient'] = 'TA_private_mount'
    scope['import_module'] = lambda name: SimpleNamespace(mount=mount_world) if name == 'TA_private_mount' else original(name)
    mh.require(scope['main'](path) == 0, 'TA hidden map replay failed')
    (out / 'ta-map.json').write_text(json.dumps(readback(plan, out), indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('plan', nargs='?', type=Path)
    parser.add_argument('--specs', action='store_true')
    args = parser.parse_args()
    if args.specs and args.plan is None:
        print('\n'.join(generate()))
    elif args.plan is not None and not args.specs:
        replay(args.plan)
    else:
        parser.error('select --specs or a lead-owned replay plan')
