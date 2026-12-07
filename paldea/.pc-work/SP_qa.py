"""SP lead replays: the map renderer + Player pin in each region on the mh-52 host (sp-map over bb-map-travel).

These are SN's map specs moved onto the MH host and repeated per region (fresh labels, hidden/muted, private save copy
lumiose-open-01, internal scripted input only). Each run arrives in one W4 world (RW_qa's verified arrival route and
positions), opens the map, taps L through every page (Paldea, Kitakami, Blueberry, Lumiose), closes it, and reads back:
  [sp-map] installed 1                         module switch on the exact stock build
  [sp-map-world] world=<n>                     the arrival root classified (1 Paldea, 2 Kitakami, 3 Blueberry)
  [qa-map-region-render] field=<n> viewed=<n>  own region's atlas bound while open, other pages bound after L
  [bb-map-pin]                                 pin only while the own page is shown, none on other pages
Captures are for the lead's visual review (atlas registration, one pin at the arrival point, clean other pages).

  python -B SP_qa.py --specs            write SP_sp-map-{pal,kit,blu}-a01{,-spec}.json + D:/Games/Paldea/temp/sp-new-specs.txt
  python -B SP_qa.py <plan.json>        lead only (native)
Fly rows are not mounted here: SN's fly tables are built on the p1_wrld boot table, so the W4 travel arrival used by
these runs keeps W4's own rows (see BB_map_travel.md "## SP").
"""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import MH_module_run as mh  # noqa: E402

HERE = Path(__file__).resolve().parent
HOST_LABEL = 'mh-52'
MAP_STAGE = mh.PRIVATE / 'chatgpt/SP/map-dlc-01/host'
PALDEA_ATLAS = mh.PRIVATE / 'chatgpt/BB/map-travel-01/host/paldea.bc1'
CASES = {   # RW_qa.CASES arrival positions (W4 area ingredient, verified route); region enum of the renderer
    'paldea': ('p1_wrlv', 1, (2554.7, 67.511, -1023.4)),
    'kitakami': ('p1_dlc1', 2, (1016.15, 100.226, -340.82)),
    'blueberry': ('p1_dlc2', 3, (1577.3, 151.557, -439.75)),
}
ARRIVE = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'   # RW_qa route
OPEN, TAPS, CLOSE = 6200, (6700, 7200, 7700, 8200), 8700
STOP = 9300
CAPTURES = [3300, 5600, 6500, 7000, 7500, 8000, 8500, 9000]
RENDER = re.compile(r'^\[qa-map-region-render\] (\d+) field=(\d+) viewed=(\d+) status=(\w+) ', re.M)
PIN = re.compile(r'^\[bb-map-pin\] (\d+) (-?\d+) (-?\d+)$', re.M)


def env_for():
    import za_map_region_render as render
    import za_map_region_pad as pad
    import za_poco_map_live_player as live
    return {
        'LARECOMP_SP_MAP': '1', render.ENV: '1', pad.ENV: '1', live.ENV: '1', 'LARECOMP_QA_POCO_MAP_DRAW': '1',
        render.ASSET_ENV[1]: str(mh.PRIVATE / f'za-{HOST_LABEL}' / 'lumiose.bc1'),
        render.ASSET_ENV[2]: str(PALDEA_ATLAS),
        'LARECOMP_QA_MAP_ATLAS_KITAKAMI': str(MAP_STAGE / 'kitakami.bc1'),
        'LARECOMP_QA_MAP_ATLAS_BLUEBERRY': str(MAP_STAGE / 'blueberry.bc1'),
    }


def pages(field):
    """Viewed page after open and after each L tap (za_map_next_region over regions 0..3, all atlases ready)."""
    out, page = [field], field
    for _ in TAPS:
        page = (page + 1) % 4
        out.append(page)
    return out


