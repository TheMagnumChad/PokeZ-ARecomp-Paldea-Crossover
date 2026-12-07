"""XU: Poco court heights (static). Vertical ray at (x, z): top of the court's visual mesh (objects_un_t01court01, placed
by p1_nt01m), top of the court collider blocks (p1nt01m_terrain*), top of the sand terrain collider (p1_0501_terrain*).
Reads the store files the game mounts (converted colliders: verts / 512 world, hknp quads (a,b,c,d) -> 2 tris).
    XU_court_heights.py [x z ...]   -> heights in m at the court centre, its edges and any given points
"""
import math, struct, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XA_col_attr as A  # noqa: E402
import W4_ground_blend as G  # noqa: E402

STORE = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs/field_graphic')
COURT = STORE / 'terrain_model/objects_un_t01court01/objects_un_t01court01.trmsh'
POS, YAW = np.array([2519.44, 27.49, -728.821]), 1.253     # p1_nt01m court object (payload floats @92..108)
COURT_COL = 'paldea_scene/p1nt01m_terrain/p1nt01m_terrain*.trcol'
SAND_COL = 'paldea_scene/p1_0501_terrain/p1_0501_terrain*.trcol'


def col_tris(path):
    tg = A.U.H.Tagfile(path.read_bytes())
    r = tg.decode_item(9, depth=1)[0]
    v = np.array(A.block_verts(path.read_bytes()))
    _, so, n, _ = tg.array_rows(r['primitives']['@arr'])
    tris = []
    for k in range(n):
        a, b, c, d = struct.unpack_from('<4B', tg.data, so + 4 * k)
        tris.append((a, b, c))
        if d != c:
            tris.append((a, c, d))
    return v[np.array(tris)]


def court_tris(yaw_sign):
    ms = G.fb_read(COURT.read_bytes(), 'trmsh')
    bf = G.fb_read((COURT.parent / ms['bufferFilePath']).read_bytes(), 'trmbf')
    out = {}
    c, s = math.cos(yaw_sign * YAW), math.sin(yaw_sign * YAW)
    rot = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    for m, b in zip(ms['Meshes'], bf['TRMeshBuffers']):
        st = m['vertexDeclaration'][0]['vertexElementSizes'][0]['elementSize']
        vb = bytes(b['VertexBuffer'][0]['Bytes'])
        pos = np.frombuffer(vb, np.uint8).reshape(-1, st)[:, :12].copy().view('<f4').reshape(-1, 3).astype(float)
        idx = np.frombuffer(bytes(b['IndexBuffer'][0]['Bytes']), '<u4' if m.get('IndexType') == 'INT' else '<u2')
        out[m['Name']] = (pos @ rot.T + POS)[idx[:len(idx) // 3 * 3].reshape(-1, 3)]
    return out


def top(tris, x, z):
    """Highest surface y of the triangles at (x, z), or None."""
    best = None
    for t in tris:
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = t
        d = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
        if abs(d) < 1e-12:
            continue
        a = ((z1 - z2) * (x - x2) + (x2 - x1) * (z - z2)) / d
        b = ((z2 - z0) * (x - x2) + (x0 - x2) * (z - z2)) / d
        if a >= -1e-6 and b >= -1e-6 and a + b <= 1 + 1e-6:
            y = a * y0 + b * y1 + (1 - a - b) * y2
            best = y if best is None else max(best, y)
    return best


def load():
    court_col = np.concatenate([col_tris(p) for p in sorted(STORE.glob(COURT_COL))])
    sand = np.concatenate([col_tris(p) for p in sorted(STORE.glob(SAND_COL))])
    lo, hi = court_col[..., [0, 2]].reshape(-1, 2).min(0), court_col[..., [0, 2]].reshape(-1, 2).max(0)
    # pick the yaw sign whose court footprint best matches the court collider block 0001
    blk = col_tris(STORE / 'paldea_scene/p1nt01m_terrain/p1nt01m_terrain0001.trcol')[..., [0, 2]].reshape(-1, 2)
    best = None
    for sg in (1, -1):
        vis = court_tris(sg)
        allv = np.concatenate([t.reshape(-1, 3) for t in vis.values()])[:, [0, 2]]
        err = np.abs(allv.min(0) - blk.min(0)).sum() + np.abs(allv.max(0) - blk.max(0)).sum()
        if best is None or err < best[0]:
            best = (err, sg, vis)
    return court_col, sand, best


def report(points):
    court_col, sand, (err, sg, vis) = load()
    names = list(vis)
    print(f'yaw sign {sg}, footprint mismatch vs collider block 0001 {err:.2f} m; meshes {names}')
    for name, (x, z) in points:
        v = {n: top(t, x, z) for n, t in vis.items()}
        vt = max((y for y in v.values() if y is not None), default=None)
        c, s = top(court_col, x, z), top(sand, x, z)
        f = lambda y: '  none ' if y is None else f'{y:8.3f}'
        dc = '' if None in (vt, c) else f' col-vis {100 * (c - vt):+6.1f} cm'
        ds = '' if None in (vt, s) else f' sand-vis {100 * (s - vt):+6.1f} cm'
        print(f'{name:10s} ({x:.2f},{z:.2f}) visual{f(vt)} courtcol{f(c)} sand{f(s)}{dc}{ds}')


if __name__ == '__main__':
    pts = [('centre', (POS[0], POS[2]))]
    for k, (dx, dz) in enumerate(((6, 0), (-6, 0), (0, 5), (0, -5), (10, 0), (-10, 0), (0, 8), (0, -8))):
        c, s = math.cos(YAW), math.sin(YAW)
        pts.append((f'off{dx:+d},{dz:+d}', (POS[0] + c * dx + s * dz, POS[2] - s * dx + c * dz)))
    a = [float(x) for x in sys.argv[1:]]
    pts += [(f'arg{i}', (a[2 * i], a[2 * i + 1])) for i in range(len(a) // 2)]
    report(pts)
