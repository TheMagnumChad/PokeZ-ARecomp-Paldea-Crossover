"""Build the XB2 source census and private endpoint batch without mounting assets."""
import csv
import json
from pathlib import Path

import CE_transitions as ce
import DY_city_people as dy

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = Path('D:/Games/Paldea/temp/xb')
BZ = P / 'chatgpt/BZ/BZ_transition_table.csv'


def doc(name):
    return ce.read_json(P / name / 'manifest.json')


def emit(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t')
        writer.writerows(rows)


def fact(endpoint):
    source = endpoint.get('source') or {}
    return endpoint['area'], source.get('name') or endpoint.get('key', '')


def main():
    base = doc('oy-doors-05')
    city = doc('xb-city-01')
    legacy = doc('xb-ce-01')
    uv = doc('uv-area-doors-01')
    city_pairs, _ = dy.shops()
    assert set(city_pairs) == set(dy.ROOMS)
    assert set(city['rooms']) == set(dy.ROOMS.values())
    routes = {}
    pairs = [['stage', 'route', 'exterior_area', 'entry_contact', 'room_area', 'return_contact',
              'game_evidence', 'DT_dependency']]
    for stage, entries, dependency in (
        ('oy-doors-05', base['routes'], 'No DT mount; room resident assets and tables sealed in door ingredient'),
        ('xb-ce-01', {row['route']: [row, next(peer for peer in legacy['doors'][row['destination']]
                                             if peer['key'] == row['peer'])]
                     for rows in legacy['doors'].values() for row in rows if row['key'].endswith('a')},
         'No DT mount'),
        ('xb-city-01', city_pairs, 'No DT mount; DY copied DT-derived character members by hard link'),
        ('uv-area-doors-01', uv['routes'], 'No DT mount; separate Area Zero mount and progression'),
    ):
        for key, ends in entries.items():
            outside, inside = ends
            evidence = 'Static only; no native round trip found'
            if key == 'a_t03_g01':
                evidence = 'DU native attempt exit 3; exterior read only, no completed round trip'
            if key == 'area-zero-descent' and stage == 'xb-ce-01':
                evidence = 'Historical CE QA placeholder; superseded by UV descent'
            if key == 'zero-gate' and stage == 'xb-ce-01':
                continue
            pairs.append([stage, key, *fact(outside), *fact(inside), evidence, dependency])
            name = fact(outside)[1]
            if name:
                routes[name] = stage, key, ends
    pairs.append(['oy-poco-door-01', 'a_t01_i01', 'p1_wrlv', 'oy_door00a / objects_un_t01house01_door01_001',
                  'p1_ekhm', 'oy_door00b / a_t01_i01_entrance',
                  'Shell loaded separately; xj2-ek5-out exit 0 ended on a Lumiose street, no Cabo Poco crossing',
                  'No DT mount; opening stack needs its own character assets'])
    emit(OUT / 'door-pairs-status-xb2.tsv', pairs)

    batch = {}
    blocked = {}
    table = [['town', 'SV_entry', 'SV_scene', 'SV_room_or_service', 'model', 'trigger', 'room', 'return', 'missing_piece']]
    vy = json.loads((OUT.parent / 'vy/scene-diff-port.json').read_bytes())
    placed = {}
    for item in vy['rows']:
        models = {name for name in item['models'] if 'door' in name.casefold() or 'gate' in name.casefold()}
        if models:
            placed.setdefault(item['name'], set()).update(models)
    with BZ.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            scene, key = row['source scene'], row['trigger']
            klass = row['SV load class']
            if klass not in ('Scene transition', 'Same scene, menu'):
                continue
            if 'town_t01_field' in scene:
                town = 'Cabo Poco'
            elif 'town_t02_field' in scene:
                town = 'Los Platos'
            elif row['source frame'] == 'mesagoza' and 'resident_map_change' not in scene:
                town = 'Mesagoza'
            elif 'lighthouse' in key and row['source frame'] == 'p1_wrld':
                town = 'Cabo Poco approach'
            else:
                continue
            dest = row['destination scene or menu']
            model = 'VY restored' if any(x in key for x in ('t01house01', 't01house02', 'lighthouse')) else 'Individual placed model unverified'
            if key in placed:
                model = 'VY placed: ' + '; '.join(sorted(placed[key]))
            if klass == 'Same scene, menu':
                trigger = 'HC in-place clerk contact staged; native check pending' if town == 'Mesagoza' else 'In-place service; handler unverified'
                table.append([town, key, scene, dest, model, trigger, 'N/A', 'N/A',
                              'Mount and verify in-place menu; SV does not load a room'])
                continue
            if 't01house01' in key:
                table.append([town, key, scene, dest, model, 'OY wired, private', 'p1_ekhm',
                              'oy_door00b staged', 'Compose OY with current opening; native crossing unverified'])
                continue
            stage, route, ends = routes[key]
            room = ends[1]['area']
            if room == 'p1_um06' or stage == 'xb-city-01':
                batch[route] = ends
            trigger = 'Candidate pair only; VY event wiring absent' if room in ('p1_um06', 'p1_um13') else f'{stage} static'
            missing = ('Merge both contact aliases and register room on current exterior; verify return'
                       if room != 'p1_um13' else 'Compose guarded lighthouse pair and retain its story flag/demo dependency')
            table.append([town, key, scene, dest, model, trigger, room, 'Staged in ' + stage, missing])

    audit = (P / 'oy-doors-05/audit.md').read_text(encoding='utf-8')
    for line in audit.splitlines():
        if 'No placed exterior endpoint' not in line:
            continue
        columns = line.split('|')
        scene, key, room_event, inside = columns[1].replace('`', '').split(' / ') + columns[3].replace('`', '').split(' / ')
        scene, key, room_event, inside = (x.strip() for x in (scene, key, room_event, inside))
        if not scene.startswith(('town_t02', 'town_c01')):
            continue
        town = 'Los Platos' if scene.startswith('town_t02') else 'Mesagoza'
        room_name = room_event.removesuffix('_event')
        blocker = 'Find placed reciprocal exterior contact; interiors importer: verify/import ' + room_name
        model = 'VY placed: ' + '; '.join(sorted(placed[key])) if key in placed else 'Unverified placement'
        blocked[room_name] = {'source_scene': scene, 'source_contact': key, 'return_scene': room_event,
                              'return_contact': inside, 'missing': blocker}
        table.append([town, key, scene, room_event, model, 'No placed SV exterior contact found',
                      'Port import unverified', 'SV return only: ' + inside, blocker])
    assert len(blocked) == 10 and len(batch) == 7
    table[1:] = sorted(table[1:], key=lambda r: (['Cabo Poco', 'Cabo Poco approach', 'Los Platos', 'Mesagoza'].index(r[0]), r[1]))
    emit(OUT / 'doors-first-towns.tsv', table)
    with (OUT / 'door-wiring-xb2.json').open('w', encoding='utf-8') as stream:
        json.dump({'kind': 'unmounted reciprocal door endpoints',
                   'order': ['a_t01_i02', 'Los Platos (blocked)', *sorted(set(batch) - {'a_t01_i02'})],
                   'routes': batch, 'blocked': blocked,
                   'requires': {
                       'a_t01_i02': 'Merge the p1_wrlv entry leaf and p1_um06 return aliases; register p1_um06 with its oy-doors-05 light selectors.',
                       'city': 'Use the xb-city-01 scene registry and both DY room leaf aliases. Merge the p1_msc1 exteriors with the current VY city root; preserve CE Academy/gate contacts.',
                       'restaurants': 'Use HC in-place shop contacts where BZ has a shop menu instead of a destination room.',
                   }}, stream, indent=2)
        stream.write('\n')
    print(f'{len(pairs)-1} staged route variants; {len(table)-1} town records; {len(batch)} wiring pairs; {len(blocked)} blocked returns')


if __name__ == '__main__':
    main()


