"""VY: independent hard-edge count for VY_ground_pairfix: at each vertex, the weight its OWN dominant layer is drawn
with in each triangle around it; a vertex is a HARD SEAM when that drawn weight differs by > 0.5 between two of its
triangles (one side shows the layer, the other does not: a straight hard edge). Old = W4/store pairing, new = pairfix
(split triangles included, centroid corners excluded). Usage: VY_ground_seamcount.py TILES"""
import sys
import numpy as np
import W4_ground_blend as G
import VY_ground_pairfix as F


def drawn(w, tris, A, B):
    dom = np.argmax(w, 1)
    out = []
    for i in range(3):
        v = tris[:, i]; d = dom[v]; wa, wb = w[v, A], w[v, B]; s = np.maximum(wa + wb, 1e-6)
        x = np.where(A == B, (d == A).astype(float), np.where(d == A, wa / s, 0) + np.where(d == B, wb / s, 0))
        out.append((v, x))
    v = np.concatenate([o[0] for o in out]); x = np.concatenate([o[1] for o in out])
    hi = np.full(len(w), -1.0); lo = np.full(len(w), 2.0)
    np.maximum.at(hi, v, x); np.minimum.at(lo, v, x)
    return int(((hi - lo) > 0.5).sum())


tot = [0, 0]
for t in sys.argv[1].split(','):
    row = [0, 0]
    for k, base, words, size, origin, si, sj, sp, cells in F.tile_iter(t):
        side = cells + 1; w = G.vertex_weights(sp, si * cells, sj * cells, cells)
        a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel(); b, c, d = a + side, a + side + 1, a + 1
        tris = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        tris = tris[F.store_mask(base, tris, cells)]
        oa, ob = F.pairs_old(w, tris); row[0] += drawn(w, tris, oa, ob)
        A, B, three, dom = F.pairs_new(w, tris)
        st = tris[three]; sd = dom[three]
        T2 = np.concatenate([tris[~three], np.stack([st[:, 0], st[:, 1], st[:, 1]], 1), np.stack([st[:, 1], st[:, 2], st[:, 2]], 1), np.stack([st[:, 2], st[:, 0], st[:, 0]], 1)])
        sa = np.concatenate([sd[:, 0], sd[:, 1], sd[:, 2]]); sb = np.concatenate([sd[:, 1], sd[:, 2], sd[:, 0]])
        A2 = np.concatenate([A[~three], np.minimum(sa, sb)]); B2 = np.concatenate([B[~three], np.maximum(sa, sb)])
        row[1] += drawn(w, T2, A2, B2)
    tot = [x + y for x, y in zip(tot, row)]
    print(t, 'hard seam vertices W4/store %d -> pairfix %d' % tuple(row))
print('ALL hard seam vertices W4/store %d -> pairfix %d' % tuple(tot))
