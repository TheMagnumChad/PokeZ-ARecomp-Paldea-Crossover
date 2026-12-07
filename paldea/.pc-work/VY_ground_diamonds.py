"""VY: (1) the 85c2t green diamonds: vy87 split triangles near the court whose centroid draws grass very differently in
its three sub-triangles (largest grass-share jump across the centroid's edges); (2) fidelity vs a full per-vertex blend
(SV-like, all layers): per-vertex sRGB error of the drawn blend for store / pin. Usage: VY_ground_diamonds.py
"""
import numpy as np
import W4_ground_blend as G, VY_ground_pairfix as F, VY_ground_pinwheel as P, VY_ground_edgemetric as E
from W4_area_import import TILE_TEXELS, TILE_WORLD
texel = TILE_WORLD / TILE_TEXELS; rows = []; err = {'store': [], 'pin': []}
for k, base, words, size, origin, si, sj, sp, cells in F.tile_iter('05_01'):
    side = cells + 1; c0, r0 = si * cells, sj * cells; x0, z0 = float(origin[0]), float(origin[1])
    w = G.vertex_weights(sp, c0, r0, cells).astype(np.float64)
    a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel(); b, c, d = a + side, a + side + 1, a + 1
    tris = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]); tris = tris[F.store_mask(base, tris, cells)]
    full = E.colour(w)
    for sc in ('store', 'pin'):
        T, TW = E.scheme_tris(w, tris, sc); m = T < len(w)
        err[sc].append(np.abs(E.colour(TW[m]) - full[T[m]]).max(1))
    A, B, three, dom = F.pairs_new(w, tris)
    for ti in np.where(three)[0]:
        t = tris[ti]; cw = w[t].mean(0); dd = dom[ti]
        g = [cw[0] / max(cw[x] + cw[y], 1e-9) if 0 in (x, y) else 0.0 for x, y in ((dd[0], dd[1]), (dd[1], dd[2]), (dd[2], dd[0]))]
        col, row = (c0 + t % side).mean(), (r0 + t // side).mean(); X, Z = x0 + col * texel, z0 + row * texel
        dist = np.hypot(X - 2519.44, Z + 728.82)
        if dist < 30 and 0 in dd:
            rows.append((max(g) - min(g), k, int(ti), round(X, 1), round(Z, 1), round(dist, 1), [int(x) for x in dd], [round(x, 2) for x in g]))
rows.sort(reverse=True)
print('split triangles with grass within 30 m of the court:', len(rows))
for r in rows[:6]:
    print('jump %.2f sub %d tri %d at (%.1f, %.1f) %.1f m doms %s centroid grass share per sub-triangle %s' % r)
for sc, v in err.items():
    v = np.concatenate(v); print(sc, 'vertex colour error vs full blend: mean %.2f p99 %.1f max %.1f' % (v.mean(), np.percentile(v, 99), v.max()))
