"""WA: converter variants vs stock on the same-id SV/Z-A pairs (temp/wa/items/sv_all + za_all), read-only.
Per variant: colour error within 6 px of the edge (mean of per-icon means), median overall error, dotted count p50/p90
(Z4 neighbour-mean detector) and 'pairs' = rim pixels whose luminance is > 30 off the median of the 5 rim pixels around
them along the 3 px rim (catches 2-pixel specks).   python -B WA_item_measure5.py
"""
import glob, json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_za_item_style2 as Z2
import WA_za_item_style3 as Z3
import WA_za_item_style4 as Z4
import WA_za_item_style5 as Z5

R = Path('D:/Games/Paldea/temp/wa/items')


def pairs_speck(rgba):
    a = rgba.astype(np.float32); k = a[..., 3] > 128
    rim = (a[..., 3] > 64) & (Z3.edt(k) <= 3.0)
    L = Z2.lum(a)
    big = np.where(rim, L, np.nan)
    # median over a 5x5 window restricted to rim pixels
    pad = np.pad(big, 2, constant_values=np.nan)
    win = np.stack([pad[dy:dy + L.shape[0], dx:dx + L.shape[1]] for dy in range(5) for dx in range(5)])
    with np.errstate(all='ignore'):
        med = np.nanmedian(win, 0)
    return int((rim & (np.abs(L - med) > 30)).sum())


def main():
    var = {'v4': Z4.convert, 'v7': Z5.convert7}
    acc = {k: {'edge': [], 'all': [], 'dot': [], 'pair': []} for k in var}
    acc['stock'] = {'dot': [], 'pair': []}
    for f in sorted(glob.glob(str(R / 'za_all/*.png'))):
        s = R / 'sv_all' / os.path.basename(f)
        if not s.exists():
            continue
        z = np.asarray(Image.open(f).convert('RGBA')); v = np.asarray(Image.open(s).convert('RGBA'))
        if z.shape != v.shape:
            continue
        acc['stock']['dot'].append(Z4.dotted(z)); acc['stock']['pair'].append(int(Z5.deep_specks(z).sum()))
        zk = z[..., 3] > 128; edge = zk & (Z3.edt(zk) <= 6)
        for k, fn in var.items():
            o = fn(v); ok = o[..., 3] > 128
            both = ok & zk
            d = np.abs(o[..., :3].astype(float) - z[..., :3]).mean(2)
            acc[k]['edge'].append(float(d[both & edge].mean()) if (both & edge).any() else 0)
            acc[k]['all'].append(float(d[both].mean()) if both.any() else 0)
            acc[k]['dot'].append(Z4.dotted(o)); acc[k]['pair'].append(int(Z5.deep_specks(o).sum()))
    res = {}
    for k, a in acc.items():
        res[k] = {'n': len(a['dot']), 'dotted_p50_p90': [float(np.percentile(a['dot'], 50)), float(np.percentile(a['dot'], 90))],
                  'pairs_p50_p90': [float(np.percentile(a['pair'], 50)), float(np.percentile(a['pair'], 90))]}
        if 'edge' in a:
            res[k].update(edge6=round(float(np.mean(a['edge'])), 2), median_all=round(float(np.median(a['all'])), 2))
    (R / 'measure5.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


if __name__ == '__main__':
    main()
