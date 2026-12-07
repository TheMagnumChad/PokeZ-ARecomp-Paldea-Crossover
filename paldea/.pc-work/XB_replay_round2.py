"""Replay the Cabo Poco house door using candidate assets and a private travel row."""
import json
import os
from pathlib import Path
import sys

import CE_transitions as ce
from VX_cand_boot import QA, wired
from VX_candidates import group
from za_w4_area_layer import route

KEY = 'xb_door_start'
ROOMS = {
    'xb-cabo-a02': ('a_t01_i02', 'p1_um06'),
    'xb-cort-sub-a01': ('a_t03_sandwich01', 'p1_um07'),
    'xb-cort-gym-a01': ('a_t03_g01', 'p1_dg01'),
    'xb-art-sub-a01': ('a_t04_sandwich01', 'p1_um08'),
}
ROOM = None
SOURCE = None
WORLD = 'p1_wrlv'
STAGE = Path('D:/Games/Paldea/pc-agent-20261114/private/oy-doors-05')
LAYERS = ['oy-doors-05', 'xb-ce-01', 'xb-city-01']


def start():
    exterior, interior = ce.read_json(STAGE / 'manifest.json')['routes'][SOURCE]
    if (exterior['area'], interior['area']) != (WORLD, ROOM):
        raise ValueError('Cabo Poco doorway changed')
    x, y, z = exterior['arrival_xyz']
    return [x, y + .45, z]


def overlay(value, romfs):
    if value != {'position': start()}:
        raise ValueError('Unexpected XB doorway start')
    files = route(WORLD, value['position'])
    registry, body = room_registry(group(LAYERS) / 'romfs')
    files[registry] = body
    for logical, data in files.items():
        dest = Path(romfs) / logical
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as stream:
            stream.write(data)
    return value


def room_registry(files):
    from probe_world_resources import _Budget, _Reader
    from za_academy_area_registry import info_name, original_registry

    registry = ce.read_json(STAGE.with_name('xb-ce-01') / 'manifest.json')['registry_file'].split('/romfs/', 1)[1]
    body = (files / registry).read_bytes()
    reader = _Reader(memoryview(body), _Budget())
    names = [info_name(reader.table(at).child(0, required=True), 0)
             for at in reader.root.vector(0, 256, required=True)]
    if names.count(WORLD) != 1 or names.count(ROOM) > 1:
        raise ValueError(f'Invalid candidate registry counts: {WORLD}={names.count(WORLD)}, {ROOM}={names.count(ROOM)}')
    if ROOM not in names:
        room = ce.read_json(STAGE / 'manifest.json')['rooms'][ROOM]
        _, reflection = original_registry()
        body = ce.add_areas(body, reflection, {ROOM: room['arrival']}, keep_all=True, lights={ROOM: room['lights']})
    return registry, body


def check(plan):
    if not wired() or plan.get('shared_build') is not True or plan.get('candidate_layers') != LAYERS:
        raise ValueError('XB requires the selected candidate layers on shared build')
    files = group(LAYERS) / 'romfs'
    for area in (WORLD, ROOM):
        for leaf in ce.aliases(ce.leaf_path(area)):
            if not (files / leaf).is_file():
                raise ValueError(f'Missing candidate door leaf {leaf}')
    for root in ce.aliases(ce.root_path(ROOM)):
        if not (files / root).is_file():
            raise ValueError(f'Missing candidate room root {root}')
    for area, peer in ((WORLD, ROOM), (ROOM, WORLD)):
        for logical in ce.aliases(ce.leaf_path(area)):
            for obj in ce.scene.parse((files / logical).read_bytes())['objects']:
                data = ce.door_blob(obj, 'trinity_GluePlugin')['payload']
                target = ce.scene._str(data, ce.scene._ref(data, ce.door_link_fields(data)[1]))
                if target == peer:
                    break
            else:
                raise ValueError(f'Missing candidate contact from {area} to {peer} in {logical}')
    room_registry(files)
    if plan.get(KEY) != {'position': start()} or not route(WORLD, start()):
        raise ValueError('Private travel overlay failed validation')


def run(path):
    import run_unified_za_qa as qa

    plan = ce.read_json(path)
    check(plan)
    # The slot wrapper creates its runs directory before invoking this child.
    if (QA / plan['label']).exists():
        raise ValueError('XB replay already has a QA directory')
    if os.environ.get('VP_TEST_HOST') != 'za-mh-69':
        raise ValueError('XB replay requires za-mh-69')
    sys.modules['XB_replay_round2'] = sys.modules[__name__]
    qa.LAYERS[KEY] = 'XB_replay_round2'
    result = qa.main(path)
    if result:
        return result
    out = QA / plan['label']
    pin = json.loads((out / 'vp-shared.json').read_bytes())
    log = (out / 'romfs-reads.log').read_text(encoding='utf-8', errors='replace').replace(chr(92), '/')
    if pin.get('candidates', {}).get('layers') != sorted(LAYERS) or not any(root in log for root in ce.aliases(ce.root_path(ROOM))):
        raise ValueError('Candidate pin or native room scene read missing')
    return 0


if __name__ == '__main__':
    path = Path(sys.argv[-1])
    plan = ce.read_json(path)
    SOURCE, ROOM = ROOMS[plan['label']]
    if sys.argv[1] == '--check':
        check(plan)
        print('XB candidate composition and travel overlay passed')
    else:
        raise SystemExit(run(path))



