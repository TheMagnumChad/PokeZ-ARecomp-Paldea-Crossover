"""VY: vy88 ground = store ground triangles (F.store_mask, no hole fill) with a blend that is continuous across every
edge, using only the stock two-layer GroundVertexBlend3MT (0 of Z-A's 3,367 stock materials use a 3+ layer ground or
BGLayer; the shader declares NumMaterialLayer 0-4 but only 256 of its 20,480 option combinations are precompiled, so a
3-layer row would be an untested variant with guessed parameter names).
Rule: an edge is continuous iff each of its end vertices draws the SAME weights in both triangles. So every vertex gets
one drawn weight vector of <= 2 layers (its "support"), and every triangle's material pair must contain all its
corners' supports. Supports start as each vertex's top 2 (second dropped below 2 %); a triangle needing 3+ layers drops
its weakest minor layer (a layer that is no corner's dominant) from the corners holding it as a minor: the minor fades
to 0 over that ring of vertices (weights change, topology does not). Triangles whose three corners have three
different dominants cannot be drawn continuously by two-layer materials (Sperner's lemma): their corners are made pure
and the triangle becomes a pinwheel: inner points p_a, p_b, p_c 1 cm from the centroid carry their corner's pure
weights; six annulus triangles (a, b, p_b) (a, p_b, p_a) ... each have 2 layers and match their neighbours exactly;
the 1 cm inner triangle (p_a, p_b, p_c) is the only place that draws a 3-layer mix wrong (sub-pixel at any view).
Usage: VY_ground_pinwheel.py count TILES | build OUT_DIR [TILES]
"""
import sys

import numpy as np

import W4_ground_blend as G
import VY_ground_pairfix as F

LAYERS = G.LAYERS
EPS = 0.01                                                          # inner pinwheel radius (m)


def fade(w, tris, minor=0.02):
    """-> (drawn [V, 60] weights, each <= 2 layers, renormalised; bad [T] Sperner triangles, corners pure)."""
    o = np.argsort(-w, 1)[:, :2]; sup = o.copy()
    sup[np.take_along_axis(w, o[:, 1:], 1)[:, 0] < minor, 1] = -1
    bad = np.zeros(len(tris), bool)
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
                l = min(minors, key=lambda q: w[cs, q].sum())
                sup[cs[sup[cs, 1] == l], 1] = -1
            elif len(doms) == 3:
                bad[t] = True; sup[cs, 1] = -1
            else:                                                   # 2 dominants + a corner's minor that is a dominant
                sup[cs, 1] = np.where(np.isin(sup[cs, 1], list(doms)), sup[cs, 1], -1)
                for c in cs:                                        # keep a pair only if it is the two dominants
                    if sup[c, 1] >= 0 and {sup[c, 0], sup[c, 1]} != doms:
                        sup[c, 1] = -1
    else:
        raise RuntimeError('fade did not converge')
    wd = np.zeros_like(w); r = np.arange(len(w))
    for k in (0, 1):
        ok = sup[:, k] >= 0; wd[r[ok], sup[ok, k]] = w[r[ok], sup[ok, k]]
    return wd / np.maximum(wd.sum(1, keepdims=True), 1e-9), bad


def pin_mesh(w, tris):
    """-> (drawn weights incl. new vertices, T, A, B, inner mask, (src triangle, corner) per new vertex)."""
    wd, bad = fade(w, tris)
    tot = wd[tris].sum(1); top = np.argsort(-tot, 1)[:, :2]       # = union of corner supports (<= 2) for good triangles
    two = np.take_along_axis(tot, top[:, 1:], 1)[:, 0] > 1e-9
    A = np.where(two, top.min(1), top[:, 0]); B = np.where(two, top.max(1), top[:, 0])
    bt = np.where(bad)[0]; nv = len(w); n = len(bt)
    pa, pb, pc = nv + np.arange(n), nv + n + np.arange(n), nv + 2 * n + np.arange(n)
    a, b, c = tris[bt, 0], tris[bt, 1], tris[bt, 2]
    da, db, dc = wd[a].argmax(1), wd[b].argmax(1), wd[c].argmax(1)
    new_w = np.concatenate([wd[a], wd[b], wd[c]])
    src = (np.concatenate([bt, bt, bt]), np.repeat([0, 1, 2], n))
    ring = [(a, b, pb, da, db), (a, pb, pa, da, db), (b, c, pc, db, dc), (b, pc, pb, db, dc), (c, a, pa, dc, da), (c, pa, pc, dc, da)]
    T = np.concatenate([tris[~bad]] + [np.stack(r[:3], 1) for r in ring] + [np.stack([pa, pb, pc], 1)])
    A2 = np.concatenate([A[~bad]] + [np.minimum(r[3], r[4]) for r in ring] + [np.minimum(da, db)])
    B2 = np.concatenate([B[~bad]] + [np.maximum(r[3], r[4]) for r in ring] + [np.maximum(da, db)])
    inner = np.zeros(len(T), bool); inner[len(T) - n:] = True
    return np.concatenate([wd, new_w]), T, A2, B2, inner, src


