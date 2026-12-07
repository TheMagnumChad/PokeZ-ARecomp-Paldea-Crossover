"""VY: offline top-down preview of what the ground mesh blend shows (per-triangle pair + per-vertex R, interpolated
exactly as the GPU does over the 2 triangles of each heightfield cell). Colour = layer mean albedo (no height-blend
contrast, no lighting): shows WHERE the transitions are and how wide, not the final look.
Rules: w4 = W4_ground_blend original (vhn-82f), vy14 = VY_ground_regions / vy23-boxuv (vhn-34d / 82t), plus any
plan dict with the same keys (pa, pb, w, dom, boundary) passed in by VY_blend_wide.
Usage: VY_blend_preview.py TILE OUT.png [c0 r0 size px_per_vertex]
"""
import sys
import numpy as np
from PIL import Image

import W4_ground_blend as G
import VY_ground_regions as R


def w4_plan(plan):
    """Original rule: triangle pair = two strongest of the summed weights; R per vertex against that pair."""
    tw = plan['w'][plan['tris']].sum(1)
    o = np.argsort(-tw, 1)
    pa, pb = np.minimum(o[:, 0], o[:, 1]), np.maximum(o[:, 0], o[:, 1])
    return dict(plan, pa=pa, pb=pb, boundary=np.zeros_like(plan['boundary']))


def tri_r(plan):
    """[T, 3] R each triangle draws at its corners (as the mesh generators write it)."""
    tris, pa, pb, w = plan['tris'], plan['pa'], plan['pb'], plan['w']
    out = np.zeros(tris.shape)
    for c in range(3):
        v = tris[:, c]
        wa, wb = w[v, pa], w[v, pb]
        r = np.where(wa + wb > 1e-6, wb / np.maximum(wa + wb, 1e-6), 0.0)
        r = np.where(pa == pb, 0.0, r)
        pure = (plan['dom'][v] == pb).astype(float)
        out[:, c] = np.where(plan['boundary'][v], pure, r)
    return out


def tri_rgb(plan, cols):
    r = tri_r(plan)
    return cols[plan['pa']][:, None] * (1 - r)[..., None] + cols[plan['pb']][:, None] * r[..., None]


def render(plan, c0=0, r0=0, size=None, k=4, edge=False):
    """edge=True: R sharpened per pixel (smoothstep 0.4-0.6), a stand-in for the material's height-blend contrast
    (inference: the real shader thresholds R against the layers' height maps)."""
    n = plan['n']; size = size or n
    cols = G.layer_means()
    tr = tri_r(plan)
    ys, xs = np.mgrid[0:size * k, 0:size * k] / k
    r, c = r0 + ys.astype(int), c0 + xs.astype(int)
    fr, fc = ys % 1, xs % 1
    cell = r * n + c
    up = fr >= fc                                   # first half [a, a+side, a+side+1]
    t = np.where(up, cell, cell + n * n)
    b = np.where(up[..., None], np.stack([1 - fr, fr - fc, fc], -1), np.stack([1 - fc, fr, fc - fr], -1))
    R_ = (tr[t] * b).sum(-1)
    if edge:
        x = np.clip((R_ - 0.4) / 0.2, 0, 1); R_ = x * x * (3 - 2 * x)
    img = cols[plan['pa'][t]] * (1 - R_)[..., None] + cols[plan['pb'][t]] * R_[..., None]
    return Image.fromarray(G.to_srgb8(img))


if __name__ == '__main__':
    tile, out = sys.argv[1:3]
    args = [int(x) for x in sys.argv[3:]]
    plan = R.tile_plan(tile)
    which = {'w4': w4_plan(plan), 'vy14': plan}
    for name, p in which.items():
        render(p, *args).save(out.replace('.png', f'-{name}.png'))
    print('ok')
