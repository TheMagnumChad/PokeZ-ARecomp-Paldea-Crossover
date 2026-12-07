"""Export reciprocal Mesagoza positions and unresolved Los Platos returns."""
import csv
import json
from math import dist, hypot
from pathlib import Path

import DY_city_people as dy
import UF_doors as uf
import XU_ground as xu

TEMP = Path('D:/Games/Paldea/temp')
OUT = TEMP / 'xb'


def main():
    pairs, missing = uf.endpoints()
    city = [(outer, inner) for outer, inner in pairs if outer['frame'] == 'mesagoza']
    assert len(city) == 7
    dy_rooms = {**dy.ROOMS, 'a_sch_entrance01': 'p1_acad'}
    models = json.loads((TEMP / 'vy/scene-diff-port.json').read_bytes())['rows']
    model_by_name = {row['name']: ';'.join(row['models']) for row in models if row['models']}
    spots = list(csv.DictReader((TEMP / 'xt/city2-c01.tsv').open(encoding='utf-8-sig'), delimiter='\t'))
    blocked = {}
    with (OUT / 'mesagoza-door-positions-xb5.tsv').open('x', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t')
        writer.writerow(['source_room', 'port_room', 'entry', 'source_scene', 'SV_door_xyz', 'SV_return_arrival_xyz',
                         'BZ_pose_error_m', 'placed_model', 'XU_at_arrival', 'nearest_XT_spawn_m', 'confidence'])
        for outer, inner in city:
            room = inner['source_zone']
            endpoint = uf.endpoint(outer, inner, 'p1_msc1')
            x, y, z = endpoint['arrival_xyz']
            height, ground = xu.snap(x, z, y)
            nearest = min(hypot(x - float(row['x']), z - float(row['z'])) for row in spots)
            writer.writerow([room, dy_rooms[room], outer['name'], outer['scene'], endpoint['xyz'], endpoint['arrival_xyz'],
                             round(dist(endpoint['xyz'], outer['source_xyz']), 5), model_by_name.get(outer['name'], ''),
                             f'{ground}: {height}', round(nearest, 2),
                             'High source position: reciprocal IDs and scene transform; exterior footprint not certified'])
        for row in missing:
            room = row['source_zone']
            info = uf.info(row)
            if room == 'a_c01_sandwich04':
                writer.writerow([room, '', info['destLocation'], info['destScene'], '', '', '', '', '', '',
                                 'Unresolved: return names an unplaced outside target; no scene-changing restaurant rows'])
            if room.startswith('a_t02_i'):
                pos, yaw = uf.du.pose(row['scene'], row['node_path'])
                blocked[room] = {
                    'exterior': None, 'interior': {'xyz': pos, 'yaw': yaw,
                        'source': {'scene': row['scene'], 'name': row['name']}},
                    'return_target': info['destLocation'], 'return_scene': info['destScene'],
                    'return_offset_local': info['destOffset'], 'return_witnesses': row['destination_witnesses'],
                    'status': 'unproven; no placed exterior contact or safe room-specific arrival',
                }
    assert len(blocked) == 9 and all(not r['return_witnesses'] for r in blocked.values())
    unmounted = {'kind': 'unmounted door endpoint audit', 'routes': {}, 'unresolved': blocked,
                 'visual_candidates': 'los-platos-geometry-xb5.tsv'}
    with (OUT / 'los-platos-door-endpoints-xb5.json').open('x', encoding='utf-8') as stream:
        json.dump(unmounted, stream, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
