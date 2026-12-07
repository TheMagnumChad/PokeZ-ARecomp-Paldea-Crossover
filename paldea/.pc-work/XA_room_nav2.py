"""XA: room navmesh v2 - from a 0.5 m height grid of the room's walkable collider surfaces (static).

v1 (XA_room_nav.py) welded the collider triangles directly; converted room colliders overlap (coplanar duplicates across
blocks), so most edges were shared by > 2 faces and the islands were dropped (p1_eh00: 384 walkable triangles -> 4 faces).
v2 rasterises every walkable triangle (normal_y >= 0.707) onto a CELL grid: per cell the walkable heights, merged
within 0.1 m; a height is a floor level when no other walkable surface lies 0.3..1.8 m above it (so table tops and
shelves over the floor do not hide it; furniture tops stay as their own small islands and are dropped < MIN_AREA).
Each floor cell is a quad; corners are shared between neighbouring cells whose heights are within STEP (stairs and
ramps connect, ledges do not). Writer, scenes, imap and links as v1 (same stage layout, same --check).
  XA_room_nav2.py build --area p1_eh00 --pin <run>/vp-shared.json [--extra ROMFS ...] [--out DIR]
"""
import argparse
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import UI_navmesh as U  # noqa: E402
import XA_room_nav as V1  # noqa: E402

CELL, STEP, MIN_AREA = 0.5, 0.4, 4.0


def floors(tris):
    cells = defaultdict(list)
    for a, b, c in tris:
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        z0, z1 = min(a[2], b[2], c[2]), max(a[2], b[2], c[2])
        for i in range(math.floor(x0 / CELL), math.floor(x1 / CELL) + 1):
            for j in range(math.floor(z0 / CELL), math.floor(z1 / CELL) + 1):
                h = U._tri_height((i + .5) * CELL, (j + .5) * CELL, a, b, c)
                if h is not None:
                    cells[i, j].append(h)
    out = {}
    for k, hs in cells.items():
        hs = sorted(hs)
        lv = []
        for h in hs:
            if not lv or h - lv[-1] > 0.1:
                lv.append(h)
        out[k] = [h for h in lv if not any(0.3 <= o - h <= 1.8 for o in lv)]
    return out


def mesh_from_grid(fl):
    m = U.Mesh()
    corner = {}                                   # (ci, cj, level key) -> vertex id

    def vid(ci, cj, h):
        for (key, v) in corner.get((ci, cj), []):
            if abs(key - h) <= STEP:
                return v
        v = len(m.verts)
        m.verts.append((ci * CELL, h, cj * CELL))
        corner.setdefault((ci, cj), []).append((h, v))
        return v
    for (i, j), hs in sorted(fl.items()):
        for h in hs:
            ring = [vid(i, j, h), vid(i, j + 1, h), vid(i + 1, j + 1, h), vid(i + 1, j, h)]
            if len(set(ring)) < 3:
                continue
            if U._newell_y([m.verts[v] for v in ring]) >= 0:
                ring.reverse()
            m.faces.append((len(m.edges), 4))
            m.edges += [[ring[k], ring[(k + 1) % 4], U.NONE, U.NONE, U.EDGE_ORIGINAL, 0] for k in range(4)]
            m.tags.append(0)
    U.relink(m)
    comp = U.components(m)
    from collections import Counter
    size = Counter(comp)
    return U.subset(m, [f for f in range(len(m.faces)) if size[comp[f]] * CELL * CELL >= MIN_AREA])


def main(argv):
    if argv[:1] == ['--check']:
        return V1.cmd_check(argparse.Namespace(dir=argv[1]))
    V1.mesh_from = lambda tris: mesh_from_grid(floors(tris))   # same build driver, grid mesh
    return V1.main(argv)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
