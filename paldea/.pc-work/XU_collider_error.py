"""XU: W4 terrain collider vs visible ground, per tile (static).

Visible ground = W4_ground_blend 125-unit sub-meshes of 129x129 vertices at the heightfield texels (folder
field_graphic/p1/m{(XX*10+YY)*16+sub:03x}); so at every texel the visible ground height is the heightfield word
(checked against the mounted mesh vertices AND a VY rebuild, see verify_mesh). Collider = W4_area_import.colliders():
adaptive_chunks keeps a chunk at the coarse stride while its planar error <= threshold (default 0.5 m), 8x8 cells per
chunk, 2 tris per cell, quantised to 1/512 unit. Ray at every texel through the tile's p1_XXYY_terrain blocks.
    XU_collider_error.py tiles               -> per-tile stats (median/p5/p95/worst of collider - visible, cm)
    XU_collider_error.py map 04_01 05_01     -> D:/Games/Paldea/temp/xu/colerr-<tile>.png (top-down, +-30 cm scale)
    XU_collider_error.py mesh 05_01          -> mounted (original W4) and VY-rebuilt mesh vertices vs heightfield
    XU_collider_error.py missing             -> the 31 missing-collider rows vs SV's own model collision (W4C index)
"""
import json, struct, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XU_court_heights as H  # noqa: E402

STORE = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
TEMP = Path('D:/Games/Paldea/temp/xu')
TILES = {'04_01': 'Cabo Poco inland', '05_01': 'Cabo Poco coast/court', '04_03': 'Mesagoza edge (town)'}


def hf_grid(tile):
    import W4_area_import as W
    info, words = W._cached_tile(tile)
    n = info['width']
    g = np.frombuffer(words, '<u2', n * n).reshape(n, n).astype(np.float64) * float(W.HEIGHT_SCALE)
    x0, z0 = W.tile_origin(tile, info['row_bounds_x'], info.get('bounds_z'))
    return g, float(x0), float(z0), n


def collider_grid(tile, g, x0, z0, n):
    """Collider top at every texel (NaN where no block covers it)."""
    step = 500.0 / 512
    out = np.full((n, n), np.nan)
    for f in sorted((STORE / f'field_graphic/paldea_scene/p1_{tile.replace("_", "")}_terrain').glob('*.trcol')):
        t = H.col_tris(f)
        lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
        c0, c1 = int(np.ceil((lo[0] - x0) / step - 1e-6)), int(np.floor((hi[0] - x0) / step + 1e-6))
        r0, r1 = int(np.ceil((lo[2] - z0) / step - 1e-6)), int(np.floor((hi[2] - z0) / step + 1e-6))
        c0, r0, c1, r1 = max(c0, 0), max(r0, 0), min(c1, n - 1), min(r1, n - 1)
        if c1 < c0 or r1 < r0:
            continue
        cc, rr = np.meshgrid(np.arange(c0, c1 + 1), np.arange(r0, r1 + 1))
        px, pz = x0 + cc.ravel() * step, z0 + rr.ravel() * step
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        v0, v1 = b - a, c - a
        det = v0[:, 0] * v1[:, 2] - v0[:, 2] * v1[:, 0]
        ok = np.abs(det) > 1e-12
        a, v0, v1, det = a[ok], v0[ok], v1[ok], det[ok]
        dx, dz = px[:, None] - a[None, :, 0], pz[:, None] - a[None, :, 2]
        u = (dx * v1[None, :, 2] - dz * v1[None, :, 0]) / det
        v = (v0[None, :, 0] * dz - v0[None, :, 2] * dx) / det
        inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        y = a[None, :, 1] + u * v0[None, :, 1] + v * v1[None, :, 1]
        y = np.where(inside, y, -np.inf).max(1)
        y[~np.isfinite(y)] = np.nan
        cur = out[rr.ravel(), cc.ravel()]
        out[rr.ravel(), cc.ravel()] = np.fmax(cur, y)
    return out


def tile_stats(tile):
    g, x0, z0, n = hf_grid(tile)
    c = collider_grid(tile, g, x0, z0, n)
    d = (c - g)[np.isfinite(c) & (g > 0)] * 100
    gy, gx = np.gradient(g, 500.0 / 512)
    slope = np.hypot(gx, gy)
    m = np.isfinite(c) & (g > 0)
    steep = np.abs((c - g)[m & (slope > 0.5)]) * 100
    flat = np.abs((c - g)[m & (slope < 0.1)]) * 100
    return {'tile': tile, 'texels': int(d.size), 'median_cm': round(float(np.median(d)), 1),
            'p5_cm': round(float(np.percentile(d, 5)), 1), 'p95_cm': round(float(np.percentile(d, 95)), 1),
            'worst_cm': round(float(d[np.argmax(np.abs(d))]), 1),
            'share_over_3cm': round(float((np.abs(d) > 3).mean()), 3),
            'mean_abs_flat_cm': round(float(flat.mean()), 1) if flat.size else None,
            'mean_abs_steep_cm': round(float(steep.mean()), 1) if steep.size else None}, (g, c)


