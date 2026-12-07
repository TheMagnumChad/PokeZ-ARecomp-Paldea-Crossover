"""Private capture runner for the merged p1_wrlv wild-spawn overlay."""
import json
import os
from pathlib import Path
import sys

import GL2_poco as gl
from W9X_titan import present, private_write

LAYER = 'll_ingredient'
MERGED = gl.PRIVATE / 'w5/wrlv-01-violet-compass'
WORLD = gl.PRIVATE / 'claude2/w4-staging/p1_wrlv/overlay'


def manifest():
    raw = (MERGED / 'overlay-manifest.json').read_bytes()
    return json.loads(raw), gl.digest(raw)


def mounted_relative(row):
    return Path('mods/ll/romfs') / row['logical_path']


def mount(value, data):
    import EZ_w16 as ez
    import FT_light
    from W17_w12_02 import mount_w12

    receipt, stamp = manifest()
    data = Path(data).resolve(strict=True)
    phase = value['phase']
    if data != (gl.QA / gl.PHASES[phase][0] / 'data').resolve() or stamp != value['manifest_sha256']:
        raise ValueError('Wrong private QA destination or changed spawn overlay')
    world = FT_light.mount({'area': gl.AREA, 'travel_position': value['travel_position']},
                           data, link_readonly_assets=True)
    models = mount_w12(data)
    for row in gl.delta_rows():
        source = gl.DELTA / row['relative_file']
        if source.stat().st_size != row['size']:
            raise ValueError(f'Changed model delta: {source}')
        target = data / 'mods/w12-sv-pokemon' / row['relative_file']
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(source, target)
    ez.di.verified(ez.REV / 'overlay-manifest.json', gl.EZ_SHA)
    ez.mount(data)

    for row in receipt['files']:
        logical = row['logical_path']
        source = MERGED / row['relative_file']
        if present(data, logical) or gl.digest(source.read_bytes()) != row['sha256']:
            raise ValueError(f'Duplicate or changed spawn asset: {logical}')
        target = data / mounted_relative(row)
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(source, target)
    for row in receipt['w4_area_patch']:
        logical = row['logical_path']
        mods = present(data, logical)
        if len(mods) != 1:
            raise ValueError(f'Expected one world root: {logical}')
        target = data / 'mods' / mods[0] / 'romfs' / logical
        body = (MERGED / row['relative_file']).read_bytes()
        if gl.digest(target.read_bytes()) != row['replaces_sha256'] or gl.digest(body) != row['sha256']:
            raise ValueError(f'Changed world root: {logical}')
        private_write(target, body)

    clock = gl.set_clock(data.parent, phase, value['seed_main_sha256'])
    return {'world': world, 'models': models, 'spawn_files': len(receipt['files']), 'clock': clock}


def run(path):
    plan = json.loads(path.read_bytes())
    value = plan[LAYER]
    phase = value['phase']
    label = plan['label']
    if label not in ('lln', 'llk', 'llg', 'lld') or (gl.QA / label).exists():
        raise ValueError('Expected a fresh LL label')
    gl.LAYER = LAYER
    gl.ZONE = 'p1_wrlv_wild_bd01'
    gl.ARRIVAL = tuple(value['travel_position'])
    gl.PHASES[phase] = (label, *gl.PHASES[phase][1:])
    if plan != gl.control(phase, manifest()[1]):
        raise ValueError('LL plan changed after generation')
    scope = gl.host().runner(gl.ENV)
    scope['LAYERS'][LAYER] = 'LL_spawns'
    out = gl.QA / label
    report = {}
    try:
        status = scope['main'](path)
    finally:
        if out.is_dir():
            report = gl.summarize(out, phase)
    return status or int(not (report.get('lottery_frame') and report.get('spawner_leaf_read')
                              and report.get('clock_in_band') and report.get('saved_in_area')))


if __name__ == '__main__':
    raise SystemExit(run(Path(sys.argv[2])))
