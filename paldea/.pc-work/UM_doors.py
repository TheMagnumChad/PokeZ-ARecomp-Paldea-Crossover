"""Stage the next reciprocal Violet doorway revision."""
import argparse

import UM_people as people
import UM_rooms as rooms
import UM_gate as gate
import UF_doors as uf
from UF_doors import ce, oy
from W21_tables import NPC_TABLES

STAGE = uf.STAGE.with_name('oy-doors-03')


def classify(outer, inner, imported):
    room = inner['source_zone']
    if room == gate.ROOM:
        data = uf.info(outer)
        oy.require((data['stopperId'], data['stopperFlag']) == gate.STOPPER and imported[room] == gate.AREA,
                   'Violet Artazon stopper changed')
        return 'UF', imported[room], 'Artazon route guarded by its original stopper state'
    if room == 'a_w23_i21_2':
        return 'blocked', imported[room], 'Area Zero exterior absent from the current release stage'
    if room in rooms.targets():
        if any(uf.info(row).get('stopperFlag') for row in (outer, inner)):
            return 'blocked', imported[room], 'Original stopper event requires a release implementation'
        if [uf.info(row)['fadeType'] for row in (outer, inner)] != ['black', 'black']:
            return 'blocked', imported[room], 'Native fade compatibility unverified'
        return 'UF', imported[room], 'Added to the opt-in release'
    return uf.classify(outer, inner, imported)


def transitions(routes, pairs):
    for outer, inner in pairs:
        room = inner['source_zone']
        if room not in routes:
            continue
        for endpoint, row, incoming in zip(routes[room], (outer, inner), (inner, outer), strict=True):
            endpoint['source'].update(
                fade=uf.info(row)['fadeType'],
                camera_back=uf.info(incoming)['cameraBack'],
                destination_offset=uf.info(incoming)['destOffset'],
            )


def resident_files(report, assets, scenes):
    dt = people.dt
    cast = people.verify()
    active = {name: row for name, row in cast['areas'].items() if name in report['rooms'] and row['mapped']}
    keys = {key for row in active.values() for key in row['keys']}
    for logical, entry in cast['assets'].items():
        sources = sorted(keys.intersection(entry['keys']))
        if sources:
            source = dt.target(dt.cast.ROOT / sources[0] / 'romfs', logical)
            row = {'size': source.stat().st_size, 'sha256': entry['sha']}
            oy.require(assets.setdefault(logical, (source, row))[1] == row, f'UM resident conflict at {logical}')
    tables = set()
    for area, entry in active.items():
        for logical in ce.aliases(ce.root_path(area)):
            source, proof = assets.pop(logical)
            scenes[logical] = dt.patch_root(ce.verified(source, proof), area, entry['link'])
        for logical, sha in entry['files'].items():
            source = dt.target(people.STAGE / area, logical)
            row = {'size': source.stat().st_size, 'sha256': sha}
            oy.require(assets.setdefault(logical, (source, row))[1] == row, f'UM resident conflict at {logical}')
            if logical in NPC_TABLES:
                tables.add(logical)
        report['rooms'][area]['residents'] = entry['mapped']
    report['npc_tables'] = sorted(tables)


def build(stage=STAGE, classify_pair=classify, route_overrides=None):
    prior = ce.read_json(uf.STAGE / 'manifest.json')
    route_keys = {room: (f'uf_door{i:02}a', f'uf_door{i:02}b')
                  for i, room in enumerate(sorted(prior['routes']))}
    route_keys.update({room: (f'um_door{i:02}a', f'um_door{i:02}b')
                       for i, room in enumerate(rooms.targets())})
    route_keys[gate.ROOM] = gate.KEYS
    route_keys.update(route_overrides or {})
    assets, scenes, audit, report = uf.build(extra_checkpoints=rooms.STAGE, classify_pair=classify_pair,
                                             decorate=transitions, route_keys=route_keys)
    resident_files(report, assets, scenes)
    report['files'] = {key: row for key, (_, row) in assets.items()}
    report['files'].update({key: {'size': len(raw), 'sha256': ce.digest(raw)} for key, raw in scenes.items()})
    report['revision'] = stage.name
    report['artazon_stopper'] = dict(room=gate.ROOM, area=gate.AREA, point=gate.KEYS[1],
                                    event=gate.STOPPER[1], marker=gate.STOPPER[0], flags=gate.RECEIPT_FLAGS)
    return assets, scenes, audit, report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'check'))
    uf.stage(STAGE, check=parser.parse_args().mode == 'check', builder=build)
