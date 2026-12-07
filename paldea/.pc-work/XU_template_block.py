"""XU: do restored template colliders (VY's list, route tiles) duplicate existing colliders or block paths in use?
Per structure (XU_template_col.vy_tris): (a) duplicate = share of its upward-facing triangle centroids where the
current collider index (v2) already has a surface within 2 cm; (b) blocks = NPC spawn rows / scene poses / battle
positions (npc-heights4.json) and the opening route points inside its xz footprint (0.5 m grid over its triangles)
and within its height range. Route points: player landing on the court, court centre, Poco house door, the W6 Area
One trainers' spots (the opening walk inputs pass these).
    XU_template_block.py TILE ...   -> per structure: duplicate share, blocked NPCs / route points
"""
import json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XU_npc_heights4 as N4  # noqa: E402
import XU_template_col as T  # noqa: E402

ROUTE = {'land_beach': (2521.1, 27.505, -729.3), 'court_centre': (2519.6, 27.49, -729.3),
         'poco_house_door': (2302.43, 51.27, -742.53)}


def footprint(t, step=0.5):
    lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
    gx, gz = np.meshgrid(np.arange(lo[0], hi[0] + step, step), np.arange(lo[2], hi[2] + step, step))
    px, pz = gx.ravel(), gz.ravel()
    a, v0, v1 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    det = v0[:, 0] * v1[:, 2] - v0[:, 2] * v1[:, 0]
    det = np.where(np.abs(det) < 1e-12, np.nan, det)
    inside = np.zeros(len(px), bool)
    for k in range(0, len(px), 1024):
        dx, dz = px[k:k + 1024, None] - a[None, :, 0], pz[k:k + 1024, None] - a[None, :, 2]
        u = (dx * v1[None, :, 2] - dz * v1[None, :, 0]) / det
        v = (v0[None, :, 0] * dz - v0[None, :, 2] * dx) / det
        inside[k:k + 1024] = ((u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)).any(1)
    return set(zip(np.round(px[inside] / step).astype(int), np.round(pz[inside] / step).astype(int))), lo, hi


if __name__ == '__main__':
    npc = [r for r in json.loads(N4.OUT.read_text()) if abs(r['xyz'][0]) > 100]
    for tile in sys.argv[1:]:
        for name, scene, inter, c, t in T.vy_tris(tile):
            if not len(t):
                continue
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            up = t[(n[:, 1] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)) > 0.7]
            cen = up.mean(1)[:: max(1, len(up) // 200)]
            dup = np.mean([any(abs(h - y) <= 0.02 for h, _ in N4.hits(x, z, y - 0.1, y + 0.1)) for x, y, z in cen]) if len(cen) else 0
            fp, lo, hi = footprint(t)
            inside = lambda x, y, z: (round(x / 0.5), round(z / 0.5)) in fp and lo[1] - 0.5 <= y <= hi[1]  # noqa: E731
            blocked = sorted({f"{r['kind']}:{r['name']}" for r in npc if inside(*r['xyz'])})
            route = [k for k, p in ROUTE.items() if inside(*p)]
            print(f"{tile} {name:42s} tris {len(t):5d} duplicate {dup:4.0%} blocks {blocked[:4]}{'...' if len(blocked) > 4 else ''} route {route}")
