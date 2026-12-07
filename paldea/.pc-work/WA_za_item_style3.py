"""WA: SV item icon -> Z-A treatment, v3 = v2 (WA_za_item_style2, unchanged) + edge re-feather.
v2 put its anti-alias feather OUTSIDE the kept shape (blurred mask, alpha 27..56) coloured from the nearest fill, which on
SV icons is often a light inner highlight -> a dashed light fringe on any background. v3: the shape is v2's solid part
(alpha >= 140); everything outside it is fully transparent; the feather sits on the shape's own outer pixel ring, whose
colour comes from the paint 2 px further in (no light rim, no outline crumbs). numpy + Pillow only.
  python -B WA_za_item_style3.py convert IN OUT
  fringe(rgba) -> light-fringe score used by the check (mean lift of semi-transparent edge pixels over the interior paint)
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_za_item_style2 as Z2

PARAMS = dict(Z2.PARAMS, solid=140, feather=0.6, extra=0.5, wmax=5.0, keep_area=0.93)


def refeather(rgba):
    """Feather pixels (0 < alpha < solid) take the colour of the opaque pixels right next to them (v2 coloured them from
    the fill further in, often a light highlight -> light fringe); the feather alpha is smoothed so it is not dashed."""
    a = rgba.astype(np.float32)
    k = a[..., 3] >= PARAMS['solid']
    if not k.any():
        return rgba
    near = Z2.nearest_fill(a[..., :3], k, steps=3)
    out = a.copy()
    f = ~k
    out[f, :3] = near[f]
    # rim colour: the opaque edge pixel itself is not changed; a feather lighter than its rim is clamped to the rim
    m = np.asarray(Image.fromarray((k * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(PARAMS['feather'])), np.float32)
    out[f, 3] = np.minimum(a[f, 3], m[f] * 0.9)
    return np.clip(out, 0, 255).astype(np.uint8)


def strip_lips(v2, src):
    """SV paints a thin light lip just inside its black outline (box bases, crystal rims). v2 cuts the outline and the
    dark antialias between lip and body, so the lip survives as a broken light line. Drop keep pixels that (a) lay in
    the original outline band, (b) are at most 2 px wide (removed by a radius-1 opening) and (c) are lighter than the
    body paint next to them; thin parts that are the object itself (stalks, fuses) are wider or not lighter."""
    a = v2.astype(np.float32)
    k = a[..., 3] >= PARAMS['solid']
    so = src[..., 3] > 24
    band = so & (Z2.depth(so, PARAMS['band'] + 3) <= PARAMS['band'] + 1)
    body = Z2.dilate(Z2.erode(k, 1), 1)
    thin = k & ~body & band
    if not thin.any() or not body.any():
        return v2, 0
    near = Z2.nearest_fill(a[..., :3], body & k, steps=4)
    lip = thin & (Z2.lum(a) > Z2.lum(near) + 25)
    lip &= ~Z2.dilate(Z2.erode(k, 2), 3)            # never next to a solid 5px-thick part's interior (keeps stalk tips)
    if not lip.any():
        return v2, 0
    out = a.copy()
    out[lip, 3] = 0
    out[lip, :3] = near[lip]
    return np.clip(out, 0, 255).astype(np.uint8), int(lip.sum())


def edt(inside):
    """Euclidean distance (px) from each pixel centre to the nearest outside pixel centre (numpy brute force on the
    outside pixels that touch the shape; 160x160 icons)."""
    out = ~inside
    edge = out & Z2.dilate(inside, 1)
    ys, xs = np.nonzero(edge)
    d = np.zeros(inside.shape, np.float32)
    iy, ix = np.nonzero(inside)
    if not len(ys):
        d[inside] = 99
        return d
    best = np.full(len(iy), 1e9, np.float32)
    for k in range(0, len(ys), 512):
        dy = iy[:, None] - ys[None, k:k + 512]; dx = ix[:, None] - xs[None, k:k + 512]
        best = np.minimum(best, np.sqrt((dy * dy + dx * dx).min(1)))
    d[iy, ix] = best
    return d


def outline_width(src):
    """Width (px) of SV's outer black outline: 90th percentile depth of near-black pixels in the outer 9 px."""
    so = src[..., 3] > 127
    d = edt(so)
    dark = so & (src[..., :3].max(2) < Z2.DARK) & (d <= 9)
    return float(np.percentile(d[dark], 90)) if dark.sum() > 20 else 0.0


