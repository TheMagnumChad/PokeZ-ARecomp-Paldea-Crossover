"""WA: frozen-icon fit, pass 2 (pass 1 = WA_frozen_fit.py, unchanged). Pass 1 solved framing from the alpha bounding box,
which fails when the shipped icon is cropped by the canvas (Sandy Shocks' head crop, Magnemite's magnets). Pass 2 starts
from pass 1's row in both views and frames {0, 15, 30} (Poliwhirl's spiral phase), then coordinate-descends fill / cx /
cy / yaw on score = IoU - colour error / 255 against the shipped PNG, with shrinking steps. Rows that pass 1 already
matches (IoU >= 0.99) are kept. Static, low priority, one worker.
  python -B WA_frozen_fit2.py   -> WA_frozen_overrides.json (rows replaced) + temp/wa/frozen-fit/{sheet2.png, fit2.json}
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import WA_frozen_fit as F
import WA_stage_icons as S


def objective(WA_icon, model, stem, row, frozen):
    r = F.render(WA_icon, model, stem, row, F.TMP / f'{stem}_try2.png')
    iou, err = F.score(r, frozen)
    return iou - err / 255, iou, err, r


def descend(WA_icon, model, stem, row, frozen, best):
    steps = [('fill', 1.08), ('cx', 0.03), ('cy', 0.03), ('yaw', 6)]
    for shrink in (1.0, 0.5, 0.25):
        improved = True
        while improved:
            improved = False
            for key, step in steps:
                for sgn in (1, -1):
                    cand = dict(row)
                    if key == 'fill':
                        cand['fill'] = round(row['fill'] * (step ** (sgn * shrink)), 4)
                    else:
                        cand[key] = round(row[key] + sgn * step * shrink, 4)
                    res = objective(WA_icon, model, stem, cand, frozen)
                    if res[0] > best[0] + 1e-4:
                        row, best, improved = cand, res, True
                        break
    return row, best


def main():
    S._low_priority()
    import WA_icon
    rows = json.loads(F.OUT_ROWS.read_text())['rows']
    fit1 = json.loads((F.TMP / 'fit.json').read_text())
    frozen = json.loads((HERE / 'WA_frozen_r16.json').read_text())
    models = {j['stem']: j['model'] for j in S.roster()}
    out, tiles = {}, []
    for stem, src in frozen.items():
        f = np.asarray(Image.open(S.WORK / src / f'{stem}_0.png').convert('RGBA'))
        model = models[stem]
        if fit1[stem]['iou'] >= 0.99:
            best = objective(WA_icon, model, stem, rows[stem], f); row = rows[stem]
        else:
            starts = []
            for view in ('head', 'body'):
                for frame in (0, 15, 30):
                    r0 = dict(rows[stem], view=view, frame=frame)
                    if view != rows[stem]['view']:
                        r0.update(fill=0.6, cx=0.5, cy=0.5)
                    starts.append((objective(WA_icon, model, stem, r0, f), r0))
            starts.sort(key=lambda t: -t[0][0])
            row, best = None, (-9,)
            for res, r0 in starts[:2]:
                r1, b1 = descend(WA_icon, model, stem, r0, f, res)
                if b1[0] > best[0]:
                    row, best = r1, b1
        out[stem] = {'source': f'{src}/{stem}_0.png', 'iou': round(best[1], 3), 'colour_err': round(best[2], 2),
                     'pass1': {k: fit1[stem][k] for k in ('iou', 'colour_err')}, 'row': row}
        rows[stem] = row
        Image.fromarray(best[3], 'RGBA').save(F.TMP / f'{stem}_fit2.png')
        tiles.append((stem, f, best[3]))
        print(stem, out[stem], flush=True)
    F.OUT_ROWS.write_text(json.dumps({'about': "override rows that recreate the frozen r3/r4 icons with today's renderer "
                                      '(WA_frozen_fit.py + WA_frozen_fit2.py); applied by WA_install_icons.py', 'rows': rows}, indent=1))
    (F.TMP / 'fit2.json').write_text(json.dumps(out, indent=1))
    W = Image.new('RGB', (3 * 170, len(tiles) * 180), (128, 128, 128)); d = ImageDraw.Draw(W)
    for i, (stem, f, r) in enumerate(tiles):
        diff = np.abs(f.astype(int) - r.astype(int)).max(2).clip(0, 255).astype(np.uint8)
        for j, im in enumerate((Image.fromarray(f, 'RGBA'), Image.fromarray(r, 'RGBA'), Image.fromarray(diff, 'L').convert('RGBA'))):
            t = Image.new('RGBA', (160, 160), (128, 128, 128, 255)); t.alpha_composite(im); W.paste(t.convert('RGB'), (j * 170, i * 180))
        d.text((2, i * 180 + 162), f"{stem} shipped | refit2 | diff  IoU {out[stem]['iou']} err {out[stem]['colour_err']}", fill='white')
    W.save(F.TMP / 'sheet2.png')


if __name__ == '__main__':
    main()
