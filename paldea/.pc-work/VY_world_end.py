"""VY: SV world-end walls (world/scene/parts/field/streaming_event/world_end_collision, 45 ObjectTemplates) ->
D:/Games/Paldea/temp/vy/world-end-walls.tsv for XU. Per root: name, tile, route flag, world translation, rotation (rad),
scale; the solid 'wall' box (inline CollisionComponent floats, as stored: size x, y, z, offset) and the 'world_end'
trigger box (WorldEndWallTrigger.hx + PropertySheet field_world_end Velocity = push-back speed). Usage: VY_world_end.py"""
import csv, struct
import BZ_transitions as bz
import W4_scene_write as W
import W6C_scene as S6

P = 'world/scene/parts/field/streaming_event/world_end_collision_/world_end_collision_0.trscn'
ROUTE = ('04_01', '05_01', '04_02', '05_02', '04_03', '05_03')


def floats(b, idx):
    f = struct.unpack_from(f'<{len(b) // 4}f', b)
    return [round(f[i], 3) for i in idx]


def main():
    import W4V_layers as L
    reg = L.region('p1_wrld'); rows = []
    for o in [o for o in W.parse(bytes(L.violet([P])[P]))['objects'] if o['type'] == 'trinity_ObjectTemplate']:
        sc, rot, tr = bz.srt(bz.reader(o['payload']).root, o['type'])
        wall = o['children'][0]; inner = o['children'][1]
        trig = next(c for c in inner['children'] if c['type'] == 'trinity_CollisionComponent')
        sheet = next(c for c in inner['children'] if c['type'] == 'trinity_PropertySheet')
        try:
            vel = bz.map_change(bz.reader(sheet['payload']).root).get('Velocity', '')
        except Exception:
            vel = 'undecoded'
        tile = L.tile_of(reg, tr[0], tr[2]) or 'outside'
        rows.append([S6.name(o), tile, 'yes' if tile in ROUTE else '', *[','.join(f'{v:.3f}' for v in x) for x in (tr, rot, sc)],
                     ','.join(map(str, floats(wall['payload'], (35, 36, 37, 40)))), ','.join(map(str, floats(trig['payload'], (36, 37, 38)))),
                     ','.join(f'{v:.3f}' for v in (S6.pose(inner) or [0, [0, 0, 0]])[1]), vel])
    with open('D:/Games/Paldea/temp/vy/world-end-walls.tsv', 'w', newline='') as f:
        w = csv.writer(f, delimiter='\t')
        w.writerow(['name', 'tile', 'route', 'translation', 'rotation_rad', 'scale', 'wall_box_size_xyz_offset', 'trigger_box_size_xyz',
                    'trigger_node_rotation', 'push_velocity'])
        w.writerows(rows)
    print(len(rows), 'walls;', sum(1 for r in rows if r[2]), 'on route')


if __name__ == '__main__':
    main()