def geo_cut(v2, src, extra=None):
    """Silhouette = SV's shape cut smoothly at (outline width + extra) px, antialiased on the true distance. Inside it:
    pixels v2 removed (the dark line between a light lip and the body -> v2 left gaps = dashed lip) and small dark
    crumbs in the edge band take the adjacent paint; large dark painted areas keep v2's pixels; thin parts with nothing
    of the cut shape within reach (fuses, cords) keep SV's own pixels."""
    extra = PARAMS['extra'] if extra is None else extra
    w = min(outline_width(src), PARAMS['wmax'])     # wider estimates are dark paint reaching the edge, not outline
    if w <= 0:
        return v2
    so = src[..., 3] > 24
    d = edt(so)
    geo = np.clip(d - (w + extra) + 0.5, 0, 1)
    body = geo > 0.5
    out = v2.astype(np.float32).copy()
    va = out[..., 3]
    dark = (va > 0) & (out[..., :3].max(2) < Z2.DARK)
    # painted dark areas exactly as v2 decides them (opened dark set, 150+ px, reaching deeper than the band)
    sdark = so & (src[..., :3].max(2) < Z2.DARK)
    thick = Z2.dilate(Z2.dilate(Z2.erode(Z2.erode(sdark, 2)), 2), 2) & sdark
    paint_dark = np.zeros_like(dark)
    for ys, xs in Z2.components(thick):
        if len(ys) >= 150 and (d[ys, xs] > PARAMS['band'] + 2).any():
            paint_dark[ys, xs] = True
    band = so & (d <= w + 3)
    crumb = dark & ~paint_dark & band
    good = (va >= PARAMS['solid']) & ~crumb
    near = Z2.nearest_fill(out[..., :3], Z2.erode(good, 1) if Z2.erode(good, 1).sum() > 30 else good, steps=8)   # 1 px in: v2's rim pixels are outline AA mixes
    lumd = Z2.lum(out) < Z2.lum(near) * 0.75                     # band pixels much darker than the paint next to them
    fix = (geo > 0) & ~paint_dark & ((va < 230) | crumb | (band & lumd))
    out[fix, :3] = near[fix]
    edge = d <= w + extra + 2                                       # only the outline band is re-cut; inside keeps v2's
    a = np.where(edge & ~paint_dark, geo * 255, va)                  # alpha (translucent glass etc.)
    thin0 = (src[..., 3] > 24) & ~Z2.dilate(body, int(w + extra) + 2) & Z2.dilate(va > 0, 1)
    thin = np.zeros_like(thin0)
    for ys, xs in Z2.components(thin0):
        if len(ys) >= 20:                                            # stalks/fuses; smaller bits are outline crumbs
            thin[ys, xs] = True
    a = np.where(thin, src[..., 3], np.where(thin0, 0, a))
    if (a > 128).sum() < PARAMS['keep_area'] * (va > 128).sum():
        a = np.maximum(a, va)          # many small pieces (Herba leaves, shard facets): keep v2's shape, edge colours still fixed
    out[..., 3] = a
    out[thin, :3] = src[thin, :3]
    return np.clip(out, 0, 255).astype(np.uint8)


def convert(rgba, **kw):
    return geo_cut(Z2.convert(rgba, **kw), rgba)


def fringe(rgba):
    """Mean luminance lift (0-255) of semi-transparent edge pixels over the opaque paint just inside them."""
    a = rgba.astype(np.float32)
    semi = (a[..., 3] > 10) & (a[..., 3] < 230)
    solid = a[..., 3] >= 230
    if not semi.any() or not solid.any():
        return 0.0
    near = Z2.nearest_fill(a[..., :3], Z2.erode(solid, 1) if Z2.erode(solid, 1).any() else solid, steps=6)
    lift = Z2.lum(a)[semi] - Z2.lum(near)[semi]
    return float(np.mean(np.clip(lift, 0, None)) * (a[..., 3][semi] / 255).mean())


if __name__ == '__main__':
    src, dst = Path(sys.argv[2]), Path(sys.argv[3])
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob('*.png')):
        Image.fromarray(convert(np.asarray(Image.open(f).convert('RGBA'))), 'RGBA').save(dst / f.name)
