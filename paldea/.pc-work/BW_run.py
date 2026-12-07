"""Run one lead-only Poco lighting control, or check the plans without mounting or launching."""

from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace

import BC_assets as assets
import MH_module_run as mh
import za_w4_area_layer as w4


FRAME = 9060
VARIANTS = {
    'grey': ('p1_vgb1', 'w4v-gnd-grey-b01', 'e59ef53ef0e35d25840aff2279498ae9a31d597ceb96b62eb4642169f00fd76e'),
    'violet': ('p1_vga1', 'w4v-gnd-ctl-a01', 'ff8cdfceb40df29a95fd2bef1b1f27f4c27bf52bb53e2a36e3e341d0e0351b0a'),
}
COMMON_ENV = {'LARECOMP_CLOCK_START': '1796040000', 'LARECOMP_QA_BC_WRLD': '1'}
LIGHT = mh.PRIVATE / 'chatgpt/BC/inputs-01/env_bc_wrld.trlgt'
LIGHT_SHA = 'f923c4afaff19c04a50fa8c39b6edc86091665ae024eea4d597dde52728de8e2'
require = mh.require


def plan_inputs(path):
    plan = json.loads(path.read_bytes())
    label = plan['label']
    match = re.fullmatch(r'bw-(grey|violet)-(off|on)-[0-9]{2}', label)
    require(match, 'Expected a fresh BW ground and lighting label')
    variant, setting = match.groups()
    area, baseline, manifest_sha = VARIANTS[variant]
    on = setting == 'on'
    base = json.loads((mh.HERE / f'unified-za-{baseline}.json').read_bytes())
    expected = base | {'label': label, 'w4_area_ingredient': base['w4_area_ingredient'] | {'bw_light': on}}
    require(plan == expected and plan['w4_area_ingredient']['area'] == area, 'BW must use the original BT replay')
    require(not (mh.QA / label).exists(), f'{label} already used')
    root = w4.W4_area_mount.STAGING / area / 'overlay'
    manifest_bytes = (root / 'overlay-manifest.json').read_bytes()
    require(sha256(manifest_bytes).hexdigest() == manifest_sha, f'{area} fixture manifest changed')
    manifest = json.loads(manifest_bytes)
    require(manifest['area_id'] == area and not any(row['logical_path'] == assets.LIGHT_PATH for row in manifest['files']),
            'Expected the original unlit fixture')
    registry = (root / manifest['registry_file']).read_bytes()
    require(sha256(registry).hexdigest() == manifest['registry_sha256'], f'{area} sealed registry changed')
    edited = assets.registry_with_light(registry, area)  # Also verifies the empty selector and stock weather table.
    light = LIGHT.read_bytes()
    require(sha256(light).hexdigest() == LIGHT_SHA, 'The staged Violet Sky/Fog projection changed')
    env = COMMON_ENV | ({'LARECOMP_QA_BC_LIGHT': '1'} if on else {})
    return plan, manifest, edited, light, env, on


def mount(ingredient, data, *, manifest, edited, light, on):
    report = w4.mount(ingredient, data)
    if on:
        # Compose inside this run's mod tree. W4 copies the sealed registry before it is patched.
        registry_path = Path(manifest['registry_file'])
        registry = data / registry_path
        require(sha256(registry.read_bytes()).hexdigest() == manifest['registry_sha256'],
                'The copied W4 registry differs from the pinned fixture')
        romfs = registry_path.parents[len(Path(manifest['registry_path']).parts) - 1]
        profile = data / romfs / assets.LIGHT_PATH
        profile.parent.mkdir(parents=True, exist_ok=True)
        with profile.open('xb') as stream:
            stream.write(light)
        registry.write_bytes(edited)
    return report


def adapted_runner(env, manifest, edited, light, on):
    scope = mh.runner(env)
    ingredient = 'w4_area_ingredient'
    mount_layer = partial(mount, manifest=manifest, edited=edited, light=light, on=on)
    scope['LAYERS'][ingredient] = 'BW_composed_w4'
    original_import = scope['import_module']

    def import_layer(name):
        if name == 'BW_composed_w4':
            return SimpleNamespace(mount=mount_layer)
        return original_import(name)

    scope['import_module'] = import_layer
    return scope


def world_bracket(log, area):
    samples = []
    states = []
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
            'BW hidden private replay or render capture failed')
    require(re.findall(r'^\[mh-gate\] module switch (.+)$', log, re.M) == ['LARECOMP_QA_BC_WRLD=1']
            and '[mh-gate] mh-04 merged host, 1 module switches set' in log
            and '[qa-bc] installed' in log,
            'Expected only the BC observer module on the merged host')
    require(not re.search(r'^\[qa-bc\] (gate|weather) ', log, re.M), 'A BC Royale or weather override ran')
    root = manifest['scene'].removesuffix('.trscn') + '_0.trscn'
    delivered = {root: set(), assets.LIGHT_PATH: set()}
    with (out / 'romfs-reads.log').open(encoding='ascii') as trace:
        for line in trace:
            name, offset, size, *_ = line.split()
            if name in delivered:
                delivered[name].add((int(offset, 16), int(size, 16)))
    require(complete_read(delivered[root], manifest['scene_bytes']), 'Missing the full Poco root read')
    sky_frames = [int(frame) for frame in re.findall(r'^\[qa-bc\] sky (\d+) ', log, re.M)]
    light_reads = delivered[assets.LIGHT_PATH]
    require((complete_read(light_reads, len(light)) and any(abs(frame - FRAME) <= 105 for frame in sky_frames)) if on
            else (not light_reads and not sky_frames), 'BC2 light delivery or sky-hook evidence disagrees with the run plan')
    evidence = {'label': plan['label'], 'host': mh.HOST_DIR, 'light': on, 'frame': FRAME,
                'world_bracket': world_bracket(log, manifest['area_id'])}
    (out / 'bw-evidence.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(evidence), flush=True)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('plans', nargs='+', type=Path)
    args = cli.parse_args()
    if args.check:
        for path in args.plans:
            plan, manifest, edited, light, env, on = plan_inputs(path)
            adapted_runner(env, manifest, edited, light, on)  # Python runner adaptation only.
            print(f'{plan["label"]}: matched {manifest["area_id"]} replay, light {"on" if on else "off"}')
        return 0
    require(len(args.plans) == 1, 'Run one BW control per lead slot')
    path = args.plans[0]
    plan, manifest, edited, light, env, on = plan_inputs(path)
    status = adapted_runner(env, manifest, edited, light, on)['main'](path)
    if status == 0:
        verify_run(plan, manifest, light, on)
    return status


if __name__ == '__main__':
    raise SystemExit(main())