def sub_mesh(words, size, origin, si, sj, sp, cells=128, count_only=False, base=None):
    """Same outputs as G.sub_mesh / F.sub_mesh (anchor, positions, parts, index bytes, vertex bytes)."""
    from W4_area_import import HEIGHT_SCALE, TILE_TEXELS, TILE_WORLD
    side = cells + 1; texel = TILE_WORLD / TILE_TEXELS; c0, r0 = si * cells, sj * cells
    w0 = G.vertex_weights(sp, c0, r0, cells).astype(np.float64)
    a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel(); b, c, d = a + side, a + side + 1, a + 1
    tris = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    if base is not None:
        tris = tris[F.store_mask(base, tris, cells)]
    weights, tris2, A, B, inner, (st, corner) = pin_mesh(w0, tris)
    if count_only:
        return int(inner.sum()), len(tris), len(tris2), 0
    h = np.frombuffer(words, '<u2').reshape(size, size).astype(np.float64) * float(HEIGHT_SCALE)
    hs = h[r0:r0 + side, c0:c0 + side]; x0, z0 = float(origin[0]), float(origin[1])
    cc, rr = np.meshgrid(np.arange(side), np.arange(side))
    wx, wz = x0 + (c0 + cc) * texel, z0 + (r0 + rr) * texel
    anchor = (float(wx[0, 0]), float(hs[0, 0]), float(wz[0, 0]))
    local = np.stack([wx - anchor[0], hs - anchor[1], wz - anchor[2]], -1).reshape(-1, 3)
    rp, cp = np.arange(r0, r0 + side), np.arange(c0, c0 + side)
    dhdx = (h[rp][:, np.minimum(cp + 1, size - 1)] - h[rp][:, np.maximum(cp - 1, 0)]) / ((np.minimum(cp + 1, size - 1) - np.maximum(cp - 1, 0)) * texel)
    dhdz = (h[np.minimum(rp + 1, size - 1)][:, cp] - h[np.maximum(rp - 1, 0)][:, cp]) / ((np.minimum(rp + 1, size - 1) - np.maximum(rp - 1, 0))[:, None] * texel)
    nrm = np.stack([-dhdx, np.ones_like(dhdx), -dhdz], -1).reshape(-1, 3); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    uv = np.stack([wx - x0, wz - z0], -1).reshape(-1, 2) / G.BASE_SCALE
    # pinwheel points: centroid + EPS towards their corner (same plane, linear normal/UV)
    cv = tris[st, corner]; g = local[tris[st]].mean(1); s = (EPS / np.maximum(np.linalg.norm(local[cv] - g, axis=1), 1e-6))[:, None]
    local = np.concatenate([local, g + s * (local[cv] - g)])
    uv = np.concatenate([uv, uv[tris[st]].mean(1) + s * (uv[cv] - uv[tris[st]].mean(1))])
    cn = nrm[tris[st]].mean(1); cn /= np.linalg.norm(cn, axis=1, keepdims=True); nrm = np.concatenate([nrm, cn])
    tris = tris2
    t = np.hypot(nrm[:, 1], nrm[:, 0])
    tangent = np.stack([nrm[:, 1] / t, -nrm[:, 0] / t, np.zeros_like(t), -np.ones_like(t)], -1)
    key = A * LAYERS + B; order = np.argsort(key, kind='stable')
    parts, idx_chunks, verts, base = [], [], [], 0
    for k in np.unique(key):
        sel = tris[order[key[order] == k]]; pa, pb = divmod(int(k), LAYERS)
        used, inverse = np.unique(sel.ravel(), return_inverse=True)
        wa, wb = weights[used, pa], weights[used, pb]
        r = np.where(wa + wb > 1e-6, wb / np.maximum(wa + wb, 1e-6), 0.5) if pa != pb else np.zeros(len(used))
        verts.append((used, np.stack([r, np.zeros_like(r), np.zeros_like(r), np.ones_like(r)], -1)))
        idx_chunks.append(inverse + base); parts.append((pa, pb, sel.size)); base += len(used)
    if base >= 65536:
        raise ValueError(f'sub-mesh {si},{sj}: {base} vertices')
    rec = np.zeros(base, dtype=[('p', '<f4', 3), ('n', '<f2', 4), ('t', '<f2', 4), ('uv', '<f4', 2), ('c', '<f4', 4)])
    at = 0
    for used, col in verts:
        sl = slice(at, at + len(used))
        rec['p'][sl] = local[used]; rec['n'][sl, :3] = nrm[used]; rec['t'][sl] = tangent[used]; rec['uv'][sl] = uv[used]; rec['c'][sl] = col
        at += len(used)
    return anchor, rec['p'], parts, np.concatenate(idx_chunks).astype('<u2').tobytes(), rec.tobytes()


if __name__ == '__main__':
    F.sub_mesh = sub_mesh                                           # F.build / F.count look the name up at call time
    if sys.argv[1] == 'count':
        tot = [0, 0, 0]
        for t in sys.argv[2].split(','):
            row = [0, 0, 0]
            for k, base, words, size, origin, si, sj, sp, cells in F.tile_iter(t):
                for i, v in enumerate(sub_mesh(words, size, origin, si, sj, sp, cells, count_only=True, base=base)[:3]):
                    row[i] += v
            tot = [x + y for x, y in zip(tot, row)]
            print(t, 'pinwheels %d, triangles %d -> %d' % tuple(row), flush=True)
        print('ALL pinwheels %d, triangles %d -> %d' % tuple(tot))
    else:
        F.build(sys.argv[2], sys.argv[3].split(',') if len(sys.argv) > 3 else F.RING)
