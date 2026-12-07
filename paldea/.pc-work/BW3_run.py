"""BW3: one lead-only Poco lighting control on merged host mh-06 (BC3). --check plans without mounting or launching.

Differences from BW_run.py (mh-04 / BC2, kept for the -02 record):
- Host za-mh-06 (BC3 merged; see W11_lighting_fix.md). The gate line may name any mh-0N label.
- Light ON mounts the BC3 profile env_bc_wrld3 (private stage inputs-bc3-01) on the imported row's selector.
  LARECOMP_QA_BC_LIGHT is NOT set: the profile is applied natively at area load, and bw-grey-on-02 showed the
  BC2 sky hook never ran anyway. Both sides set only the BC observer master switch and the shared clock start.
- Pass = hidden private replay + captures + Poco root read + profile delivery (ON: full read of env_bc_wrld3 and
  no BC2 profile read; OFF: neither profile read). The BC3 area binding ([bc-scene], [qa-bc] area/world bracket)
  is recorded in bw-evidence.json as condition evidence. A missing bracket is reported, but it no longer hides
  the frames. -02 lost both runs' evidence that way.
- bw-evidence.json also carries the BT patch means at f9060, so a single run can be read without BW_compare.
"""

from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace

import BC3_assets as light3
import BC_assets as bc2
import BW_compare as compare
import MH_module_run as mh
import za_w4_area_layer as w4

mh.HOST_DIR, mh.HOST_JOB = 'za-mh-06', 'mh-06'     # select()/host_pin() read these at call time
FRAME = 9060
VARIANTS = {
    'grey': ('p1_vgb1', 'w4v-gnd-grey-b01', 'e59ef53ef0e35d25840aff2279498ae9a31d597ceb96b62eb4642169f00fd76e'),
    'violet': ('p1_vga1', 'w4v-gnd-ctl-a01', 'ff8cdfceb40df29a95fd2bef1b1f27f4c27bf52bb53e2a36e3e341d0e0351b0a'),
}
COMMON_ENV = {'LARECOMP_CLOCK_START': '1796040000', 'LARECOMP_QA_BC_WRLD': '1'}
LIGHT = mh.PRIVATE / 'chatgpt/BC/inputs-bc3-01' / f'{light3.LIGHT}.trlgt'
LIGHT_SHA = '1331e26316e5c1158120e3e0dbc2eae4341242e0f425c72263c9fd53454293b2'
LABEL = re.compile(r'bw-(grey|violet)-(off|on)-(0[3-9]|[1-9][0-9])')
require = mh.require


def plan_inputs(path):
    plan = json.loads(path.read_bytes())
    match = LABEL.fullmatch(plan['label'])
    require(match, 'Expected a fresh BW3 ground and lighting label (-03 or later)')
    variant, setting, _ = match.groups()
    area, baseline, manifest_sha = VARIANTS[variant]
    on = setting == 'on'
    base = json.loads((mh.HERE / f'unified-za-{baseline}.json').read_bytes())
    expected = base | {'label': plan['label'], 'w4_area_ingredient': base['w4_area_ingredient'] | {'bw_light': on}}
    require(plan == expected and plan['w4_area_ingredient']['area'] == area, 'BW3 must use the original BT replay')
    require(not (mh.QA / plan['label']).exists(), f'{plan["label"]} already used')
    root = w4.W4_area_mount.STAGING / area / 'overlay'
    manifest_bytes = (root / 'overlay-manifest.json').read_bytes()
    require(sha256(manifest_bytes).hexdigest() == manifest_sha, f'{area} fixture manifest changed')
    manifest = json.loads(manifest_bytes)
    require(manifest['area_id'] == area and not any(row['logical_path'] in (bc2.LIGHT_PATH, light3.LIGHT_PATH)
                                                    for row in manifest['files']), 'Expected the original unlit fixture')
    registry = (root / manifest['registry_file']).read_bytes()
    require(sha256(registry).hexdigest() == manifest['registry_sha256'], f'{area} sealed registry changed')
    edited = light3.registry_with_light(registry, area)   # verifies the empty selector and weather_table_main
    light = LIGHT.read_bytes()
    require(sha256(light).hexdigest() == LIGHT_SHA, 'The staged BC3 profile changed (BC3_build.py stage)')
    light3.readback(light, *_sources_for_readback())
    return plan, manifest, edited, light, dict(COMMON_ENV), on


