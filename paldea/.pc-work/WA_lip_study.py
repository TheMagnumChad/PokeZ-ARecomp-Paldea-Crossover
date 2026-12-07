"""WA: what Z-A did with SV's light lip (a light paint line just inside SV's black outline), on the 197 same-id pairs.
Lip pixel: SV opaque, at depth w+0.5..w+2.5 from SV's edge (w = outline width), luminance > paint 3 px deeper + 40.
For each lip pixel, Z-A at the same place: trimmed (alpha < 128), kept light (lum > Z-A paint 3 px deeper + 25), or
recoloured (kept, not light).   python -B WA_lip_study.py -> temp/wa/items/lip-study.json + lip-study.png
"""
import glob, json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_za_item_style2 as Z2
import WA_za_item_style3 as Z3

R = Path('D:/Games/Paldea/temp/wa/items')


def deeper(rgb, d, lo, hi):
    return Z2.nearest_fill(rgb, (d >= lo) & (d <= hi), steps=6)


def study():
    rows = []
    for f in sorted(glob.glob(str(R / 'za_all/*.png'))):
        s = R / 'sv_all' / os.path.basename(f)
        if not s.exists():
            continue
        z = np.asarray(Image.open(f).convert('RGBA')).astype(np.float32); v = np.asarray(Image.open(s).convert('RGBA')).astype(np.float32)
        if z.shape != v.shape:
            continue
        w = Z3.outline_width(v.astype(np.uint8))
        if not 2 <= w <= 5.5:
            continue
        d = Z3.edt(v[..., 3] > 127)
        ring = (d >= w + 0.5) & (d <= w + 2.5)
        pv = deeper(v[..., :3], d, w + 3.5, w + 6)
        lip = ring & (Z2.lum(v) > Z2.lum(pv) + 40) & (v[..., :3].max(2) >= Z2.DARK)
        if lip.sum() < 25:
            continue
        zd = Z3.edt(z[..., 3] > 127)
        pz = Z2.nearest_fill(z[..., :3], zd >= 3, steps=8)
        za = z[..., 3] > 128
        kept_light = lip & za & (Z2.lum(z) > Z2.lum(pz) + 25)
        rows.append({'icon': os.path.basename(f), 'w': round(w, 2), 'lip_px': int(lip.sum()),
                     'trimmed': round(float((lip & ~za).sum() / lip.sum()), 3),
                     'kept_light': round(float(kept_light.sum() / lip.sum()), 3),
                     'recoloured': round(float((lip & za & ~kept_light).sum() / lip.sum()), 3)})
    return rows


if __name__ == '__main__':
    rows = study()
    agg = {k: round(float(np.median([r[k] for r in rows])), 3) for k in ('trimmed', 'kept_light', 'recoloured')}
    wsum = sum(r['lip_px'] for r in rows)
    pooled = {k: round(sum(r[k] * r['lip_px'] for r in rows) / wsum, 3) for k in ('trimmed', 'kept_light', 'recoloured')}
    (R / 'lip-study.json').write_text(json.dumps({'icons_with_lip': len(rows), 'median': agg, 'pooled': pooled, 'rows': rows}, indent=1))
    print(len(rows), 'icons with a lip; median', agg, 'pooled', pooled)
    for r in sorted(rows, key=lambda r: -r['lip_px'])[:12]:
        print(r)
