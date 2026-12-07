"""WA: SV item icon -> Z-A treatment, v4 = v3 (WA_za_item_style3, unchanged) + line work to paint + rim settle.
Measured on the 197 same-id SV/Z-A pairs (colour error within 6 px of the edge / median overall, vs stock):
  v3 10.07 / 6.00;  + rim settle 9.71 / 5.79;  + SV line work to paint, then settle 9.17 / 5.11  <- v4.
  lines_to_paint: SV's near-black inner lines (and their antialias) still visible after v3 (the card's face/side line,
  a ball's lower rim line: v2 cut or half-filled them inside its outline band -> dashes) take the nearest non-line
  paint, as Z-A's recipe does for inner line work. settle: rim pixels (<= 2.5 px from the edge) more than `jump` off
  the mean of their rim neighbours (alternating dots) take that mean; stock: median 1 such pixel per icon at jump 45.
Light lip (SV's light line just inside its outline): stock keeps it. lip_to_paint (recolour it toward the body) makes
the match worse at every strength (blend 0.25: 9.29, 0.5: 9.57, 1.0: 10.14), so it is not applied.
  dotted(rgba) -> detector count (flag an icon above 16 at jump 45, stock's p90)
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_za_item_style2 as Z2
import WA_za_item_style3 as Z3

PARAMS = dict(Z3.PARAMS, rim=2.5, jump=30.0, reach=4, lip_blend=1.0)


def _speck(rgba):
    """Rim pixels (within `rim` px of the edge) whose luminance differs by more than `jump` from the mean of their rim
    neighbours (8-neighbourhood restricted to the rim): the alternating light/dark dots along an edge. Smooth edge
    shading (stock Z-A rims are often darker or lighter than the body) does not count."""
    a = rgba.astype(np.float32)
    k = a[..., 3] > 128
    d = Z3.edt(k)
    rim = (a[..., 3] > 64) & (d <= PARAMS['rim'])
    L = np.where(rim, Z2.lum(a), 0)
    acc = np.zeros_like(L); cnt = np.zeros_like(L); rgb = np.zeros_like(a[..., :3])
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                m = Z2._shift(rim, dy, dx)
                acc += np.where(m, Z2._shift(L, dy, dx), 0); cnt += m
                for c in range(3):
                    rgb[..., c] += np.where(m, Z2._shift(a[..., c], dy, dx), 0)
    ok = rim & (cnt >= 2)
    mean = np.where(ok, acc / np.maximum(cnt, 1), 0)
    speck = ok & (np.abs(L - mean) > PARAMS['jump'])
    return a, speck, rgb / np.maximum(cnt, 1)[..., None]


def dotted(rgba):
    return int(_speck(rgba)[1].sum())


def settle(rgba, src, rounds=2):
    out = rgba
    for _ in range(rounds):
        a, speck, nb = _speck(out)
        if not speck.any():
            break
        a[speck, :3] = nb[speck]
        out = np.clip(a, 0, 255).astype(np.uint8)
    return out


def lines_to_paint(rgba, src):
    """Z-A's recipe: SV's inner line work takes the surrounding paint. v2 does it inside, but a line within its outline
    band (the card's face/side line, a ball's lower rim line) gets cut or half-filled -> dashes. Here every visible pixel
    that was SV line work (near-black, or its antialias: darker than 0.75 x the paint beside it next to near-black)
    takes the nearest non-line paint; painted dark areas (v2's rule) and thin parts with no paint within 4 px stay."""
    a = rgba.astype(np.float32)
    s = src.astype(np.float32)
    so = s[..., 3] > 24
    sdark = so & (s[..., :3].max(2) < Z2.DARK)
    thick = Z2.dilate(Z2.dilate(Z2.erode(Z2.erode(sdark, 2)), 2), 2) & sdark
    paint_src = so & ~Z2.dilate(sdark, 1)
    near_src = Z2.nearest_fill(s[..., :3], paint_src, steps=4)
    line = (sdark | (Z2.dilate(sdark, 1) & (Z2.lum(s) < Z2.lum(near_src) * 0.75))) & ~Z2.dilate(thick, 1)
    vis = a[..., 3] > 0
    paint = vis & ~line
    reach = Z2.dilate(paint, PARAMS['reach'])
    fix = vis & line & reach
    if fix.any():
        near = Z2.nearest_fill(a[..., :3], paint, steps=PARAMS['reach'] + 2)
        a[fix, :3] = near[fix]
    return np.clip(a, 0, 255).astype(np.uint8)


def lip_to_paint(rgba, src):
    """Stock majority (WA_lip_study.py): SV's light lip just inside the outline (depth w+0.5..w+2.5, luminance > paint
    3 px deeper + 40) is kept in shape but recoloured to the body paint. Applied to every icon (stock kept it light on
    16 of 76; no measured feature separates those)."""
    w = Z3.outline_width(src)
    if not 2 <= w <= PARAMS['wmax'] + 0.5:
        return rgba
    s = src.astype(np.float32)
    d = Z3.edt(s[..., 3] > 127)
    deep = (d >= w + 3.5) & (d <= w + 6)
    if deep.sum() < 30:
        return rgba
    pv = Z2.nearest_fill(s[..., :3], deep, steps=6)
    lip = (d >= w + 0.5) & (d <= w + 2.5) & (Z2.lum(s) > Z2.lum(pv) + 40) & (s[..., :3].max(2) >= Z2.DARK)
    a = rgba.astype(np.float32)
    fix = lip & (a[..., 3] > 0)
    if fix.any():
        near = Z2.nearest_fill(a[..., :3], deep & (a[..., 3] > 128), steps=6)
        t = PARAMS['lip_blend']
        a[fix, :3] = a[fix, :3] * (1 - t) + near[fix] * t
    return np.clip(a, 0, 255).astype(np.uint8)


def convert(rgba, **kw):
    return settle(lines_to_paint(Z3.convert(rgba, **kw), rgba), rgba)   # lip_to_paint: measured, not used (see top)


if __name__ == '__main__':
    src, dst = Path(sys.argv[2]), Path(sys.argv[3])
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob('*.png')):
        Image.fromarray(convert(np.asarray(Image.open(f).convert('RGBA'))), 'RGBA').save(dst / f.name)
