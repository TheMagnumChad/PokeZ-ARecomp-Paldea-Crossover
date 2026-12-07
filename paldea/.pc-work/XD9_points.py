"""XD9: each Titan phase point against SV's OWN ground and collision for its tile (read-only).
  hf      = SV heightfield ground at the point (W4 tile .trhf words, XU_collider_error.hf_grid: the visible ground)
  hf_r8   = min/max SV ground within 8 m (a cliff face shows as max >= point y > min)
  sv_obj  = SV template/prefab collision under/over the point (XU_template_col.world_tris: the rock/ledge/structure
            colliders W4 dropped), heights of every triangle hit by a vertical ray, + nearest such object in 15 m
  mounted = walkable collider surfaces at the point in XU's index v2 (pin + XU staged + group)
Writes D:/Games/Paldea/temp/xd/titan-points.json. Usage: XD9_points.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XU_collider_error as CE  # noqa: E402
import XU_template_col as TC  # noqa: E402
import XU_ground  # noqa: E402

ROUTES = Path('D:/Games/Paldea/pc-agent-20261114/private/un/titans-06-stock/routes.json')
OUT = Path('D:/Games/Paldea/temp/xd/titan-points.json')
EXTRA = {'JIMEN': [('phase1 great tusk', (628.05, 206.60, -2822.59))],
         'DRAGON': [('phase2 tatsugiri', (1373.84, 49.58, -4075.16))]}


def tile_of(x, z):
    return f'{math.floor(x / 500):02d}_{math.floor(-z / 500):02d}'


def ray(tris, x, z):
    """Heights where a vertical line at (x, z) meets the triangles (n,3,3)."""
    if not len(tris):
        return []
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    v0, v1 = b - a, c - a
    det = v0[:, 0] * v1[:, 2] - v0[:, 2] * v1[:, 0]
    ok = np.abs(det) > 1e-12
    a, v0, v1, det = a[ok], v0[ok], v1[ok], det[ok]
    dx, dz = x - a[:, 0], z - a[:, 2]
    u = (dx * v1[:, 2] - dz * v1[:, 0]) / det
    v = (v0[:, 0] * dz - v0[:, 2] * dx) / det
    hit = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
    return sorted(round(float(h), 2) for h in (a[:, 1] + u * v0[:, 1] + v * v1[:, 1])[hit])


def main():
    grids, objs, out = {}, {}, {}
    for r in json.loads(ROUTES.read_text(encoding='utf-8')):
        pts = [(f"phase{p['order']}", tuple(p['point']['xyz'])) for p in r['phases']] + EXTRA.get(r['key'], [])
        for name, (x, y, z) in pts:
            t = tile_of(x, z)
            if t not in grids:
                grids[t] = CE.hf_grid(t)
                objs[t] = TC.world_tris(t)
            g, x0, z0, n = grids[t]
            step = 500.0 / 512
            c, rr = (x - x0) / step, (z - z0) / step
            ci, ri = int(round(c)), int(round(rr))
            k = int(math.ceil(8 / step))
            win = g[max(ri - k, 0):ri + k + 1, max(ci - k, 0):ci + k + 1]
            hf = float(g[min(max(ri, 0), n - 1), min(max(ci, 0), n - 1)])
            under, near = [], []
            for oname, kind, inter, cen, tris in objs[t]:
                tris = np.asarray(tris, dtype=np.float64).reshape(-1, 3, 3)
                h = ray(tris, x, z)
                if h:
                    under.append({'object': oname, 'heights': h[:6]})
                d = float(np.hypot(cen[0] - x, cen[2] - z))
                if d <= 15 and len(tris):
                    near.append((round(d, 1), oname, round(float(tris[..., 1].max()), 1)))
            mounted = sorted(round(float(h), 2) for h, ny in XU_ground.surfaces(x, z, y - 120, y + 30) if ny >= 0.7)
            out[f"{r['titan']} {name}"] = {
                'xyz': [round(x, 2), round(y, 2), round(z, 2)], 'tile': t,
                'hf': round(hf, 2), 'hf_r8': [round(float(win.min()), 2), round(float(win.max()), 2)],
                'sv_obj_under': under, 'sv_obj_near15': sorted(near)[:5], 'mounted_walkable': mounted[-6:]}
    OUT.write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items():
        print(k, v['tile'], 'y', v['xyz'][1], 'hf', v['hf'], 'r8', v['hf_r8'],
              'obj', [(o['object'][:28], o['heights'][-1]) for o in v['sv_obj_under']][:3],
              'near', v['sv_obj_near15'][:2], 'mounted', v['mounted_walkable'][-3:])


if __name__ == '__main__':
    main()
