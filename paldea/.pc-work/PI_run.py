"""Private native view of the ordinary Paldea encounter tables."""

import json
from pathlib import Path
import sys

import LL_spawns as ll
from W9X_titan import present, private_write


PRIVATE = ll.gl.PRIVATE
LAYER = 'pi_ingredient'
ARRIVALS = {
    'pi-poco-a01': [2554.7, 67.511, -1023.4],
    'pi-areaone-a01': [2293.506591796875, 57.821956634521484, -1103.8868408203125],
}
MERGED_SHA = '3c6c875ae8ed872803e169301e81535ce98be6f0581366232b90000b0e3aa8ee'


def checked_receipt():
    receipt, stamp = ll.manifest()
    if stamp != MERGED_SHA or receipt['area_id'] != 'p1_wrlv':
        raise ValueError('Unexpected Paldea spawn stage')
    return receipt


def mount(value, data):
    label = value['label']
    return mount_world(label, data, ARRIVALS[label], ll.MERGED, checked_receipt())


def mount_world(label, data, arrival, source_root, receipt):
    import FT_light
    import W16_mount
    from W17_w12_02 import mount_w12

    if data.resolve() != (ll.gl.QA / label / 'data').resolve():
        raise ValueError('Expected a fresh private Paldea run directory')
    world = FT_light.mount({'area': 'p1_wrlv', 'travel_position': arrival}, data,
                           link_readonly_assets=True)
    models = mount_w12(data)
    W16_mount.OVERLAY = PRIVATE / 'w16/overlay-v7-mn'
    behavior, _ = W16_mount.mount(data)

    for row in receipt['files']:
        logical = row['logical_path']
        source = source_root / row['relative_file']
        body = source.read_bytes()
        if present(data, logical) or ll.gl.digest(body) != row['sha256']:
            raise ValueError(f'Duplicate or changed spawn asset: {logical}')
        target = data / ll.mounted_relative(row)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as output:
            output.write(body)
    for row in receipt['w4_area_patch']:
        logical = row['logical_path']
        mod, = present(data, logical)
        target = data / 'mods' / mod / 'romfs' / logical
        body = (source_root / row['relative_file']).read_bytes()
        if ll.gl.digest(target.read_bytes()) != row['replaces_sha256'] or ll.gl.digest(body) != row['sha256']:
            raise ValueError(f'Changed world root: {logical}')
        private_write(target, body)
    return {'world': world, 'models': models, 'behavior_files': len(behavior),
            'spawn_files': len(receipt['files'])}


def run(path):
    plan = json.loads(path.read_bytes())
    label = plan['label']
    if label not in ARRIVALS or plan[LAYER] != {'label': label}:
        raise ValueError('Unknown PI view')
    if (ll.gl.QA / label).exists() or (PRIVATE / 'runs' / f'paldea-unified-za-{label}').exists():
        raise FileExistsError(label)
    scope = ll.gl.host().runner({'LARECOMP_W5R_ZONE_LOTTERY': '1', 'LARECOMP_QA_BC_WRLD': '1'})
    scope['LAYERS'][LAYER] = 'PI_run'
    return scope['main'](path)


if __name__ == '__main__':
    raise SystemExit(run(Path(sys.argv[2])))