def error_map(tile):
    from PIL import Image
    _, (g, c) = tile_stats(tile)
    d = np.nan_to_num((c - g) * 100, nan=0.0)
    s = np.clip(d / 30.0, -1, 1)
    img = np.zeros(d.shape + (3,), np.uint8)
    img[..., 0] = (255 * np.clip(s, 0, 1)).astype(np.uint8)                       # red: collider above ground
    img[..., 2] = (255 * np.clip(-s, 0, 1)).astype(np.uint8)                      # blue: collider below ground
    img[..., 1] = (40 * (1 - np.abs(s))).astype(np.uint8)
    img[np.isnan(c)] = (80, 80, 80)
    out = TEMP / f'colerr-{tile}.png'
    Image.fromarray(img[::-1]).resize((1026, 1026), Image.NEAREST).save(out)       # north (+z) up
    return out


def mesh_vertices(root, folder):
    import W4_ground_blend as G
    f = root / f'field_graphic/p1/{folder}/a_sch_studio01.trmsh'
    ms = G.fb_read(f.read_bytes(), 'trmsh')
    bf = G.fb_read((f.parent / ms['bufferFilePath']).read_bytes(), 'trmbf')
    m, b = ms['Meshes'][0], bf['TRMeshBuffers'][0]
    st = m['vertexDeclaration'][0]['vertexElementSizes'][0]['elementSize']
    return np.frombuffer(bytes(b['VertexBuffer'][0]['Bytes']), np.uint8).reshape(-1, st)[:, :12].copy().view(
        '<f4').reshape(-1, 3).astype(np.float64)


def verify_mesh(tile, roots):
    """Per root: max |vertex y - heightfield| over the tile's 16 sub-meshes, trying both sub-mesh orders."""
    g, _, _, n = hf_grid(tile)
    xx, yy = (int(v) for v in tile.split('_'))
    out = {}
    for label, root in roots.items():
        worst = {'x-major': 0.0, 'z-major': 0.0}
        for k in range(16):
            folder = f'm{(xx * 10 + yy) * 16 + k:03x}'
            p = mesh_vertices(root, folder)
            ci = np.rint(p[:, 0] / (125 / 128)).astype(int); ri = np.rint(p[:, 2] / (125 / 128)).astype(int)
            for order, (sx, sz) in (('x-major', (k % 4, k // 4)), ('z-major', (k // 4, k % 4))):
                cc, rr = np.clip(ci + sx * 128, 0, n - 1), np.clip(ri + sz * 128, 0, n - 1)
                worst[order] = max(worst[order], float(np.abs(p[:, 1] - g[rr, cc]).max()))
        out[label] = {k: round(v * 100, 2) for k, v in worst.items()}
    return out


def missing():
    from W4C_ground_models import surfaces
    res = json.loads((TEMP / 'npc-heights2.json').read_text())
    seen, rows = set(), []
    for r in res:
        if r['kind'] != 'row' or r['class'] != 'missing collider' or r['name'] in seen:
            continue
        seen.add(r['name'])
        x, y, z = r['xyz']
        sv = surfaces(x, z)
        near = [s for s, _ in sv if abs(s - y) <= 0.15]
        rows.append({'name': r['name'], 'xyz': [round(v, 2) for v in r['xyz']], 'dy_cm': r['dy_cm'],
                     'sv_model_surface_at_row': near[0] if near else None,
                     'sv_surfaces': [s for s, _ in sv][:4]})
    return rows


if __name__ == '__main__':
    mode, *args = sys.argv[1:] or ['']
    if mode == 'tiles':
        for t in args or list(TILES):
            print(json.dumps(tile_stats(t)[0]))
    elif mode == 'map':
        for t in args:
            print(error_map(t))
    elif mode == 'mesh':
        roots = {'mounted (W4 original, store)': STORE,
                 'vy32-terrain-all (VY rebuild)': Path('D:/Games/Paldea/pc-agent-20261114/private/vy32-terrain-all/romfs')}
        print(json.dumps(verify_mesh(args[0] if args else '05_01', roots)))
    elif mode == 'missing':
        rows = missing()
        (TEMP / 'missing-colliders.json').write_text(json.dumps(rows, indent=1))
        print(len(rows), sum(1 for r in rows if r['sv_model_surface_at_row'] is not None), 'have an SV model surface at the row')
    else:
        raise SystemExit(__doc__)
