"""WA: line a tile up with its sibling form (same camera, same head position and scale), as done by hand for winter Sawsbuck.
Iterates fill/cx/cy until the tile's eye box (or, for head-is-body species, its silhouette box) matches the reference.
  python -B WA_sibling_align.py STEM REF_STEM [eye|alpha] [MODEL_ROOT]   prints the row to put in WA_icon.OVERRIDES
"""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_icon

OUT = Path('D:/Games/Paldea/temp/wa/signoff/align')


def box(r, png, mode):
    if mode == 'eye':
        b = r.get('eye_box')
        return np.array(b, float) if b else None
    a = np.asarray(Image.open(png))[..., 3] > 16
    ys, xs = np.nonzero(a)
    return np.array([xs.min(), ys.min(), xs.max(), ys.max()], float) / a.shape[0]


def align(stem, model, target, mode, base):
    """target = [x0, y0, x1, y1] in tile units. Keeps every non-framing key of the stem's current row."""
    kw = {k: v for k, v in (base or {}).items() if k not in ('fill', 'cx', 'cy')}
    fill, cx, cy = (base or {}).get('fill', 0.6), 0.5, 0.5
    tc, tw = (target[:2] + target[2:]) / 2, target[2] - target[0]
    OUT.mkdir(parents=True, exist_ok=True)
    best = None
    for it in range(5):
        WA_icon.OVERRIDES[stem] = dict(kw, fill=round(fill, 3), cx=round(cx, 3), cy=round(cy, 3))
        png = OUT / f'{stem}_{it}.png'
        r = WA_icon.icon(model, str(png))
        b = box(r, png, mode)
        if b is None:
            return None
        c, w = (b[:2] + b[2:]) / 2, b[2] - b[0]
        err = float(np.hypot(*(c - tc)) + abs(w / tw - 1) * 0.2)
        if best is None or err < best[0]:
            best = (err, dict(WA_icon.OVERRIDES[stem]), png, WA_icon.facing_ok(r))
        if err < 0.02:
            break
        fill *= float(np.clip(tw / max(w, 1e-3), 0.6, 1.6))
        cx -= float(c[0] - tc[0])     # cx up -> subject moves left in the tile
        cy -= float(c[1] - tc[1])     # cy up -> subject moves down
    return {'stem': stem, 'row': best[1], 'err': round(best[0], 3), 'png': str(best[2]), 'facing_ok': best[3]}


if __name__ == '__main__':
    stem, ref = sys.argv[1], sys.argv[2]
    mode = sys.argv[3] if len(sys.argv) > 3 else 'eye'
    rep = json.loads(Path('D:/Games/Paldea/temp/wa/signoff/report.json').read_text())
    meas = json.loads(Path('D:/Games/Paldea/temp/wa/signoff/meas.json').read_text())
    import WA_signoff
    models = {j['stem']: j['model'] for j, *_ in WA_signoff.full_set()}
    refs = ref.split(',')
    tgt = np.median([box(meas[s], rep[s]['png'], mode) for s in refs], 0)
    print(json.dumps(align(stem, models[stem], tgt, mode, WA_icon.OVERRIDES.get(stem))))
