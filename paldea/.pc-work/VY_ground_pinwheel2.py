"""VY: vy88 variant with colour-aware supports (VY15 item 1). Same continuity rule as VY_ground_pinwheel (each vertex one
<= 2-layer blend, every triangle's corners together <= 2 layers, 3-dominant junctions -> pinwheels), but the choices
that throw colour away are made by SV's own full blend at that vertex (all layers, G.layer_means) instead of by weight:
  - start: each vertex's best 1- or 2-layer approximation of its full colour (from its top 4 layers);
  - a triangle needing 3+ layers drops the minor whose removal adds the least colour error over its corners;
  - pinwheel corners go pure in the layer (of their support) closest to their full colour.
Inner pinwheel triangle shrunk to EPS = 1 mm (local sub-mesh coordinates, f32 step ~8 um).
Usage: VY_ground_pinwheel2.py count TILES | build OUT_DIR [TILES] | err TILES
"""
import sys
from itertools import combinations

import numpy as np

import W4_ground_blend as G
import VY_ground_pairfix as F
import VY_ground_pinwheel as P

MEAN = G.layer_means()
P.EPS = 0.001


def lin_err(w, sup_row, v):
    """colour error (linear RGB, max channel) of vertex v drawn with support sup_row (renormalised)."""
    ls = [l for l in sup_row if l >= 0]
    ws = w[v, ls]; s = ws.sum()
    c = (ws / s) @ MEAN[ls] if s > 1e-9 else MEAN[ls[0]]
    return float(np.abs(c - w[v] @ MEAN).max())


def best_support(w):
    full = w @ MEAN; top = np.argsort(-w, 1)[:, :4]; sup = np.full((len(w), 2), -1)
    best = np.full(len(w), np.inf)
    for cand in [(i,) for i in range(4)] + list(combinations(range(4), 2)):
        ls = top[:, list(cand)]; ws = np.take_along_axis(w, ls, 1); s = ws.sum(1, keepdims=True)
        ok = s[:, 0] > 1e-9
        c = np.where(ok[:, None], np.einsum('vk,vkc->vc', ws / np.maximum(s, 1e-9), MEAN[ls]), np.inf)
        e = np.abs(c - full).max(1)
        better = e < best - 1e-12
        best[better] = e[better]; sup[better, 0] = ls[better, 0]; sup[better, 1] = ls[better, 1] if len(cand) == 2 else -1
    sw = (sup[:, 1] >= 0) & (np.take_along_axis(w, np.maximum(sup, 0), 1)[:, 1] > np.take_along_axis(w, sup[:, :1], 1)[:, 0])
    sup[sw] = sup[sw][:, ::-1]                                     # slot 0 = the stronger layer (the vertex's "dominant")
    return sup


def fade(w, tris, minor=0.0):
    sup = best_support(w); bad = np.zeros(len(tris), bool)
    for _ in range(100):
        s = np.sort(sup[tris].reshape(len(tris), 6), 1)
        nl = ((s[:, 1:] != s[:, :-1]) & (s[:, 1:] >= 0)).sum(1) + (s[:, 0] >= 0)
        need = np.where((nl > 2) & ~bad)[0]
        if not len(need):
            break
        for t in need:
            cs = tris[t]; layers = set(sup[cs].ravel().tolist()) - {-1}
            if len(layers) <= 2:
                continue
            doms = set(sup[cs, 0].tolist()); minors = [l for l in layers if l not in doms]
            if minors:
                def cost(l):
                    return sum(lin_err(w, [sup[c, 0], -1], c) - lin_err(w, sup[c], c) for c in cs if sup[c, 1] == l)
                l = min(minors, key=cost)
                sup[cs[sup[cs, 1] == l], 1] = -1
            elif len(doms) == 3:
                bad[t] = True
                for c in cs:                                        # pure in the support layer closest to SV's colour
                    opts = [l for l in sup[c] if l >= 0]
                    sup[c] = [min(opts, key=lambda q: lin_err(w, [q, -1], c)), -1]
            else:
                for c in cs:
                    if sup[c, 1] >= 0 and {sup[c, 0], sup[c, 1]} != doms:
                        sup[c, 1] = -1
    else:
        raise RuntimeError('fade did not converge')
    wd = np.zeros_like(w); r = np.arange(len(w))
    for k in (0, 1):
        ok = sup[:, k] >= 0; wd[r[ok], sup[ok, k]] = np.maximum(w[r[ok], sup[ok, k]], 1e-6)
    return wd / np.maximum(wd.sum(1, keepdims=True), 1e-9), bad


P.fade = fade


def err(tiles):
    import VY_ground_edgemetric as E
    import importlib
    for name, fn in (('vy88', importlib.reload(P).fade), ('vy88-02', fade)):
        P.EPS = 0.001; big = {8: 0, 16: 0, 32: 0, 64: 0}; mx = 0; n = 0
        for t in tiles:
            for k, base, words, size, origin, si, sj, sp, cells in F.tile_iter(t):
                side = cells + 1; w = G.vertex_weights(sp, si * cells, sj * cells, cells).astype(np.float64)
                a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel(); b, c, d = a + side, a + side + 1, a + 1
                tris = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]); tris = tris[F.store_mask(base, tris, cells)]
                if not len(tris):
                    continue
                used = np.unique(tris); wd, _ = fn(w, tris)
                e = np.abs(E.colour(wd[used]) - E.colour(w[used])).max(1); n += len(used); mx = max(mx, e.max())
                for th in big:
                    big[th] += int((e > th).sum())
        print(name, 'vertices', n, 'sRGB error > 8/16/32/64:', list(big.values()), 'max', mx, flush=True)
    P.fade = fade


if __name__ == '__main__':
    if sys.argv[1] == 'err':
        err(sys.argv[2].split(','))
    else:
        sys.argv[0] = 'VY_ground_pinwheel.py'
        F.sub_mesh = P.sub_mesh
        if sys.argv[1] == 'count':
            tot = [0, 0, 0]
            for t in sys.argv[2].split(','):
                for k, base, words, size, origin, si, sj, sp, cells in F.tile_iter(t):
                    for i, v in enumerate(P.sub_mesh(words, size, origin, si, sj, sp, cells, count_only=True, base=base)[:3]):
                        tot[i] += v
            print('pinwheels %d, triangles %d -> %d' % tuple(tot))
        else:
            F.build(sys.argv[2], sys.argv[3].split(',') if len(sys.argv) > 3 else F.RING)
