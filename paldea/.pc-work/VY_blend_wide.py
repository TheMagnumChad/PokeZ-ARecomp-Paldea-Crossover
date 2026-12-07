"""VY: soft ground blend (vy27-blend). Fix for the hard sawtooth grass/sand edges of vhn-82t (vy23-boxuv / vy14 rule).

Why the edges are hard (static analysis; shader behaviour = inference): SV's splat is near-binary (per vertex the
strongest layer averages 0.93-0.95 of the weight; 512 texels per 500 m tile = one texel per ground vertex). The vy14 island
fix draws every vertex where two layer PAIRS meet as its pure dominant layer (R exactly 0 or 1), so the whole
grass/sand change happens inside one ~1 m triangle and its 50 % line runs along the triangle diagonals: a regular
zigzag. Z-A's GroundVertexBlend3MT then sharpens R per pixel with the layers' height maps (Influence1 / Contrast1), so that
zigzag renders as hard teeth. The original W4 rule (82f) kept fractional R there (softer) but drew different mixes on
each side of a vertex (triangle islands). The worst offender is the sand twin 31/59 (sRGB 177,140,103 vs 169,144,109):
grass meets both, so the edge alternates pairs (0,31)/(0,59)/(31,59) and nearly every edge vertex becomes "pure".
Fix (mesh only; material, textures, names unchanged):
  1. merge layer 31 into 59 (the same-looking sand) before pairing, so grass/sand is ONE pair along the beach;
  2. blur the per-vertex weights with a Gaussian (SIGMA vertices ~ metres) so R ramps over ~4 m along a smooth curve
     instead of one triangle along a staircase;
  then the vy14 pairing/boundary rule and the vy23 box-UV geometry, unchanged (VY_ground_boxuv.sub_files).
Usage: VY_blend_wide.py OUT_DIR | --check | --preview OUT_PREFIX
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

import W4_ground_blend as G
import VY_ground_regions as R
import VY_ground_boxuv as B

SIGMA = 1.5
MERGE = {31: 59}
TILES = B.TILES


def _blur(img, sigma):
    r = int(3 * sigma + 0.5)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    out = img
    for ax in (0, 1):
        pad = [(0, 0)] * img.ndim; pad[ax] = (r, r)
        p = np.pad(out, pad, mode='edge')
        out = sum(k[i] * np.take(p, np.arange(i, i + img.shape[ax]), axis=ax) for i in range(2 * r + 1))
    return out


def weights(tile, sigma=SIGMA, merge=MERGE):
    info, _ = __import__('W4_area_import').read_tile(tile)
    n = info['width'] - 1
    w = np.array(G.vertex_weights(G.splat(tile), 0, 0, n), np.float32)
    for a, b in merge.items():
        w[:, b] += w[:, a]; w[:, a] = 0
    if sigma:
        side = n + 1
        w = _blur(w.reshape(side, side, -1), sigma).reshape(side * side, -1).astype(np.float32)
        w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
    return w


def tile_plan(tile, sigma=SIGMA, merge=MERGE):
    w = weights(tile, sigma, merge)
    orig = G.vertex_weights
    G.vertex_weights = lambda *a: w                       # R.tile_plan reads the weights through this name
    try:
        return R.tile_plan(tile)
    finally:
        G.vertex_weights = orig


def files():
    from W4_area_import import tile_origin
    from W4_area_visible import folder
    out, report = {}, {}
    for tile in TILES:
        plan = tile_plan(tile)
        origin = tile_origin(tile, plan['info']['row_bounds_x'], plan['info'].get('bounds_z'))
        for k in range(16):
            _, fs = B.sub_files(plan, origin, k % 4, k // 4)
            for name, body in fs.items():
                out[f'{folder(tile, k)}/{name}'.replace(chr(92), '/')] = body
        report[tile] = {'boundary_share': round(float(plan['boundary'].mean()), 4), 'pairs': int(len(np.unique(plan['key']))),
                        'edge_mismatches': R.check_edges(plan)}
    return out, report


if __name__ == '__main__':
    if sys.argv[1:2] == ['--preview']:
        import VY_blend_preview as P
        pre = sys.argv[2]
        for tile, (c0, r0, size) in {'04_01': (0, 140, 120), '05_01': (0, 140, 120)}.items():
            base = R.tile_plan(tile)
            for name, p in (('w4', P.w4_plan(base)), ('vy14', base), ('vy27', tile_plan(tile))):
                P.render(p, c0, r0, size, 6, edge=True).save(f'{pre}-{tile}-{name}.png')
        print('ok'); sys.exit()
    f, rep = files()
    print(rep)
    assert all(r['edge_mismatches'][1] == 0 for r in rep.values())
    if sys.argv[1:] in ([], ['--check']):
        print('VY27 self-check passed:', len(f), 'files'); sys.exit()
    out = Path(sys.argv[1]); assert not out.exists(); rows = {}
    for rel, body in f.items():
        d = out / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (out / 'vy27-blend.json').write_text(json.dumps({'src': 'VY_blend_wide.py', 'sigma': SIGMA, 'merge': MERGE,
                                                    'report': rep, 'files': rows}, indent=1)); print(len(rows))
