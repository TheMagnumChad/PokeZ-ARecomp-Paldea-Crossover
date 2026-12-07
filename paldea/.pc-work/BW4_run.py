"""Lead-only BC4 Poco replay. --check validates the sealed inputs without mounting or launching."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace

from PIL import Image, ImageStat

import BC4_assets as bc4
import BW3_run as bw
from BW3_run import mh, require, w4

HOST = 'mh-08'
OLD = (bw.bc2.LIGHT_PATH, bw.light3.LIGHT_PATH)


def prepare(path):
    plan = json.loads(path.read_bytes())
    match = re.fullmatch(r'bw-(grey|violet)-on-04', plan['label'])
    require(match, 'Expected a fresh BW4 ON control')
    area, baseline, pin = bw.VARIANTS[match[1]]
    original = json.loads((mh.HERE / f'unified-za-{baseline}.json').read_bytes())
    expected = original | {'label': plan['label'],
                           'w4_area_ingredient': original['w4_area_ingredient'] | {'bw_light': True}}
    require(plan == expected and plan['w4_area_ingredient']['area'] == area, 'BT replay changed')
    require(not (mh.QA / plan['label']).exists(), 'BW4 run label already used')
    root = w4.W4_area_mount.STAGING / area / 'overlay'
    raw = (root / 'overlay-manifest.json').read_bytes()
    require(sha256(raw).hexdigest() == pin, 'BT fixture manifest changed')
    manifest = json.loads(raw)
    require(manifest['area_id'] == area and
            not any(r['logical_path'] in (*OLD, bc4.LIGHT_PATH) for r in manifest['files']),
            'Expected the sealed unlit BT fixture')
    reg = (root / manifest['registry_file']).read_bytes()
    require(sha256(reg).hexdigest() == manifest['registry_sha256'], 'Original W4 registry changed')
    return plan, manifest, bc4.registry_with_light(reg, area), bc4.inputs()


def runner(manifest, edited, light):
    def mount(ingredient, data):
        report = w4.mount(ingredient, data)
        registry = data / manifest['registry_file']
        require(sha256(registry.read_bytes()).hexdigest() == manifest['registry_sha256'], 'Mounted registry changed')
        romfs = registry.parents[len(Path(manifest['registry_path']).parts) - 1]
        profile = romfs / bc4.LIGHT_PATH
        profile.parent.mkdir(parents=True, exist_ok=True)
        with profile.open('xb') as stream:
            stream.write(light)
        registry.write_bytes(edited)
        return report

    scope = mh.runner(bw.COMMON_ENV)
    scope['LAYERS']['w4_area_ingredient'] = 'BW4_composed_w4'
    original_import = scope['import_module']
    def import_layer(name):
        if name == 'BW4_composed_w4':
            return SimpleNamespace(mount=mount)
        return original_import(name)

    scope['import_module'] = import_layer
    return scope


def patches(path, coords):
    with Image.open(path) as image:
        require(image.size == (2880, 1620) and image.mode in ('RGB', 'RGBA'), 'Unexpected frame format')
        return {name: [round(c, 1) for c in ImageStat.Stat(image.crop((x, y, x + 80, y + 80))).mean[:3]]
                for name, x, y in coords}


def verify(plan, manifest, light):
    out = mh.QA / plan['label']
    receipt = json.loads((out / 'receipt.json').read_bytes())
    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    require(receipt['exit_code'] == 0 and receipt['global_input_or_desktop_switch'] is False and
            all(receipt[k] is True for k in ('explicit_private_desktop_requested', 'fresh_private_save',
                'supplied_seed_verified', 'known_host_and_game_library', 'game_render_series_complete',
                'source_romfs_unchanged')) and '[input] scripted run: keyboard, mouse and controllers ignored' in log,
            'Private hidden replay or captures failed')
    require(re.findall(r'^\[mh-gate\] (mh-\d+) merged host, (\d+) module switches set', log, re.M) == [(HOST, '1')]
            and re.findall(r'^\[mh-gate\] module switch (.+)$', log, re.M) == ['LARECOMP_QA_BC_WRLD=1']
            and '[qa-bc] installed' in log and not re.search(r'^\[qa-bc\] (gate|weather|sky) ', log, re.M),
            'Expected only the BC observer on mh-08')
    scene = manifest['scene'].removesuffix('.trscn') + '_0.trscn'
    reads = {k: set() for k in (scene, bc4.LIGHT_PATH, *OLD)}
    with (out / 'romfs-reads.log').open(encoding='ascii', errors='replace') as trace:
        for line in trace:
            name, off, size, *_ = line.split()
            if name in reads:
                reads[name].add((int(off, 16), int(size, 16)))
    require(not any(reads[k] for k in OLD) and bw.complete_read(reads[scene], manifest['scene_bytes'])
            and bw.complete_read(reads[bc4.LIGHT_PATH], len(light)), 'Missing scene/BC4 delivery or stale profile read')
    frames = out / 'data/build/frames'
    evidence = {'label': plan['label'], 'host': HOST, 'profile': bc4.LIGHT_PATH, 'sha256': sha256(light).hexdigest(),
                'f09060': patches(frames / 'frame_09060.png', bw.compare.PATCHES),
                'f10400': patches(frames / 'frame_10400.png', [('Lower ground', 620, 1280), ('Sky', 1400, 100),
                                                               ('Pale sky', 1860, 320)])}
    try:
        evidence['f09060_bracket'] = bw.world_bracket(log, manifest['area_id'])
    except ValueError as error:
        evidence['f09060_bracket'] = None
        evidence['bracket_error'] = str(error)
    (out / 'bw4-evidence.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(evidence))


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('plan', type=Path)
    args = cli.parse_args()
    mh.HOST_JOB, mh.HOST_DIR = HOST, f'za-{HOST}'
    plan, manifest, edited, light = prepare(args.plan)
    scope = runner(manifest, edited, light)
    if args.check:
        require(mh.host_pin() is not None, 'mh-08 receipt missing')
        print(f'{plan["label"]}: {HOST}, {manifest["area_id"]}, {bc4.LIGHT}, {sha256(light).hexdigest()}')
        return 0
    status = scope['main'](args.plan)
    if status == 0:
        verify(plan, manifest, light)
    return status


if __name__ == '__main__':
    raise SystemExit(main())