def generate():
    paths = []
    for case, (area, region, xyz) in CASES.items():
        label = f'sp-map-{case[:3]}-a01'   # short: the Kitakami mount path otherwise reaches 257 chars
        slot = 'paldea-unified-za-' + label
        mh.require(not (mh.QA / label).exists() and not (mh.PRIVATE / 'runs' / slot).exists(), f'Used label {slot}')
        control, spec = HERE / f'SP_{label}.json', HERE / f'SP_{label}-spec.json'
        taps = ','.join(f'{t}:L:10' for t in TAPS)
        plan = {
            'label': label, 'stop_frame': STOP, 'supplied_save_seed': 'lumiose-open-01', 'trace_reads': True,
            'input': f'{ARRIVE},{OPEN}:PLUS:10,{taps},{CLOSE}:B:10', 'capture_frames': CAPTURES,
            'w4_area_ingredient': {'area': area, 'travel_position': list(xyz), 'link_readonly_w4_assets': True},
            'sp_map': {'host_label': 'za-' + HOST_LABEL, 'region': region, 'pages': pages(region)},
        }
        config = {'label': slot,
                  'purpose': f'Hidden muted SV map in {case} on mh-52 (sp-map): own atlas + one Player pin, L cycles '
                             'Paldea/Kitakami/Blueberry/Lumiose pages, no pin off the own page. Review captures.',
                  'cwd': HERE.as_posix(), 'timeout_seconds': 1200,
                  'command': [Path(sys.executable).as_posix(), '-B', (HERE / 'SP_qa.py').as_posix(), control.as_posix()]}
        for path, value in ((control, plan), (spec, config)):
            mh.require(len(str(path)) < 260, f'QA path too long: {path}')
            raw = json.dumps(value, indent=2) + '\n'
            if path.is_file():
                mh.require(path.read_text(encoding='utf-8') == raw, f'Existing SP plan differs: {path}')
            else:
                with path.open('x', encoding='utf-8') as stream:
                    stream.write(raw)
        paths.append(spec.as_posix())
    return paths


def readback(plan, directory):
    body = (directory / 'game.log').read_text(encoding='utf-8', errors='replace')
    region, expected = plan['sp_map']['region'], plan['sp_map']['pages']
    mh.require('[sp-map] installed 1 ' in body, 'sp-map did not install on the exact build')
    mh.require(f'[sp-map-world] world={region} ' in body, f'arrival root not classified as world {region}')
    bound = [(int(f), int(a), int(b)) for f, a, b, s in RENDER.findall(body) if s == 'bound']
    pins = [int(f) for f, _, _ in PIN.findall(body)]
    edges = [OPEN, *TAPS, CLOSE]
    windows = []
    for (lo, hi), page in zip(zip(edges, edges[1:]), expected, strict=True):
        rows = [r for r in bound if lo + 60 <= r[0] < hi and r[1] == region]
        windows.append({'page': page, 'bound': sum(r[2] == page for r in rows),
                        'pins': sum(lo + 60 <= f < hi for f in pins)})
    own = [w for w in windows if w['page'] == region]
    other = [w for w in windows if w['page'] != region]
    mh.require(own and all(w['bound'] and w['pins'] for w in own), f'own page lacks atlas or pin: {windows}')
    mh.require(all(w['pins'] == 0 for w in other), f'pin drawn off the own page: {windows}')
    mh.require(any(w['bound'] for w in other), f'no other region page was bound after L: {windows}')
    return {'region': region, 'windows': windows, 'pin_samples': len(pins), 'native_visual_review': 'pending'}


def replay(path):
    from za_w4_area_layer import mount as mount_world
    plan = json.loads(path.read_bytes())
    label = plan['label']
    out = mh.QA / label
    mh.require(plan['sp_map']['host_label'] == 'za-' + HOST_LABEL and not out.exists() and
               not (mh.PRIVATE / 'runs' / ('paldea-unified-za-' + label)).exists(), 'SP host or fresh label mismatch')
    env = env_for()
    for key, value in env.items():
        mh.require(not value.endswith('.bc1') or Path(value).is_file(), f'{key}: missing private atlas {value}')
    mh.HOST_JOB, mh.HOST_DIR = HOST_LABEL, 'za-' + HOST_LABEL
    scope = mh.runner(env)
    original = scope['import_module']
    from types import SimpleNamespace
    scope['LAYERS']['w4_area_ingredient'] = 'SP_private_mount'
    scope['import_module'] = lambda name: SimpleNamespace(mount=mount_world) if name == 'SP_private_mount' else original(name)
    mh.require(scope['main'](path) == 0, 'SP hidden map replay failed')
    evidence = readback(plan, out)
    (out / 'sp-map.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')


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
