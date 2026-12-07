"""Read-only collider and doorway audit for XB6."""
import csv
import json
from math import hypot
from pathlib import Path

import numpy as np
import DY_city_people as dy
import UF_doors as uf
import XB5_positions as xb5
import XU_ground as xu
from XU_npc_heights4 import H

T = Path('D:/Games/Paldea/temp/xb')


def write(name, header, rows):
    with (T / name).open('x', encoding='utf-8', newline='') as f:
        out = csv.writer(f, delimiter='\t')
        out.writerow(header)
        out.writerows(rows)


def main():
    bounds = json.loads(xu.INDEX.read_bytes())
    # Mesh points, local collision and terrain-hole checks are independent of room names.
    visual = list(xb5.geometry())
    samples = [(i / 4, j / 4) for i in range(-8, 9) for j in range(-8, 9) if i*i + j*j <= 64]
    ground_rows = []
    for name, (x, y, z), _, _ in visual:
        near = [(k, b) for k, b in bounds.items() if b[0] <= x+2 and b[3] >= x-2
                and b[2] <= z+2 and b[5] >= z-2 and b[1] < y+5 and b[4] > y-5]
        sources = {}
        for tier, match in (
            ('xu-col-03', lambda k: '/xu-terrain-col-03/' in k),
            ('town', lambda k: Path(k).parent.name.startswith(('p1n', 'p1_y'))),
            ('other', lambda k: '/xu-terrain-col-03/' not in k and not Path(k).parent.name.startswith(('p1n', 'p1_y'))),
        ):
            keys = [k for k, _ in near if match(k)]
            sources[tier] = f'{len(keys)}: ' + ', '.join(Path(k).name for k in keys[:6])
        found = []
        for dx, dz in samples:
            hits = xu.surfaces(x+dx, z+dz, y-5, y+5)
            found.extend((dx, dz, h, n) for h, n in hits)
        walk = [a for a in found if a[3] >= .707 and y-2 <= a[2] <= y+1.5]
        nearest = min(walk, key=lambda a: hypot(*a[:2])) if walk else None
        ground_rows.append([name, (x,y,z), len(samples), len(walk), nearest,
                            len(found), min((h for _,_,h,_ in found), default=None),
                            max((h for _,_,h,_ in found), default=None), *sources.values()])
    write('los-platos-no-ground.tsv', ['house_scene_node','panel_xyz','disk_samples_0.25m',
          'walkable_hits_near_authored_height','nearest_walkable_dx_dz_y_normal','all_hits_y_plusminus_5m',
          'min_y','max_y','refined_tile_bbox_members','town_bbox_members','other_bbox_members'], ground_rows)

    pairs, missing = uf.endpoints()
    matches = []
    for row in missing:
        room = row['source_zone']
        if not room.startswith('a_t02_i'):
            continue
        pos, yaw = uf.du.pose(row['scene'], row['node_path'])
        try:
            _, _, _, tris = uf.du.geometry(room)
            t = np.asarray(tris).reshape(-1, 3, 3)
            normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            length = np.linalg.norm(normal, axis=1)
            floor = t[(abs(normal[:, 1]) >= .707*length) & (length > 0)
                      & (abs(t[:, :, 1].mean(axis=1) - pos[1]) < .55)]
            pts = floor.reshape(-1,3)
            lo, hi = pts.min(0), pts.max(0)
            dim = (round(hi[0]-lo[0],2),round(hi[2]-lo[2],2))
            walls = {'west':abs(pos[0]-lo[0]),'east':abs(pos[0]-hi[0]),
                     'south (-Z)':abs(pos[2]-lo[2]),'north (+Z)':abs(pos[2]-hi[2])}
            side = min(walls, key=walls.get)
            estimate = f'{side}; {walls[side]:.2f} m from floor bound'
        except (ValueError, KeyError) as error:
            dim, estimate = None, f'Floor unresolved: {error}'
        target = uf.info(row)['destLocation']
        matches.append([room,target,pos,round(yaw,3),dim,estimate,
                        'Unassigned; either visual geometry candidate is unlabeled',
                        'Very low: suffix is return order, rotation not tied to exterior'])
    assert len(matches) == 9
    write('los-platos-room-matches-xb6.tsv', ['SV_room','return_target','interior_door_xyz','interior_yaw_rad',
          'walkable_floor_xz_span_m','closest_floor_bound','best_supported_match','confidence'], matches)

    city = {}
    checks = []
    shop, _ = dy.shops()
    for outer, inner in pairs:
        if outer['frame'] != 'mesagoza':
            continue
        room = inner['source_zone']
        ends = shop.get(room)
        if ends is None:
            ends = [uf.endpoint(outer, inner, 'p1_msc1'), uf.endpoint(inner, outer, 'p1_acad')]
        city[room] = ends
        x, y, z = ends[0]['arrival_xyz']
        hitsets = [xu.snap(x+dx,z+dz,y) for dx,dz in ((0,0),(.3,0),(-.3,0),(0,.3),(0,-.3))]
        heights = [h for h, status in hitsets if status == 'collider']
        footprint = [Path(k).name for k,b in bounds.items()
                     if Path(k).parent.name.startswith(('p1n','p1_y')) and b[0] <= x <= b[3] and b[2] <= z <= b[5]
                     and b[1] <= y+1.5 and b[4] >= y-2]
        checks.append([room,(x,y,z),*hitsets[0],len(heights),round(max(heights)-min(heights),3) if heights else '',
                       '; '.join(sorted(set(footprint))), 'Collider samples alone do not certify stairs or building footprint'])
    assert len(city) == 7
    with (T / 'mesagoza-door-pairs-xb6.json').open('x', encoding='utf-8') as f:
        json.dump({'kind':'unmounted reciprocal endpoints','native_verified':False,'routes':city}, f, indent=2)
        f.write('\n')
    write('mesagoza-door-ground-xb6.tsv',['room','arrival_xyz','ground_y','ground_status','walkable_samples_of_5',
          'height_span_0.3m','intersecting_town_collider_aabbs','limitation'],checks)


if __name__ == '__main__':
    main()
