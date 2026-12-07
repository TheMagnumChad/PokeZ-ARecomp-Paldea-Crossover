"""VY: steep-face UVs for the Paldea ground (stretched-cliff fix, vy23-boxuv).

Cause: the converted ground (GroundVertexBlend3MT, 2-layer vertex blend, the only terrain material stock Z-A has) gets
UV = world (x, z) / 5 on every vertex, a straight-down projection. SV draws the same faces under separate cliff meshes;
where those don't load (most of them, from the court) the heightfield's near-vertical faces show one texel row smeared
into long vertical streaks. Z-A's material has no triplanar/side projection option (shader flags: EnableWorldXzUv only),
so the fix is in the mesh, the way Z-A's own authored rock is UV'd: box mapping. Triangles steeper than STEEP get a side
projection (u along the face's dominant horizontal axis, v = height), flatter ones keep the top projection. Same pair /
blend rules as VY_ground_regions (island fix); parts are split by (layer pair, projection), so vertices are duplicated
only where the projection changes (a texture seam there, as on box-mapped rock). Tangents follow the new U direction.
Usage: VY_ground_boxuv.py OUT_DIR | --check
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G
import VY_ground_regions as R

STEEP = 0.6          # |normal.y| below this (slope > ~53 deg) -> side projection
TILES = ('04_01', '05_01', '04_02', '05_02')


def sub_files(plan, origin, si, sj, cells=128):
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
    U = {0: np.stack([wx - x0, wz - z0], -1).reshape(-1, 2),          # top
         1: np.stack([wz - z0, -hs], -1).reshape(-1, 2),               # face mostly along x normal: u = z, v = -height
         2: np.stack([wx - x0, -hs], -1).reshape(-1, 2)}               # face mostly along z normal: u = x
    TU = {0: (1.0, 0.0, 0.0), 1: (0.0, 0.0, 1.0), 2: (1.0, 0.0, 0.0)}    # world direction of +u per projection
    gid = ((r0 + rr) * side_t + (c0 + cc)).ravel()
    a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel()
    lt = np.concatenate([np.stack([a, a + side, a + side + 1], 1), np.stack([a, a + side + 1, a + 1], 1)])
    ta = ((r0 + a // side) * plan['n'] + (c0 + a % side))
    tidx = np.concatenate([ta, ta + plan['n'] * plan['n']])
    p = local.astype(np.float64)
    fn = np.cross(p[lt[:, 1]] - p[lt[:, 0]], p[lt[:, 2]] - p[lt[:, 0]])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    cls = np.where(np.abs(fn[:, 1]) >= STEEP, 0, np.where(np.abs(fn[:, 0]) >= np.abs(fn[:, 2]), 1, 2))
    key = plan['key'][tidx] * 3 + cls
    order = np.argsort(key, kind='stable')
    parts, idx_chunks, verts, base = [], [], [], 0
    for k in np.unique(key):
        sel = lt[order[key[order] == k]]
        pk, c = divmod(int(k), 3)
        A, B = divmod(pk, 60)
        used, inverse = np.unique(sel.ravel(), return_inverse=True)
        r = R.vertex_r(plan, gid[used], A, B)
        col = np.stack([r, np.zeros_like(r), np.zeros_like(r), np.ones_like(r)], -1).astype(np.float32)
        nu = nrm[used]
        tu = np.array(TU[c])[None, :] - nu * (nu @ np.array(TU[c]))[:, None]     # +u projected onto the surface
        tu /= np.maximum(np.linalg.norm(tu, axis=1, keepdims=True), 1e-9)
        tan = np.concatenate([tu, -np.ones((len(used), 1))], 1)
        verts.append((used, col, U[c][used] / G.BASE_SCALE, tan)); idx_chunks.append((inverse + base).astype(np.int64))
        parts.append((A, B, sel.size)); base += len(used)
    assert base < 65536, base
    rec = np.zeros(base, dtype=[('p', '<f4', 3), ('n', '<f2', 4), ('t', '<f2', 4), ('uv', '<f4', 2), ('c', '<f4', 4)])
    at = 0
    for used, col, uv, tan in verts:
        sl = slice(at, at + len(used))
        rec['p'][sl] = local[used]; rec['n'][sl, :3] = nrm[used]; rec['t'][sl] = tan
        rec['uv'][sl] = uv; rec['c'][sl] = col; at += len(used)
    index = np.concatenate(idx_chunks).astype('<u2').tobytes()
    return float((cls > 0).mean()), G.model_files(rec['p'], parts, index, rec.tobytes())


def files():
    from W4_area_import import tile_origin
    from W4_area_visible import folder
    out, report = {}, {}
    for tile in TILES:
        plan = R.tile_plan(tile)
        origin = tile_origin(tile, plan['info']['row_bounds_x'], plan['info'].get('bounds_z'))
        steep = []
        for k in range(16):
            s, fs = sub_files(plan, origin, k % 4, k // 4)
            steep.append(s)
            for name, body in fs.items():
                out[f'{folder(tile, k)}/{name}'.replace('\\', '/')] = body
        report[tile] = {'steep_share': round(float(np.mean(steep)), 4), 'edge_mismatches': R.check_edges(plan)}
    return out, report


if __name__ == '__main__':
    f, rep = files()
    print(rep)
    assert all(r['edge_mismatches'][1] == 0 for r in rep.values())
    if sys.argv[1:] in ([], ['--check']):
        print('VY23 self-check passed:', len(f), 'files'); sys.exit()
    out = Path(sys.argv[1]); assert not out.exists(); rows = {}
    for rel, body in f.items():
        d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (out / 'vy23-boxuv.json').write_text(json.dumps({'report': rep, 'files': rows}, indent=1)); print(len(rows))