def _sources_for_readback():
    """Violet + Z-A masters, only to re-prove the staged bytes are the BC3 projection (no writes)."""
    from W9_archive import Game
    body = bc2.get_sources([bc2.MASTER])[bc2.MASTER][1]
    with Game('za') as game:
        stock = game.read(bc2.ZA_MASTER)
    require(light3.project(body, stock) == LIGHT.read_bytes(), 'Staged BC3 profile is not the current projection')
    return body, stock


def mount(ingredient, data, *, manifest, edited, light, on):
    report = w4.mount(ingredient, data)
    if on:
        registry_path = Path(manifest['registry_file'])
        registry = data / registry_path
        require(sha256(registry.read_bytes()).hexdigest() == manifest['registry_sha256'],
                'The copied W4 registry differs from the pinned fixture')
        romfs = registry_path.parents[len(Path(manifest['registry_path']).parts) - 1]
        profile = data / romfs / light3.LIGHT_PATH
        profile.parent.mkdir(parents=True, exist_ok=True)
        with profile.open('xb') as stream:
            stream.write(light)
        registry.write_bytes(edited)
    return report


def adapted_runner(env, manifest, edited, light, on):
    scope = mh.runner(env)
    ingredient = 'w4_area_ingredient'
    mount_layer = partial(mount, manifest=manifest, edited=edited, light=light, on=on)
    scope['LAYERS'][ingredient] = 'BW3_composed_w4'
    original_import = scope['import_module']

    def import_layer(name):
        if name == 'BW3_composed_w4':
            return SimpleNamespace(mount=mount_layer)
        return original_import(name)

    scope['import_module'] = import_layer
    return scope


def world_bracket(log, area):
    samples, states = [], []
    for line in log.splitlines():
        if line.startswith('[qa-bc] world '):
            _, _, frame, epoch, seconds, phase, weather, _, x, z, *_ = line.split()
            samples.append((int(frame), int(epoch), float(seconds), int(phase), int(weather), float(x), float(z)))
        elif line.startswith('[qa-bc] state '):
            states.append(tuple(map(int, line.split()[2:])))
    left = max((s for s in samples if s[0] <= FRAME), default=None)
    right = min((s for s in samples if s[0] >= FRAME), default=None)
    require(left and right and FRAME - left[0] <= 105 and right[0] - FRAME <= 105,
            f'No native clock/weather bracket around f{FRAME}')
    settled = [line for line in log.splitlines() if line.startswith('[qa-bc] area ')]
    require(settled and settled[-1] == f'[qa-bc] area {area} {left[1]}' and left[1] == right[1],
            'Poco was not the settled area for both samples')
    require(left[3:] == right[3:] and 0 <= left[2] <= right[2] < 86400,
            'Poco position, phase or weather changed across the capture')
    state = max((s for s in states if s[0] <= left[0]), default=None)
    require(state and state[1:] == (1, 1) and not any(left[0] < s[0] <= right[0] for s in states),
            'Poco was not in an unobstructed field state around the capture')
    return [left, right]


def complete_read(ranges, size):
    covered = 0
    for offset, length in sorted(ranges):
        if offset > covered:
            break
        covered = max(covered, offset + length)
    return covered >= size


