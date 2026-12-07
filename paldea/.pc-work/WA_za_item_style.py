"""WA: convert SV item icon art (player's own copy) to Z-A's item-icon treatment.

Measured on 197 items both games ship (same id, same painting): a Z-A icon is the SV painting with
  1. the outer black outline cut away (Z-A opaque area = 0.81-0.92 x SV's, median 0.88; the cut edge antialiased),
  2. interior black line work recoloured into the surrounding object colour, darkened (Z-A luminance where SV had
     black lines: median 143),
  3. everything else unchanged (median 83 % of the other pixels identical; canvas, painted size and placement as SV).
convert() does exactly that; fit() tunes the two parameters against the pairs and reports the error.
  python -I -B WA_za_item_style.py fit    (needs scipy: run with D:/Games/Paldea/tools/vj-uv/venv python)
"""
import glob
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

DARK = 70          # SV line work: luminance below this (outline is near-black, AA ramps up)
PARAMS = {'band': 6.0, 'shade': 1.0, 'halo': 2}   # fit on 197 pairs: alpha IoU 0.97 (raw SV 0.88), RGB error 7.3 (raw 12.3)


def lum(a):
    return a[..., :3] @ np.array([0.299, 0.587, 0.114])


def convert(rgba, band=None, shade=None, halo=None):
    band = PARAMS['band'] if band is None else band
    shade = PARAMS['shade'] if shade is None else shade
    halo = PARAMS['halo'] if halo is None else halo
    a = rgba.astype(np.float32)
    al = a[..., 3]
    opaque = al > 24
    L = lum(a)
    dark = opaque & (a[..., :3].max(2) < DARK)   # line work is near-black in every channel (saturated dark reds are paint)
    # thick dark areas are painted parts (a ball's black band, dark fur), not line work: never touch them
    thick = ndimage.binary_opening(dark, structure=np.ones((3, 3)), iterations=2)
    thick = ndimage.binary_dilation(thick, iterations=2) & dark
    dist = ndimage.distance_transform_edt(opaque)
    # outline corners also pass the opening: a thick blob counts as painted only if it reaches well inside
    lab, n = ndimage.label(thick)
    deep = np.unique(lab[thick & (dist > band + 2)])
    sizes = ndimage.sum(thick, lab, deep) if len(deep) else []
    deep = [d for d, z in zip(deep, sizes) if d > 0 and z >= 150]   # outline junctions are small; painted darks are areas
    thick = np.isin(lab, deep)
    line = dark & ~thick
    # the outer outline is the line work next to the outside of the shape
    outer = line & (dist <= band)
    keep = opaque & ~outer
    # never cut away a thin part entirely (cords, stalks): keep outline pixels whose removal would empty
    # their neighbourhood of fill
    fill0 = keep & ~line
    lonely = outer & ~ndimage.binary_dilation(fill0, iterations=int(band) + 1)
    keep |= lonely
    dark = line
    fill = keep & ~dark
    if not fill.any():
        return rgba
    # nearest fill colour for every pixel (used to recolour inner lines and the new edge halo)
    _, (iy, ix) = ndimage.distance_transform_edt(~fill, return_indices=True)
    near = a[iy, ix, :3]
    out = a.copy()
    inner = keep & dark & ~lonely
    out[inner, :3] = near[inner] * shade
    out[lonely, :3] = near[lonely] * 0.85   # kept thin parts (cords, wrapper tips): their own colour, not black
    # dark antialias halo left where the outline met the fill: replace with the fill colour
    edge = keep & (ndimage.distance_transform_edt(keep) <= halo) & (L < lum(near) * 0.85)
    out[edge, :3] = near[edge]
    # new alpha: the kept region, antialiased like stock (soft 1 px edge)
    m = ndimage.gaussian_filter(keep.astype(np.float32), 0.5)
    out[..., 3] = np.clip(np.minimum(m * 255 * 1.15, al), 0, 255)
    out[~keep & (m < 0.5), :3] = near[~keep & (m < 0.5)]
    return np.clip(out, 0, 255).astype(np.uint8)


def score(conv, za):
    za_a, cv_a = za[..., 3] > 128, conv[..., 3] > 128
    iou = (za_a & cv_a).sum() / max((za_a | cv_a).sum(), 1)
    both = za_a & cv_a
    err = np.abs(conv[..., :3].astype(float) - za[..., :3])[both].mean() if both.any() else 99
    return iou, err


def pairs(root='D:/Games/Paldea/temp/wa/items'):
    for f in sorted(glob.glob(f'{root}/za_all/*.png')):
        s = f'{root}/sv_all/' + os.path.basename(f)
        if os.path.exists(s):
            z, v = np.asarray(Image.open(f).convert('RGBA')), np.asarray(Image.open(s).convert('RGBA'))
            if z.shape == v.shape:
                yield os.path.basename(f), v, z


def fit():
    ps = list(pairs())
    base = [score(v, z) for _, v, z in ps]
    best = None
    for band in (5.0, 6.0, 7.0, 8.0):
        for shade in (0.85, 0.95, 1.05):
            r = np.array([score(convert(v, band, shade), z) for _, v, z in ps])
            key = (np.median(r[:, 1]) - 40 * np.median(r[:, 0]))
            if best is None or key < best[0]:
                best = (key, band, shade, np.median(r, 0), np.percentile(r[:, 0], 10))
    b = np.array(base)
    print(json.dumps({'pairs': len(ps), 'raw_sv_vs_za': {'iou_med': round(float(np.median(b[:, 0])), 3), 'rgb_err_med': round(float(np.median(b[:, 1])), 2)},
                      'converted': {'band': best[1], 'shade': best[2], 'iou_med': round(float(best[3][0]), 3), 'iou_p10': round(float(best[4]), 3),
                                    'rgb_err_med': round(float(best[3][1]), 2)}}))


if __name__ == '__main__':
    if sys.argv[1:2] == ['convert']:   # convert IN_DIR OUT_DIR: every *.png
        src, dst = Path(sys.argv[2]), Path(sys.argv[3])
        dst.mkdir(parents=True, exist_ok=True)
        for f in sorted(src.glob('*.png')):
            Image.fromarray(convert(np.asarray(Image.open(f).convert('RGBA'))), 'RGBA').save(dst / f.name)
    else:
        fit()
