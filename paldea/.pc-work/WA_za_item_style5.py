"""WA: SV item icon -> Z-A treatment, v5 = v4 (WA_za_item_style4, unchanged) with the line fill smoothed.
v4 gave each SV inner line pixel the colour of its single nearest paint pixel. Where a line runs between two paints
(the card's top face above, its light lip below) the nearest one alternates pixel by pixel -> a speckled row that the
neighbour-mean detector misses (the specks come in pairs). v5 inpaints line pixels by diffusion instead: start from
v4's nearest fill, then repeatedly set each line pixel to the mean of its visible 8-neighbours (paint stays fixed), so
the fill blends smoothly across the line. Then v4's settle. Measured with WA_item_measure5.py on the stock pairs.
"""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_za_item_style2 as Z2
import WA_za_item_style3 as Z3
import WA_za_item_style4 as Z4

PARAMS = dict(Z4.PARAMS, diffuse=24)


def line_mask(rgba, src):
    """The pixels v4 recolours (same rule as Z4.lines_to_paint)."""
    s = src.astype(np.float32)
    so = s[..., 3] > 24
    sdark = so & (s[..., :3].max(2) < Z2.DARK)
    thick = Z2.dilate(Z2.dilate(Z2.erode(Z2.erode(sdark, 2)), 2), 2) & sdark
    paint_src = so & ~Z2.dilate(sdark, 1)
    near_src = Z2.nearest_fill(s[..., :3], paint_src, steps=4)
    line = (sdark | (Z2.dilate(sdark, 1) & (Z2.lum(s) < Z2.lum(near_src) * 0.75))) & ~Z2.dilate(thick, 1)
    vis = rgba[..., 3] > 0
    return vis & line & Z2.dilate(vis & ~line, PARAMS['reach'])


