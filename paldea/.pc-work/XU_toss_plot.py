"""XU: reconcile the two toss tests on the W24 retimed throws (chars3g-full-02).
 A (shipped clip)  hand at the retimed clip's f0 >= 8 cm above its lowest point before the release (a toss tail
                   is still in what plays).
 B (SV source)     SV clip has a hand peak before the wind-up >= 8 cm above the trough after it (a toss exists in
                   the source, whether or not W24's trim already cut it).
Plots 12 B-only packs (SV hand height vs frame; red = toss peak, green = trough, blue = W24 start, black = release)
to D:/Games/Paldea/temp/xu/toss-b-only.png and prints the numbers.   Usage: XU_toss_plot.py
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W24_secondary as S  # noqa: E402
import XU_nemona_throw as X  # noqa: E402
import XU_throw_poststep as P  # noqa: E402

OUT = Path('D:/Games/Paldea/temp/xu/toss-b-only.png')


def rows():
    for pack in sorted(p.parent for p in P.CHARS.glob('*/pack-manifest.json')):
        man = json.loads((pack / 'pack-manifest.json').read_text())
        th = (man.get('v3') or {}).get('throw')
        if not th or th.get('kept'):
            continue
        src = P.sv_source(man)
        if src is None:
            continue
        rr = pack / 'romfs'
        rig = S.rig_of(next(rr.glob('ik_chara/model_uq/*/*.trskl')).read_bytes())
        shipped = X.hand_y(rig, next(rr.glob('ik_chara/motion_uq/*/*_ballthrow01.tranm')).read_bytes())
        hr = th['target_release']
        a = bool(shipped[:hr].argmin() > 2 and shipped[0] > shipped[:hr].min() + P.TOSS_MIN)
        y = X.hand_y(rig, src.read_bytes())
        rel = th['sv_release']
        trough, toss = X.post_toss_start(rig, src.read_bytes(), rel) if rel >= 30 else (0, 0)
        b = bool(rel >= 30 and y[toss] - y[trough] >= P.TOSS_MIN and trough > toss)
        yield {'pack': pack.name, 'A': a, 'B': b, 'y': y, 'toss': toss, 'trough': trough, 'w24_start': th['start'],
               'rel': rel, 'rise': round(float(y[toss] - y[trough]), 3), 'shipped_f0_rise': round(float(
                   shipped[0] - shipped[:hr].min()), 3)}


def panel(r, w=420, h=200):
    im = Image.new('RGB', (w, h), 'white')
    d = ImageDraw.Draw(im)
    y = r['y']
    lo, hi = float(y.min()) - 0.05, float(y.max()) + 0.05
    px = lambda f: 10 + (w - 20) * f / (len(y) - 1)
    py = lambda v: h - 20 - (h - 40) * (v - lo) / (hi - lo)
    d.line([(px(i), py(v)) for i, v in enumerate(y)], fill='black', width=2)
    for f, c in ((r['toss'], 'red'), (r['trough'], 'green'), (r['w24_start'], 'blue'), (r['rel'], 'black')):
        d.line([(px(f), 18), (px(f), h - 20)], fill=c, width=1)
    d.text((6, 2), f"{r['pack'][:34]} rise {r['rise']} start {r['w24_start']:.0f}", fill='black')
    return im


if __name__ == '__main__':
    rs = list(rows())
    both = sum(r['A'] and r['B'] for r in rs)
    print(f"packs {len(rs)}  A {sum(r['A'] for r in rs)}  B {sum(r['B'] for r in rs)}  both {both}  "
          f"A-only {sum(r['A'] and not r['B'] for r in rs)}  B-only {sum(r['B'] and not r['A'] for r in rs)}")
    bonly = [r for r in rs if r['B'] and not r['A']]
    cut = sum(r['w24_start'] >= r['trough'] for r in bonly)
    print(f'B-only with W24 start already at/after the trough (toss already cut): {cut} of {len(bonly)}')
    pick = bonly[:: max(1, len(bonly) // 12)][:12]
    sheet = Image.new('RGB', (420 * 3, 200 * 4), 'white')
    for i, r in enumerate(pick):
        sheet.paste(panel(r), ((i % 3) * 420, (i // 3) * 200))
        print(r['pack'][:36], 'toss', r['toss'], 'trough', r['trough'], 'w24', r['w24_start'], 'rel', r['rel'],
              'rise', r['rise'], 'shipped f0 rise', r['shipped_f0_rise'])
    sheet.save(OUT)
    print(OUT.as_posix())
