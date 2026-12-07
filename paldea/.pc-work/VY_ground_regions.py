"""VY round 14: ground layer pairs without triangle islands (tiles 04_01, 05_01 -> vy14-ground).

Old (W4_ground_blend.sub_mesh): each vertex gets up to ~8 layer weights (mean of its 4 splat cells); each TRIANGLE
takes the two strongest layers of its summed weights, and each vertex's R = w(B)/(w(A)+w(B)) is computed against
that triangle's pair. A vertex shared by triangles with different pairs therefore renders a different mix on each
side, and where the top-2 ranking flips, whole triangles jump to another pair: the triangular islands.
SV blends per pixel from a 512x512 splat (2 layers + weights per texel). Z-A's GroundVertexBlend3MT blends 2 layers
per material (NumMaterialLayer 2 in every stock row; no 3/4-layer row exists in stock Lumiose).

New rule (whole tile at once, so sub-mesh borders agree): dom(v) = strongest layer of vertex v. A triangle's pair
is the set of its vertices' dominants (+ the strongest other layer when all three agree, so gradients survive).
A vertex whose incident triangles use more than one pair is drawn as its pure dominant in all of them (identical on
every side). Interior vertices keep their real two-layer mix. Triangles whose 3 vertices have 3 different dominants
(3-layer corners) take the two strongest; they are counted and reported (the only remaining mismatch).
Usage: VY_ground_regions.py OUT_DIR | --check
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G

TILES = {'04_01': 0x29, '05_01': 0x33}
P = 'D:/Games/Paldea/pc-agent-20261114/private/'


def tile_plan(tile):
    from W4_area_import import read_tile
    info, words = read_tile(tile)
    side = info['width']
    n = side - 1
    w = G.vertex_weights(G.splat(tile), 0, 0, n)                 # [(n+1)^2, 60]
    order = np.argsort(-w, axis=1)
    dom, second = order[:, 0], order[:, 1]
    a = (np.arange(n)[:, None] * side + np.arange(n)[None, :]).ravel()
    tris = np.concatenate([np.stack([a, a + side, a + side + 1], 1), np.stack([a, a + side + 1, a + 1], 1)])
    tw = w[tris].sum(1)
    relabelled = 0      # relabelling 3-layer corners does not converge (cycles; 5.8k vertices moved) -> not done
    d = dom[tris]
    lo, hi = d.min(1), d.max(1)
    mid = np.median(d, 1).astype(int)
    three = (lo != mid) & (mid != hi)
    # pair: dominants; if one dominant, add the triangle's strongest other layer; if three, the two strongest
    pa, pb = lo.copy(), hi.copy()
    one = lo == hi
    other = np.argsort(-np.where(np.arange(60)[None, :] == lo[:, None], -1, tw), axis=1)[:, 0]
    pa[one], pb[one] = np.minimum(lo, other)[one], np.maximum(lo, other)[one]
    if three.any():
        cand = np.stack([lo, mid, hi], 1)[three]
        s = tw[three][np.arange(len(cand))[:, None], cand]
        keep = np.sort(np.take_along_axis(cand, np.argsort(-s, 1)[:, :2], 1), 1)
        pa[three], pb[three] = keep[:, 0], keep[:, 1]
    key = pa * 60 + pb
    # boundary vertices: incident triangles with more than one pair
    kmin = np.full(side * side, 1 << 30); kmax = np.full(side * side, -1)
    for c in range(3):
        np.minimum.at(kmin, tris[:, c], key); np.maximum.at(kmax, tris[:, c], key)
    boundary = kmin != kmax
    return dict(info=info, words=words, w=w, dom=dom, tris=tris, pa=pa, pb=pb, key=key,
                boundary=boundary, three=int(three.sum()), relabelled=relabelled, n=n, side=side)


def vertex_r(plan, v, A, B):
    """R for vertex ids v drawn in pair (A, B); boundary vertices pure dominant."""
    w = plan['w']
    wa, wb = w[v, A], w[v, B]
    r = np.where(wa + wb > 1e-6, wb / np.maximum(wa + wb, 1e-6), 0.0) if A != B else np.zeros(len(v))
    pure = np.where(plan['dom'][v] == B, 1.0, 0.0) if A != B else np.zeros(len(v))
    return np.where(plan['boundary'][v], pure, r)


def check_edges(plan):
    """Every vertex must render the same (layer -> weight) on all incident triangles."""
    """Returns (mismatched vertices, of which outside 3-layer-junction triangles). The second must be 0."""
    tris, pa, pb, dom = plan['tris'], plan['pa'], plan['pb'], plan['dom']
    d = dom[tris]
    three = (d.min(1) != np.median(d, 1)) & (np.median(d, 1) != d.max(1))
    junction = set(tris[three].ravel().tolist())
    mixes = {}
    for t in np.flatnonzero(plan['boundary'][tris].any(1)):
        A, B = int(pa[t]), int(pb[t])
        r = vertex_r(plan, tris[t], A, B)
        for v, x in zip(tris[t].tolist(), r.tolist()):
            mixes.setdefault(v, set()).add((A,) if x == 0 else (B,) if x == 1 else (A, B, round(x, 4)))
    bad = [v for v, m in mixes.items() if len(m) > 1]
    return len(bad), sum(v not in junction for v in bad)


def sub_files(plan, origin, si, sj, cells=128):
    """Same geometry/stream layout as W4_ground_blend.sub_mesh, with the tile plan's pairs and R."""
    from W4_area_import import HEIGHT_SCALE, TILE_TEXELS, TILE_WORLD
    side_t, size = plan['side'], plan['info']['width']
    side = cells + 1
    texel = TILE_WORLD / TILE_TEXELS
    c0, r0 = si * cells, sj * cells
    h = np.frombuffer(plan['words'], '<u2').reshape(size, size).astype(np.float64) * float(HEIGHT_SCALE)
    x0, z0 = float(origin[0]), float(origin[1])
    cc, rr = np.meshgrid(np.arange(side), np.arange(side))
    wx, wz = x0 + (c0 + cc) * texel, z0 + (r0 + rr) * texel
    hs = h[r0:r0 + side, c0:c0 + side]
    anchor = (float(wx[0, 0]), float(hs[0, 0]), float(wz[0, 0]))
    local = np.stack([wx - anchor[0], hs - anchor[1], wz - anchor[2]], -1).reshape(-1, 3).astype(np.float32)
    rp, cp = np.arange(r0, r0 + side), np.arange(c0, c0 + side)
    dhdx = (h[rp][:, np.minimum(cp + 1, size - 1)] - h[rp][:, np.maximum(cp - 1, 0)]) / (
        (np.minimum(cp + 1, size - 1) - np.maximum(cp - 1, 0)) * texel)
    dhdz = (h[np.minimum(rp + 1, size - 1)][:, cp] - h[np.maximum(rp - 1, 0)][:, cp]) / (
        (np.minimum(rp + 1, size - 1) - np.maximum(rp - 1, 0))[:, None] * texel)
    nrm = np.stack([-dhdx, np.ones_like(dhdx), -dhdz], -1).reshape(-1, 3)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    t = np.hypot(nrm[:, 1], nrm[:, 0])
    tangent = np.stack([nrm[:, 1] / t, -nrm[:, 0] / t, np.zeros_like(t), -np.ones_like(t)], -1)
    uv = np.stack([wx - x0, wz - z0], -1).reshape(-1, 2) / G.BASE_SCALE
    gid = ((r0 + rr) * side_t + (c0 + cc)).ravel()                 # local vertex -> tile vertex id
    a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel()
    lt = np.concatenate([np.stack([a, a + side, a + side + 1], 1), np.stack([a, a + side + 1, a + 1], 1)])
    ta = ((r0 + a // side) * plan['n'] + (c0 + a % side))           # tile triangle index of the first half
    tidx = np.concatenate([ta, ta + plan['n'] * plan['n']])
    key = plan['key'][tidx]
    order = np.argsort(key, kind='stable')
    parts, idx_chunks, verts, base = [], [], [], 0
    for k in np.unique(key):
        sel = lt[order[key[order] == k]]
        A, B = divmod(int(k), 60)
        used, inverse = np.unique(sel.ravel(), return_inverse=True)
        r = vertex_r(plan, gid[used], A, B)
        col = np.stack([r, np.zeros_like(r), np.zeros_like(r), np.ones_like(r)], -1).astype(np.float32)
        verts.append((used, col)); idx_chunks.append((inverse + base).astype(np.int64))
        parts.append((A, B, sel.size)); base += len(used)
    assert base < 65536
    rec = np.zeros(base, dtype=[('p', '<f4', 3), ('n', '<f2', 4), ('t', '<f2', 4), ('uv', '<f4', 2), ('c', '<f4', 4)])
    at = 0
    for used, col in verts:
        sl = slice(at, at + len(used))
        rec['p'][sl] = local[used]; rec['n'][sl, :3] = nrm[used]; rec['t'][sl] = tangent[used]
        rec['uv'][sl] = uv[used]; rec['c'][sl] = col; at += len(used)
    index = np.concatenate(idx_chunks).astype('<u2').tobytes()
    return anchor, G.model_files(rec['p'], parts, index, rec.tobytes())


def files():
    from W4_area_import import tile_origin
    from W4_area_visible import folder
    out, report = {}, {}
    for tile in TILES:
        plan = tile_plan(tile)
        origin = tile_origin(tile, plan['info']['row_bounds_x'], plan['info'].get('bounds_z'))
        report[tile] = {'three_layer_triangles': plan['three'], 'relabelled_vertices': plan['relabelled'], 'boundary_vertices': int(plan['boundary'].sum()),
                        'edge_mismatches': check_edges(plan)}
        for k in range(16):
            si, sj = k % 4, k // 4
            _, fs = sub_files(plan, origin, si, sj)
            for name, body in fs.items():
                out[f'{folder(tile, k)}/{name}'.replace('\\', '/')] = body
    return out, report


if __name__ == '__main__':
    f, rep = files()
    print(rep)
    assert all(r['edge_mismatches'][1] == 0 for r in rep.values()), 'shared vertices mismatch outside 3-layer junctions'
    if sys.argv[1:] in ([], ['--check']):
        print('VY14 self-check passed:', len(f), 'files')
        sys.exit()
    out = Path(sys.argv[1]); rows = {}
    for rel, body in f.items():
        d = out / 'ground' / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (out / 'vy14-ground.json').write_text(json.dumps({'VH_EXTRA': [str(out / 'ground' / 'romfs')], 'report': rep,
        'note': 'stack after vy7 layers (textures); replaces m290-29f/m330-33f model files', 'files': rows}, indent=1))
    print(len(rows))