def lines_to_paint(rgba, src):
    out = Z4.lines_to_paint(rgba, src).astype(np.float32)
    fix = line_mask(rgba, src)
    if not fix.any():
        return out.astype(np.uint8)
    vis = rgba[..., 3] > 0
    for _ in range(PARAMS['diffuse']):
        acc = np.zeros_like(out[..., :3]); cnt = np.zeros(out.shape[:2], np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    m = Z2._shift(vis, dy, dx)
                    cnt += m
                    for c in range(3):
                        acc[..., c] += np.where(m, Z2._shift(out[..., c], dy, dx), 0)
        mean = acc / np.maximum(cnt, 1)[..., None]
        out[fix, :3] = mean[fix]
    return np.clip(out, 0, 255).astype(np.uint8)


def convert(rgba, **kw):
    return Z4.settle(lines_to_paint(Z3.convert(rgba, **kw), rgba), rgba)


def _rim_median(rgba, rim_px=3.0, win=2):
    a = rgba.astype(np.float32); k = a[..., 3] > 128
    rim = (a[..., 3] > 64) & (Z3.edt(k) <= rim_px)
    L = np.where(rim, Z2.lum(a), np.nan)
    H, W = L.shape
    pad = np.pad(L, win, constant_values=np.nan)
    stack = np.stack([pad[dy:dy + H, dx:dx + W] for dy in range(2 * win + 1) for dx in range(2 * win + 1)])
    rgb = [np.pad(np.where(rim, a[..., c], np.nan), win, constant_values=np.nan) for c in range(3)]
    rgbs = [np.stack([p[dy:dy + H, dx:dx + W] for dy in range(2 * win + 1) for dx in range(2 * win + 1)]) for p in rgb]
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore', RuntimeWarning)
        med = np.nanmedian(stack, 0)
        near = np.abs(stack - med[None]) <= 15           # window pixels close to the median: the run's own colour
        col = np.stack([np.nansum(np.where(near, r, 0), 0) / np.maximum(near.sum(0), 1) for r in rgbs], -1)
    return a, rim, L, med, col


def pair_specks(rgba, jump=30.0):
    _, rim, L, med, _ = _rim_median(rgba)
    with np.errstate(invalid='ignore'):
        return rim & (np.abs(L - med) > jump)


def settle_pairs(rgba, jump=30.0, rounds=2):
    out = rgba
    for _ in range(rounds):
        a, rim, L, med, col = _rim_median(out)
        with np.errstate(invalid='ignore'):
            sp = rim & (np.abs(L - med) > jump)
        if not sp.any():
            break
        a[sp, :3] = col[sp]
        out = np.clip(a, 0, 255).astype(np.uint8)
    return out


def refeather_dark(rgba, src):
    """Feathered edge pixels (0 < alpha < 250) that were SV outline (near-black in SV) take the colour of the opaque
    paint beside them: the fade is the fill colour's, never the old outline's (a dark half-alpha strip reads as dashes)."""
    a = rgba.astype(np.float32)
    s = src.astype(np.float32)
    soft = (a[..., 3] > 0) & (a[..., 3] < 250) & (s[..., :3].max(2) < Z2.DARK)
    if soft.any():
        near = Z2.nearest_fill(a[..., :3], a[..., 3] >= 250, steps=3)
        a[soft, :3] = near[soft]
    return np.clip(a, 0, 255).astype(np.uint8)


def settle_deep(rgba, jump=30.0, rounds=2):
    """settle_pairs over the outer 6 px (the outline band v3 cut is up to 5.5 px; SV line steps sit inside it)."""
    out = rgba
    for _ in range(rounds):
        a, rim, L, med, col = _rim_median(out, rim_px=6.0)
        with np.errstate(invalid='ignore'):
            sp = rim & (np.abs(L - med) > jump)
        if not sp.any():
            break
        a[sp, :3] = col[sp]
        out = np.clip(a, 0, 255).astype(np.uint8)
    return out


def deep_specks(rgba, jump=30.0):
    _, rim, L, med, _ = _rim_median(rgba, rim_px=6.0)
    with np.errstate(invalid='ignore'):
        return rim & (np.abs(L - med) > jump)


def convert6(rgba, **kw):
    """v5 + dark-feather recolour + 5x5 median settle over the outer 6 px (2-pixel specks, staircase steps)."""
    return settle_deep(refeather_dark(convert(rgba, **kw), rgba))


def smooth_along_edge(rgba, band=6.0, reach=5, blur_edt=True, tol=1.25):
    """Outer-band pixels (depth <= band) average with their neighbours along the contour (direction perpendicular to
    the distance-field gradient, +-reach px, opaque band pixels at about the same depth only). Periodic beading from a
    staircased SV line inside the band goes; the across-edge order (rim shade, light lip, body) stays."""
    a = rgba.astype(np.float32)
    op = a[..., 3] >= 250
    d = Z3.edt(a[..., 3] > 128).astype(np.float32)
    if blur_edt:                                   # 3x3 box blur so the gradient direction is not quantised
        p = np.pad(d, 1, mode='edge'); d2 = sum(p[y:y + d.shape[0], x:x + d.shape[1]] for y in range(3) for x in range(3)) / 9
    else:
        d2 = d
    gy, gx = np.gradient(d2)
    n = np.hypot(gx, gy) + 1e-6
    tx, ty = -gy / n, gx / n
    H, W = d.shape
    yy, xx = np.mgrid[0:H, 0:W]
    target = op & (d <= band)
    acc = a[..., :3] * target[..., None]; cnt = target.astype(np.float32)
    for k in range(-reach, reach + 1):
        if not k:
            continue
        sx = np.clip(np.rint(xx + k * tx).astype(int), 0, W - 1); sy = np.clip(np.rint(yy + k * ty).astype(int), 0, H - 1)
        ok = target & op[sy, sx] & (np.abs(d[sy, sx] - d) <= tol)
        acc += np.where(ok[..., None], a[sy, sx, :3], 0); cnt += ok
    out = a.copy()
    out[target, :3] = acc[target] / cnt[target][:, None]
    return np.clip(out, 0, 255).astype(np.uint8)


def convert7(rgba, **kw):
    """convert6 + smooth_along_edge (reach 5, depth tolerance 1.25: chosen by eye on the card) + settle_deep again."""
    return settle_deep(smooth_along_edge(convert6(rgba, **kw)))