def verify_run(plan, manifest, light, on):
    out = mh.QA / plan['label']
    receipt = json.loads((out / 'receipt.json').read_bytes())
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    require(receipt['exit_code'] == 0 and receipt['global_input_or_desktop_switch'] is False
            and all(receipt[key] is True for key in ('explicit_private_desktop_requested', 'supplied_seed_verified',
                    'fresh_private_save', 'known_host_and_game_library', 'game_render_series_complete', 'source_romfs_unchanged'))
            and '[input] scripted run: keyboard, mouse and controllers ignored' in log,
            'BW3 hidden private replay or render capture failed')
    gate = re.findall(r'^\[mh-gate\] (mh-\d\d) merged host, (\d+) module switches set', log, re.M)
    require(re.findall(r'^\[mh-gate\] module switch (.+)$', log, re.M) == ['LARECOMP_QA_BC_WRLD=1']
            and gate and gate[0][1] == '1' and '[qa-bc] installed' in log,
            'Expected only the BC observer module on the merged host')
    require(not re.search(r'^\[qa-bc\] (gate|weather|sky) ', log, re.M), 'A BC Royale, weather or sky override ran')
    root = manifest['scene'].removesuffix('.trscn') + '_0.trscn'
    delivered = {root: set(), light3.LIGHT_PATH: set(), bc2.LIGHT_PATH: set()}
    with (out / 'romfs-reads.log').open(encoding='ascii', errors='replace') as trace:
        for line in trace:
            name, offset, size, *_ = line.split()
            if name in delivered:
                delivered[name].add((int(offset, 16), int(size, 16)))
    require(complete_read(delivered[root], manifest['scene_bytes']), 'Missing the full Poco root read')
    require(not delivered[bc2.LIGHT_PATH], 'The BC2 profile was read; the mount is stale')
    require(complete_read(delivered[light3.LIGHT_PATH], len(light)) if on else not delivered[light3.LIGHT_PATH],
            'BC3 profile delivery disagrees with the run plan')
    frame = out / 'data/build/frames' / f'frame_{FRAME:05d}.png'
    require(frame.is_file(), f'missing {frame.name}')
    means = compare.rgb_means(frame)
    evidence = {'label': plan['label'], 'host': mh.HOST_DIR, 'gate': gate[0][0], 'light': on,
                'profile': light3.LIGHT_PATH if on else None, 'frame': FRAME,
                'patches': {name: [round(v, 1) for v in rgb] for (name, _, _), rgb in zip(compare.PATCHES, means)},
                'bc_scene': re.findall(r'^\[bc-scene\] (\d+) (\S+)$', log, re.M),
                'bind_lines': re.findall(r'^\[qa-bc\] bind .*$', log, re.M)[:8]}
    try:
        evidence['world_bracket'] = world_bracket(log, manifest['area_id'])
        evidence['conditions_matched'] = True
    except ValueError as error:
        evidence['world_bracket'] = None
        evidence['conditions_matched'] = False
        evidence['bracket_error'] = str(error)
    (out / 'bw-evidence.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(evidence), flush=True)
    if not evidence['conditions_matched']:
        print('WARN: frames and profile delivery passed; the BC3 clock/area bracket is missing (see bind_lines)')


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('plans', nargs='+', type=Path)
    args = cli.parse_args()
    if args.check:
        for path in args.plans:
            plan, manifest, edited, light, env, on = plan_inputs(path)
            adapted_runner(env, manifest, edited, light, on)  # Python runner adaptation only.
            built = (mh.PRIVATE / mh.HOST_DIR / 'receipt.json').is_file()
            print(f'{plan["label"]}: matched {manifest["area_id"]} replay, BC3 light {"on" if on else "off"}, '
                  f'env {sorted(env)}, host {mh.HOST_DIR}{"" if built else " (not built yet)"}')
        return 0
    require(len(args.plans) == 1, 'Run one BW3 control per lead slot')
    plan, manifest, edited, light, env, on = plan_inputs(args.plans[0])
    status = adapted_runner(env, manifest, edited, light, on)['main'](args.plans[0])
    if status == 0:
        verify_run(plan, manifest, light, on)
    return status


if __name__ == '__main__':
    raise SystemExit(main())
