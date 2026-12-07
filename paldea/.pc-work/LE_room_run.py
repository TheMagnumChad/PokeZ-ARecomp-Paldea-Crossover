"""Run a KN Blueberry room spot-check on the existing EB host and registry."""
import sys
from pathlib import Path
from unittest.mock import patch

import EB_dlc_rooms as eb
from za_academy_area_registry import FILE
import za_w4_area_layer as w4

PRIVATE = eb.ce.PRIVATE
ROOMS = {'le-c1': 'p1_ebc1', 'le-c2': 'p1_ebc2',
         'le-cf': 'p1_ebcf', 'le-sh': 'p1_ebsh'}


def mount(value, data):
    label = data.parent.name
    if value != ROOMS[label]:
        raise ValueError('Unexpected KN room for replay label')
    stage = PRIVATE / 'kn-03' / value
    rows = eb.ce.read_json(stage / 'manifest.json')['files']
    release = eb.long_path(eb.KN_RELEASE)
    manifest = eb.ce.read_json(release / eb.BB / 'overlay/overlay-manifest.json')
    root, _, stack, _ = eb.bases(eb.BB)
    if (manifest['eb']['dr_manifest'] != eb.file_hash(root / 'overlay-manifest.json')
            or manifest['eb']['w4d2_manifest'] != eb.file_hash(stack / 'overlay-manifest.json')):
        raise ValueError('EB release inputs differ from the sealed stack')
    room, = (room for room, area in eb.ROOMS.items() if area == value)
    arrival = eb.routes()[room][1]['arrival_xyz'].copy()
    arrival[1] += .3
    travel = w4.route(value, arrival)
    travel_root = next(p for p in FILE.parents if p.name == 'romfs')
    sealed = {row['logical_path']: row for row in manifest['files']}
    for name, row in rows.items():
        member = sealed.get(name, {})
        if (member.get('size'), member.get('sha256')) != (row['size'], row['sha256']):
            raise ValueError(f'EB release does not contain the KN room member: {name}')
    targets = [row['relative_file'] for row in manifest['files']]
    targets.append(manifest['registry_file'])
    targets += [str(travel_root / p) for p in travel]
    if max(len(str(data / p).encode('utf-16-le')) // 2 for p in targets) >= 245:
        raise ValueError('KN replay mount path must be under 245 characters')

    with patch.object(w4.W4_area_mount, 'STAGING', release):
        report = w4.mount({'area': eb.BB}, data, link_readonly_assets=True)
    for name, body in travel.items():
        target = data / travel_root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(body)
    return report


if __name__ == '__main__':
    import run_unified_za_qa as qa

    plan = Path(sys.argv[1])
    control = eb.ce.read_json(plan)
    if (control['le_kn_room'] != ROOMS[control['label']]
            or control['supplied_save_seed'] != 'lumiose-open-01'):
        raise ValueError('Unexpected KN replay control')
    qa.LAYERS['le_kn_room'] = 'LE_room_run'
    raise SystemExit(qa.main(plan))
