"""XA: room navmesh v3 = v2's 0.5 m floor grid with flat runs merged into large convex faces (static).

Stock rooms are small (t1_i001: 85 faces, 18,908 B). v2 makes one quad per 0.5 m cell (Academy entrance 32,767 faces,
5 MB). v3 merges each maximal axis-aligned rectangle of cells at the same height (+-2 cm) into ONE face (side
<= MAX_SIDE cells). Every face keeps all grid corners along its border as (collinear) vertices, so neighbouring faces
of any size still share exact edges (no T-junctions); stairs and slopes stay per cell. Same driver/stage as v1/v2.
  XA_room_nav3.py build --area p1_eh00 --pin <run>/vp-shared.json [--extra ROMFS ...] [--out DIR]
  XA_room_nav3.py --check DIR
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import UI_navmesh as U  # noqa: E402
import XA_room_nav as V1  # noqa: E402
import XA_room_nav2 as V2  # noqa: E402

FLAT, MAX_SIDE = 0.02, 16


def mesh_merged(fl):
    m = U.Mesh()
    corner = {}

    def vid(ci, cj, h):
        for key, v in corner.get((ci, cj), []):
            if abs(key - h) <= V2.STEP:
                return v
        v = len(m.verts)
        m.verts.append((ci * V2.CELL, h, cj * V2.CELL))
        corner.setdefault((ci, cj), []).append((h, v))
        return v
    todo = {(i, j, h) for (i, j), hs in fl.items() for h in hs}
    lvl = {}                                          # (i, j) -> [h]
    for i, j, h in todo:
        lvl.setdefault((i, j), []).append(h)

    def has(i, j, h):
        return any(abs(x - h) <= FLAT and (i, j, x) in todo for x in lvl.get((i, j), ()))

    def take(i, j, h):
        x = next(x for x in lvl[(i, j)] if abs(x - h) <= FLAT and (i, j, x) in todo)
        todo.discard((i, j, x))
    for i, j, h in sorted(todo, key=lambda t: (t[1], t[0], t[2])):
        if (i, j, h) not in todo:
            continue
        w = 1
        while w < MAX_SIDE and has(i + w, j, h):
            w += 1
        d = 1
        while d < MAX_SIDE and all(has(i + k, j + d, h) for k in range(w)):
            d += 1
        for a in range(w):
            for b in range(d):
                take(i + a, j + b, h)
        ring = ([(i + a, j) for a in range(w)] + [(i + w, j + b) for b in range(d)]
                + [(i + w - a, j + d) for a in range(w)] + [(i, j + d - b) for b in range(d)])
        ids = [vid(ci, cj, h) for ci, cj in ring]
        if U._newell_y([m.verts[v] for v in ids]) >= 0:
            ids.reverse()
        n = len(ids)
        m.faces.append((len(m.edges), n))
        m.edges += [[ids[k], ids[(k + 1) % n], U.NONE, U.NONE, U.EDGE_ORIGINAL, 0] for k in range(n)]
        m.tags.append(0)
    U.relink(m)
    comp = U.components(m)
    area = Counter()
    for f in range(len(m.faces)):
        pts = m.face_points(f)
        a = 0.5 * abs(sum(p[0] * q[2] - q[0] * p[2] for p, q in zip(pts, pts[1:] + pts[:1])))
        area[comp[f]] += a
    return U.subset(m, [f for f in range(len(m.faces)) if area[comp[f]] >= V2.MIN_AREA])


def main(argv):
    if argv[:1] == ['--check']:
        return V1.cmd_check(argparse.Namespace(dir=argv[1]))
    V1.mesh_from = lambda tris: mesh_merged(V2.floors(tris))
    return V1.main(argv)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
