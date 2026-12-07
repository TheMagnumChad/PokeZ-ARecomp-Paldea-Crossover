"""VY: ground without the hard sand/grass triangles (user, 85c2s f15700 crops: sand pyramids poking into the grass edge,
a straight-edged wedge by the white chair).
Cause (W4_ground_blend.sub_mesh, the store ground): each triangle is drawn by ONE two-layer material chosen as the two
layers with the largest weight SUMMED over its 3 vertices; each vertex's blend is then renormalised inside that pair.
A corner whose own dominant layer is not in the pair (e.g. grass 0.9 / grey sand 0.05 / tan sand 0.05 in a
grey/tan triangle) is drawn 50 % tan instead of grass, while the neighbouring triangle draws the same vertex green:
a whole triangle of the wrong colour with straight hard edges. Visible where the lost layer contrasts (grass vs sand).
Fix (same heightfield, splat weights, UVs, normals, materials, formats): a triangle's pair = its corners' dominant
layers. One distinct dominant -> (dominant, strongest other by summed weight); two -> those two; three (a 3-layer
corner) -> split at the centroid into 3 triangles (corner i, corner j, centroid) with pair (dom i, dom j), centroid =
mean of position/normal/UV/weights (no T-junctions: the new vertex is inside the triangle). Every vertex then shows its
own dominant layer in every triangle around it.
Metric (on the splat weights, no rendering): a triangle is HARD when one of its corners draws its true dominant layer
(weight >= 0.5) at less than half that weight.
Usage: VY_ground_pairfix.py count TILES | build OUT_DIR [TILES]       (TILES comma list, default the court ring)
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G

LAYERS = G.LAYERS
RING = [f'{i:02}_{j:02}' for i in (3, 4, 5) for j in (1, 2, 3)]


def pairs_old(weights, tris):
    tw = weights[tris].sum(1); top = np.argsort(-tw, axis=1)[:, :2]
    ok = tw[np.arange(len(tw)), top[:, 1]] > 1e-6
    return np.where(ok, top.min(1), top[:, 0]), np.where(ok, top.max(1), top[:, 0])


def pairs_new(weights, tris):
    """-> (tris', A, B, extra centroid rows as indices into the 3 source corners) ."""
    dom = np.argmax(weights, 1); d = dom[tris]
    tw = weights[tris].sum(1)
    n_distinct = 1 + (d[:, 0] != d[:, 1]) + ((d[:, 2] != d[:, 0]) & (d[:, 2] != d[:, 1]))
    A, B = np.empty(len(tris), np.int64), np.empty(len(tris), np.int64)
    one = n_distinct == 1
    tw1 = tw[one].copy(); tw1[np.arange(one.sum()), d[one, 0]] = -1
    other = np.argmax(tw1, 1); has = tw1[np.arange(one.sum()), other] > 1e-6
    oth = np.where(has, other, d[one, 0])
    A[one], B[one] = np.minimum(d[one, 0], oth), np.maximum(d[one, 0], oth)
    two = n_distinct == 2
    x = d[two, 0]; y = np.where(d[two, 1] != x, d[two, 1], d[two, 2])
    A[two], B[two] = np.minimum(x, y), np.maximum(x, y)
    three = n_distinct == 3
    return A, B, three, d


def hard_count(weights, tris, A, B):
    w = weights[tris]                                           # [T, 3, 60]
    dom = np.argmax(w, 2); wd = np.take_along_axis(w, dom[..., None], 2)[..., 0]
    wa = np.take_along_axis(w, np.broadcast_to(A[:, None, None], w.shape[:2] + (1,)), 2)[..., 0]
    wb = np.take_along_axis(w, np.broadcast_to(B[:, None, None], w.shape[:2] + (1,)), 2)[..., 0]
    s = np.maximum(wa + wb, 1e-6)
    drawn = np.where(dom == A[:, None], wa / s, 0) + np.where((dom == B[:, None]) & (A[:, None] != B[:, None]), wb / s, 0)
    drawn = np.where(A[:, None] == B[:, None], (dom == A[:, None]).astype(float), drawn)
    return int(((wd >= 0.5) & (drawn < 0.5 * wd)).any(1).sum())


STORE = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')


def store_mask(base, tris, cells=128):
    """Keep only the grid triangles the store ground has (it leaves holes, e.g. 66,624 triangles on 05_03)."""
    from W4_area_import import TILE_TEXELS, TILE_WORLD
    msh = STORE / str(base) / 'a_sch_studio01.trmsh'
    if not msh.exists():
        return np.zeros(len(tris), bool)
    side = cells + 1; texel = TILE_WORLD / TILE_TEXELS
    m = G.fb_read(msh.read_bytes(), 'trmsh'); bf = G.fb_read(msh.with_suffix('.trmbf').read_bytes(), 'trmbf')
    keys = []
    for me, buf in zip(m['Meshes'], bf['TRMeshBuffers']):
        v = np.frombuffer(bytes(buf['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, G.STRIDE)
        p = v[:, :12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
        g = np.round(p[:, 2] / texel).astype(np.int64) * side + np.round(p[:, 0] / texel).astype(np.int64)
        t = np.sort(g[np.frombuffer(bytes(buf['IndexBuffer'][0]['Bytes']), '<u2').astype(np.int64).reshape(-1, 3)], 1)
        keys.append((t[:, 0] << 30) | (t[:, 1] << 15) | t[:, 2])
    have = np.concatenate(keys) if keys else np.zeros(0, np.int64)
    t = np.sort(tris, 1)
    return np.isin((t[:, 0] << 30) | (t[:, 1] << 15) | t[:, 2], have)


def sub_mesh(words, size, origin, si, sj, sp, cells=128, count_only=False, base=None):
    """G.sub_mesh with the new pairing (same outputs) or, with count_only, (hard old, hard new, triangles, splits)."""
    from W4_area_import import HEIGHT_SCALE, TILE_TEXELS, TILE_WORLD
    side = cells + 1; texel = TILE_WORLD / TILE_TEXELS; c0, r0 = si * cells, sj * cells
    weights = G.vertex_weights(sp, c0, r0, cells)
    a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel()
    b, c, d = a + side, a + side + 1, a + 1
    tris = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    if base is not None:
        tris = tris[store_mask(base, tris, cells)]
    A, B, three, dom = pairs_new(weights, tris)
    if count_only:
        oa, ob = pairs_old(weights, tris)
        keep = ~three
        # split triangles: each sub-triangle's corners i, j draw their own dominants exactly by construction
        return hard_count(weights, tris, oa, ob), hard_count(weights, tris[keep], A[keep], B[keep]), len(tris), int(three.sum())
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
    # centroids for the split triangles
    st = tris[three]; nv = len(local); m = nv + np.arange(len(st))
    local = np.concatenate([local, local[st].mean(1)]); uv = np.concatenate([uv, uv[st].mean(1)])
    cn = nrm[st].mean(1); cn /= np.linalg.norm(cn, axis=1, keepdims=True); nrm = np.concatenate([nrm, cn])
    weights = np.concatenate([weights, weights[st].mean(1)])
    sd = dom[three]
    sub = np.concatenate([np.stack([st[:, 0], st[:, 1], m], 1), np.stack([st[:, 1], st[:, 2], m], 1), np.stack([st[:, 2], st[:, 0], m], 1)])
    sa = np.concatenate([sd[:, 0], sd[:, 1], sd[:, 2]]); sb = np.concatenate([sd[:, 1], sd[:, 2], sd[:, 0]])
    tris = np.concatenate([tris[~three], sub])
    A = np.concatenate([A[~three], np.minimum(sa, sb)]); B = np.concatenate([B[~three], np.maximum(sa, sb)])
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


def tile_iter(tile):
    from W4_area_import import read_tile, tile_origin
    from W4_area_visible import CELLS, SUB, folder
    info, words = read_tile(tile)
    origin = tile_origin(tile, info['row_bounds_x'], info.get('bounds_z')); sp = G.splat(tile)
    for k in range(SUB * SUB):
        yield k, folder(tile, k), words, info['width'], origin, k % SUB, k // SUB, sp, CELLS


def count(tiles):
    tot = [0, 0, 0, 0]
    for t in tiles:
        row = [0, 0, 0, 0]
        for k, _, words, size, origin, si, sj, sp, cells in tile_iter(t):
            for i, v in enumerate(sub_mesh(words, size, origin, si, sj, sp, cells, count_only=True, base=_)):
                row[i] += v
        tot = [x + y for x, y in zip(tot, row)]
        print(t, 'hard triangles W4/store %d -> fixed %d (of %d; %d 3-layer triangles split)' % tuple(row))
    print('ALL', 'hard W4/store %d -> fixed %d (of %d; %d split)' % tuple(tot))


def build(out, tiles):
    import tempfile
    import VY_material_slim2 as M
    out = Path(out); assert not out.exists(), out
    tmp = Path(tempfile.mkdtemp(dir='D:/Games/Paldea/temp/vy'))
    files, rep = {}, {}
    for t in tiles:
        used = []
        for k, base, words, size, origin, si, sj, sp, cells in tile_iter(t):
            anchor, points, parts, index, stream = sub_mesh(words, size, origin, si, sj, sp, cells, base=base)
            for name, body in G.model_files(points, parts, index, stream).items():
                p = tmp / str(base) / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(body)
            used += [(a, b) for a, b, _ in parts]
        M.VY49 = tmp
        f, r = M.tile_mesh(t); files.update(f); rep[t] = r
        from W4_area_visible import folder
        rows = list(dict.fromkeys(used))
        files[f'field_graphic/p1/{folder(t, 0).name}/a_sch_studio01.trmtr'] = G.fb_write({'Materials': [G.material_row(a, b) for a, b in rows]}, 'trmtr')
    rows = {}
    for rel, b in files.items():
        p = out / 'romfs' / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
        rows[rel] = {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}
    (out / f'{out.name}.json').write_text(json.dumps({'src': 'VY_ground_pairfix.py (dominant-layer pairing + 3-layer centroid split, vy54 merge)', 'report': rep, 'files': rows}, indent=1))
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    print({t: (r['draws_before'], r['draws_after']) for t, r in rep.items()})


if __name__ == '__main__':
    tl = sys.argv[2].split(',') if sys.argv[1] == 'count' else (sys.argv[3].split(',') if len(sys.argv) > 3 else RING)
    count(tl) if sys.argv[1] == 'count' else build(sys.argv[2], tl)
