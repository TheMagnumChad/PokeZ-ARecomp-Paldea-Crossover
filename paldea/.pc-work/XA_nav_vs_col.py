"""XA: SV-converted navmesh vs XU's refined colliders on the route tiles (static, read-only).

The navmesh (XA_navmesh / UI_navmesh) is SV's own ter_navmesh converted, NOT derived from our collider blocks. This
measures, per navmesh face centroid (land faces; SV water faces = tag 2 skipped): the height gap to the nearest
walkable collider surface (XU_ground.surfaces, normal_y >= 0.707, sea plane 27.0 ignored), faces with no collider
within 3 m, and faces whose centroid sits inside a structure block of xu-world-col-03 (restored structures,
signposts, world-end walls: bbox from XU's col-index-v2, blocks taller than 1 m).

  XA_nav_vs_col.py [--tiles 04_01 05_01 04_02 05_02 06_02 04_03 05_03] [--step N]
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
ROUTE = ['04_01', '05_01', '04_02', '05_02', '06_02', '04_03', '05_03']
OUT = Path('D:/Games/Paldea/temp/xa/nav-vs-col.json')


def nav_mesh(tiles):
    import UI_navmesh as U
    import XA_navmesh as X
    boxes = X.tile_boxes(tiles)
    m, _ = U.world_mesh('p1_wrlv', X.section_uids([b for b, _ in boxes.values()]))
    keep = [f for f in range(len(m.faces))
            if any(x0 <= U.face_centroid(m.face_points(f))[0] < x1 and z0 <= U.face_centroid(m.face_points(f))[2] < z1
                   for (x0, z0, x1, z1), _ in boxes.values())]
    return U.drop_small_islands(U.subset(m, keep)), U


def structures(tiles):
    idx = json.loads(Path('D:/Games/Paldea/temp/xu/col-index-v2.json').read_text())
    keys = {f'p1c{t.replace("_", "")}_terrain' for t in tiles}
    out = []
    for k, b in idx.items():
        if '/xu-world-col-03/' in k and k.split('/')[-2] in keys and b[4] - b[1] > 1.0:
            out.append((k.split('/')[-1], b))
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tiles', nargs='*', default=ROUTE)
    ap.add_argument('--step', type=int, default=1)
    a = ap.parse_args(argv)
    import XU_ground as G
    m, U = nav_mesh(a.tiles)
    st = structures(a.tiles)
    per = defaultdict(Counter)
    errs = defaultdict(list)
    inside = defaultdict(Counter)
    for f in range(0, len(m.faces), a.step):
        c = U.face_centroid(m.face_points(f))
        tile = f'{int(c[0] // 500):02d}_{int(-c[2] // 500):02d}'
        if m.tags[f] == 2:
            per[tile]['water face (skipped)'] += 1
            continue
        hs = [h for h, ny in G.surfaces(c[0], c[2], c[1] - 3, c[1] + 3) if ny >= 0.707 and abs(h - 27.0) > 0.02]
        if not hs:
            per[tile]['no walkable collider within 3 m'] += 1
        else:
            e = min(abs(h - c[1]) for h in hs)
            errs[tile].append(e)
            per[tile]['<=0.10 m' if e <= .1 else '0.10-0.30 m' if e <= .3 else '0.30-1.0 m' if e <= 1 else '>1 m'] += 1
        for name, b in st:
            if b[0] <= c[0] <= b[3] and b[2] <= c[2] <= b[5] and b[1] - 0.5 <= c[1] <= b[4]:
                inside[tile][name] += 1
    rep = {}
    for tile in sorted(per):
        e = sorted(errs[tile])
        rep[tile] = {'faces': dict(per[tile]),
                     'height_gap_p50_p95_max': [round(e[len(e) // 2], 3), round(e[int(len(e) * .95)], 3), round(e[-1], 2)] if e else None,
                     'faces_inside_structure_blocks': sum(inside[tile].values()),
                     'structure_blocks_hit': len(inside[tile])}
    rep['_structure_blocks_tested'] = len(st)
    OUT.write_text(json.dumps(rep, indent=1), encoding='utf-8')
    for k, v in rep.items():
        print(k, v)
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
