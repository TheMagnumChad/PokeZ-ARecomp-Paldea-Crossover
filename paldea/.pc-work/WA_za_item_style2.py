"""WA: SV item icon -> Z-A treatment, numpy + Pillow only (runs on the project's own Python; no scipy on a player PC).

Same method as WA_za_item_style.py (outer black outline cut, inner line work recoloured, painted darks kept; fitted on
197 same-id pairs, see temp/wa/items/za-style-recipe.md), plus a despeckle limited to the removed-outline band:
isolated near-black pixels left along the new rim (outline antialias crumbs, e.g. the tomato slice) take the nearest
paint colour.
  python -B WA_za_item_style2.py fit                 numbers against the pairs
  python -B WA_za_item_style2.py convert IN OUT      every IN/*.png -> OUT/
"""
from collections import deque
import glob
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

DARK = 70
PARAMS = {'band': 6, 'shade': 1.0, 'halo': 2, 'speck': 0.62}


def _shift(m, dy, dx):
    o = np.zeros_like(m)
    h, w = m.shape
    o[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return o


def erode(m, n=1):
    for _ in range(n):
        o = m.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                o &= _shift(m, dy, dx)
        m = o
    return m


def dilate(m, n=1):
    for _ in range(n):
        o = m.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                o |= _shift(m, dy, dx)
        m = o
    return m


def depth(m, cap):
    """Chessboard distance (px) from outside m, capped: how many erosions a pixel survives, + 1."""
    d = np.zeros(m.shape, np.int32)
    cur = m.copy()
    for k in range(1, cap + 1):
        d[cur] = k
        cur = erode(cur)
        if not cur.any():
            break
    d[cur] = cap + 1
    return d


def components(m):
    """List of (ys, xs) per 8-connected component (BFS; only used on the small thick-dark set)."""
    seen = np.zeros(m.shape, bool)
    h, w = m.shape
    out = []
    for y0, x0 in zip(*np.nonzero(m)):
        if seen[y0, x0]:
            continue
        q, ys, xs = deque([(y0, x0)]), [], []
        seen[y0, x0] = True
        while q:
            y, x = q.popleft()
            ys.append(y), xs.append(x)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        q.append((yy, xx))
        out.append((np.array(ys), np.array(xs)))
    return out


def nearest_fill(rgb, fill, steps=24):
    """Colour of the nearby paint for every pixel: grow the fill outwards by neighbour averaging."""
    col = np.where(fill[..., None], rgb, 0).astype(np.float32)
    have = fill.copy()
    for _ in range(steps):
        if have.all():
            break
        acc = np.zeros_like(col)
        cnt = np.zeros(have.shape, np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    sh = _shift(have, dy, dx)
                    acc += np.where(sh[..., None], np.stack([_shift(col[..., c], dy, dx) for c in range(3)], -1), 0)
                    cnt += sh
        new = ~have & (cnt > 0)
        col[new] = acc[new] / cnt[new][:, None]
        have |= new
    return col


def lum(a):
    return a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)


def convert(rgba, band=None, shade=None, halo=None, speck=None):
    p = dict(PARAMS)
    p.update({k: v for k, v in (('band', band), ('shade', shade), ('halo', halo), ('speck', speck)) if v is not None})
    band, shade, halo, speck = int(p['band']), p['shade'], p['halo'], p['speck']
    a = rgba.astype(np.float32)
    al = a[..., 3]
    opaque = al > 24
    mx = a[..., :3].max(2)
    dark = opaque & (mx < DARK)
    dist = depth(opaque, band + 3)
    thick = dilate(dilate(erode(erode(dark, 2)), 2), 2) & dark     # opening + regrow: painted dark areas
    keep_thick = np.zeros_like(thick)
    for ys, xs in components(thick):
        if len(ys) >= 150 and (dist[ys, xs] > band + 2).any():   # outline junctions are small and shallow
            keep_thick[ys, xs] = True
    line = dark & ~keep_thick
    outer = line & (dist <= band)
    keep = opaque & ~outer
    fill0 = keep & ~line
    lonely = outer & ~dilate(fill0, band + 1)                       # thin parts: never cut away entirely
    keep |= lonely
    fill = keep & ~line
    if not fill.any():
        return rgba
    near = nearest_fill(a[..., :3], fill)
    out = a.copy()
    inner = keep & line & ~lonely
    out[inner, :3] = near[inner] * shade
    out[lonely, :3] = near[lonely] * 0.85
    kd = depth(keep, halo + 1)
    edge = keep & (kd <= halo) & (lum(a) < lum(near) * 0.85)
    out[edge, :3] = near[edge]
    # despeckle (removed-outline band only): near-black crumbs with few dark neighbours take the paint colour
    zone = keep & (dist <= band + 2)
    # crumbs are outline/paint antialias mixes: much darker than the paint around them (e.g. 73,43,39 on a red rim)
    crumb = zone & (lum(out) < lum(near) * speck) & ~keep_thick & ~lonely
    out[crumb, :3] = near[crumb]
    m = np.asarray(Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5)), np.float32) / 255
    out[..., 3] = np.clip(np.minimum(m * 255 * 1.15, al), 0, 255)
    hidden = ~keep & (m < 0.5)
    out[hidden, :3] = near[hidden]
    return np.clip(out, 0, 255).astype(np.uint8)


def score(conv, za):
    za_a, cv_a = za[..., 3] > 128, conv[..., 3] > 128
    iou = (za_a & cv_a).sum() / max((za_a | cv_a).sum(), 1)
    both = za_a & cv_a
    err = np.abs(conv[..., :3].astype(float) - za[..., :3])[both].mean() if both.any() else 99
    rim = both & ~erode(cv_a, 3)
    spk = ((lum(conv) < lum(za) * 0.62) & rim).sum()   # rim pixels much darker than stock's there (crumbs)
    return iou, err, spk


def fit(root='D:/Games/Paldea/temp/wa/items'):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import WA_za_item_style as V1   # only for the before/after comparison; needs scipy
    rows = []
    for f in sorted(glob.glob(f'{root}/za_all/*.png')):
        s = f'{root}/sv_all/' + os.path.basename(f)
        if not os.path.exists(s):
            continue
        z, v = np.asarray(Image.open(f).convert('RGBA')), np.asarray(Image.open(s).convert('RGBA'))
        if z.shape != v.shape:
            continue
        rows.append(score(v, z) + score(V1.convert(v), z) + score(convert(v), z))
    r = np.array(rows, float)
    med = lambda c: round(float(np.median(r[:, c])), 3)
    print(json.dumps({'pairs': len(r), 'raw_sv': {'iou': med(0), 'err': med(1), 'crumbs_total': int(r[:, 2].sum())},
                      'v1_scipy': {'iou': med(3), 'err': med(4), 'crumbs_total': int(r[:, 5].sum())},
                      'v2_numpy_despeckle': {'iou': med(6), 'err': med(7), 'crumbs_total': int(r[:, 8].sum()),
                                             'iou_p10': round(float(np.percentile(r[:, 6], 10)), 3)}}))


if __name__ == '__main__':
    if sys.argv[1:2] == ['convert']:
        src, dst = Path(sys.argv[2]), Path(sys.argv[3])
        dst.mkdir(parents=True, exist_ok=True)
        for f in sorted(src.glob('*.png')):
            Image.fromarray(convert(np.asarray(Image.open(f).convert('RGBA'))), 'RGBA').save(dst / f.name)
    else:
        fit()
