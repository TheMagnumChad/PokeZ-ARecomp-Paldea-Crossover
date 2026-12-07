"""WA: recreate the 8 frozen icons (WA_frozen_r16.json: shipped PNGs from rounds r3/r4, whose renderer no longer exists)
as override rows for today's renderer, so a player install can rebuild them from the player's own models.
Per stem: view in (head, body) x yaw in (20, 28, 36); fill / cx / cy solved from the alpha bounding box against the
shipped PNG (2 refinement passes); score = alpha IoU and mean colour difference on the overlap. Static, low priority.
  python -B WA_frozen_fit.py            -> WA_frozen_overrides.json + temp/wa/frozen-fit/{sheet.png, fit.json}
Rows are applied by WA_install_icons.py (they win over WA_icon.OVERRIDES and WA_overrides_auto.json).
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import WA_stage_icons as S

OUT_ROWS = HERE / 'WA_frozen_overrides.json'
TMP = Path('D:/Games/Paldea/temp/wa/frozen-fit')


def bbox(a):
    ys, xs = np.nonzero(a[..., 3] > 128)
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else None


def score(r, f):
    ra, fa = r[..., 3] > 128, f[..., 3] > 128
    iou = (ra & fa).sum() / max((ra | fa).sum(), 1)
    both = ra & fa
    err = float(np.abs(r[..., :3].astype(float) - f[..., :3])[both].mean()) if both.any() else 99.0
    return float(iou), err


def render(WA_icon, model, stem, row, out):
    saved = WA_icon.OVERRIDES.get(stem)
    WA_icon.OVERRIDES[stem] = row
    try:
        WA_icon.icon(model, str(out))
    finally:
        if saved is None:
            WA_icon.OVERRIDES.pop(stem, None)
        else:
            WA_icon.OVERRIDES[stem] = saved
    return np.asarray(Image.open(out).convert('RGBA'))


def fit_one(WA_icon, model, stem, frozen):
    fb = bbox(frozen); fw, fh = fb[2] - fb[0], fb[3] - fb[1]; fcx, fcy = (fb[0] + fb[2]) / 2, (fb[1] + fb[3]) / 2
    best = None
    for view in ('head', 'body'):
        for yaw in (20, 28, 36):
            row = {'view': view, 'yaw': yaw, 'fill': 0.6, 'cx': 0.5, 'cy': 0.5}
            for _ in range(3):
                r = render(WA_icon, model, stem, row, TMP / f'{stem}_try.png')
                rb = bbox(r)
                if rb is None:
                    break
                rw, rh = rb[2] - rb[0], rb[3] - rb[1]
                k = ((fw / rw) * (fh / rh)) ** 0.5
                rcx, rcy = (rb[0] + rb[2]) / 2, (rb[1] + rb[3]) / 2
                # fill scales the subject about the frame point; the frame point sits at (cx, cy) of the canvas
                row = dict(row, fill=round(row['fill'] * k, 4),
                           cx=round(row['cx'] + (fcx - (80 + (rcx - 80) * k)) / 160, 4),
                           cy=round(row['cy'] + (fcy - (80 + (rcy - 80) * k)) / 160, 4))
            r = render(WA_icon, model, stem, row, TMP / f'{stem}_try.png')
            iou, err = score(r, frozen)
            cand = (iou - err / 255, iou, err, row, r)
            if best is None or cand[0] > best[0]:
                best = cand
    return best


def main():
    S._low_priority()
    import WA_icon
    TMP.mkdir(parents=True, exist_ok=True)
    frozen = json.loads((HERE / 'WA_frozen_r16.json').read_text())
    models = {j['stem']: j['model'] for j in S.roster()}
    rows, fit, tiles = {}, {}, []
    for stem, src in frozen.items():
        f = np.asarray(Image.open(S.WORK / src / f'{stem}_0.png').convert('RGBA'))
        _, iou, err, row, r = fit_one(WA_icon, models[stem], stem, f)
        rows[stem] = row
        fit[stem] = {'source': f'{src}/{stem}_0.png', 'iou': round(iou, 3), 'colour_err': round(err, 2), 'row': row}
        Image.fromarray(r, 'RGBA').save(TMP / f'{stem}_fit.png')
        tiles.append((stem, f, r))
        print(stem, fit[stem], flush=True)
    OUT_ROWS.write_text(json.dumps({'about': 'override rows that recreate the frozen r3/r4 icons with today\'s renderer '
                                    '(WA_frozen_fit.py); applied by WA_install_icons.py', 'rows': rows}, indent=1))
    (TMP / 'fit.json').write_text(json.dumps(fit, indent=1))
    W = Image.new('RGB', (3 * 170, len(tiles) * 180), (128, 128, 128)); d = ImageDraw.Draw(W)
    for i, (stem, f, r) in enumerate(tiles):
        diff = np.abs(f.astype(int) - r.astype(int)).max(2).clip(0, 255).astype(np.uint8)
        for j, im in enumerate((Image.fromarray(f, 'RGBA'), Image.fromarray(r, 'RGBA'), Image.fromarray(diff, 'L').convert('RGBA'))):
            t = Image.new('RGBA', (160, 160), (128, 128, 128, 255)); t.alpha_composite(im); W.paste(t.convert('RGB'), (j * 170, i * 180))
        d.text((2, i * 180 + 162), f"{stem} shipped | refit | diff  IoU {fit[stem]['iou']} err {fit[stem]['colour_err']}", fill='white')
    W.save(TMP / 'sheet.png')


if __name__ == '__main__':
    main()
