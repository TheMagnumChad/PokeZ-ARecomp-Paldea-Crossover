"""WA sign-off prep (2026-12-04): measure the whole shipped icon set (icons-wa-09 main roster + icons-wa-03c-02), check
facing/framing and sibling consistency, build the user's review sheets. Static; one low-priority worker.
  python -B WA_signoff.py measure     re-render normals with the current rows -> temp/wa/signoff/meas (+ meas.json)
  python -B WA_signoff.py report      checks + sibling outliers -> temp/wa/signoff/report.json
  python -B WA_signoff.py sheets      review sheets -> temp/wa/review/
"""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_stage_icons as S
import WA_stage_03c as T   # note: importing T repoints S.WORK/S.roster; restore below

MAIN_WORK = Path('D:/Games/Paldea/temp/wa/batch')
C03_WORK = Path('D:/Games/Paldea/temp/wa/batch03c')
OUT = Path('D:/Games/Paldea/temp/wa/signoff')
REVIEW = Path('D:/Games/Paldea/temp/wa/review')


def full_set():
    """[(job, shipped normal png, shipped shiny png, user-last-saw png or None, batch)]."""
    import importlib
    importlib.reload(S)   # undo T's repointing for the main roster
    main = S.roster()
    frozen = S.FROZEN
    rows = []
    for j in main:
        d = MAIN_WORK / frozen.get(j['stem'], 'png')
        rows.append((j, d / f"{j['stem']}_0.png", d / f"{j['stem']}_1.png", MAIN_WORK / 'png-r4' / f"{j['stem']}_0.png", 'main'))
    for j in T.roster():
        rows.append((j, C03_WORK / 'png' / f"{j['stem']}_0.png", C03_WORK / 'png' / f"{j['stem']}_1.png",
                     C03_WORK / 'png-sheet03c' / f"{j['stem']}_0.png", '03c'))
    return rows


def _measure(a):
    import WA_icon
    stem, model = a
    out = OUT / 'meas' / f'{stem}.png'
    r = WA_icon.icon(model, str(out))
    return stem, r


def measure():
    (OUT / 'meas').mkdir(parents=True, exist_ok=True)
    rows = full_set()
    with ProcessPoolExecutor(1, initializer=S._low_priority) as pool:
        res = dict(pool.map(_measure, [(j['stem'], j['model']) for j, *_ in rows]))
    (OUT / 'meas.json').write_text(json.dumps(res, indent=0))


def _same(a, b, tol=3):
    x, y = np.asarray(Image.open(a)).astype(int), np.asarray(Image.open(b)).astype(int)
    return x.shape == y.shape and int(np.abs(x - y).max()) <= tol


def report():
    import WA_icon
    rows = full_set()
    meas = json.loads((OUT / 'meas.json').read_text())
    rep = {}
    for j, png, shiny, seen, batch in rows:
        s = j['stem']
        m = meas[s]
        r = {'species': j['species'], 'form': j['form'], 'name': j['name'], 'batch': batch, 'group': j['group'], 'png': str(png), 'shiny': str(shiny)}
        r['measured'] = _same(OUT / 'meas' / f'{s}.png', png)   # the measurement belongs to the shipped tile
        r['changed_since_seen'] = not _same(png, seen) if seen.is_file() else True
        r['facing_ok'] = WA_icon.facing_ok(m) or s in S.FACING_EXEMPT or s in T.EXEMPT
        r['face_x'], r['eye_box'], r['head_share'] = m.get('face_x'), m.get('eye_box'), m.get('head_share')
        a, b = np.asarray(Image.open(png))[..., 3] > 16, np.asarray(Image.open(shiny))[..., 3] > 16
        r['shiny_mask_iou'] = round(float((a & b).sum() / max((a | b).sum(), 1)), 3)   # shiny must be the same silhouette
        sh = np.asarray(Image.open(shiny).convert('RGBA')).astype(float)
        r['shiny_same_as_normal'] = _same(png, shiny, 2)
        v = sh[..., 3] > 128
        r['shiny_lum'] = round(float((sh[..., :3][v] @ [0.299, 0.587, 0.114]).mean()), 1) if v.any() else 0
        rep[s] = r
    # sibling consistency: tiles of one species must put the eyes at the same place and scale
    by = {}
    for s, r in rep.items():
        if r['eye_box'] and r['measured']:
            by.setdefault(r['species'], []).append(s)
    out = []
    for sp, stems in by.items():
        if len(stems) < 2:
            continue
        c = np.array([[(rep[s]['eye_box'][0] + rep[s]['eye_box'][2]) / 2, (rep[s]['eye_box'][1] + rep[s]['eye_box'][3]) / 2,
                       rep[s]['eye_box'][2] - rep[s]['eye_box'][0]] for s in stems])
        med = np.median(c, 0)
        for s, v in zip(stems, c):
            dpos = float(np.hypot(*(v[:2] - med[:2])))
            ratio = float(v[2] / max(med[2], 1e-3))
            rep[s]['sibling'] = {'n': len(stems), 'dpos': round(dpos, 3), 'scale': round(ratio, 2)}
            if dpos > 0.08 or not 0.75 <= ratio <= 1.33:
                out.append(s)
    for s in out:
        rep[s]['sibling_outlier'] = True
    (OUT / 'report.json').write_text(json.dumps(rep, indent=1))
    flagged = {s for s, r in rep.items() if not r['facing_ok'] or r.get('sibling_outlier') or r['shiny_mask_iou'] < 0.97}
    print(json.dumps({'tiles': len(rep), 'measured_matches_shipped': sum(r['measured'] for r in rep.values()),
                      'facing_fail': [s for s, r in rep.items() if not r['facing_ok']], 'sibling_outliers': out,
                      'shiny_silhouette_diff': [s for s, r in rep.items() if r['shiny_mask_iou'] < 0.97],
                      'shiny_identical_to_normal': [s for s, r in rep.items() if r['shiny_same_as_normal']],
                      'changed_since_seen': sum(r['changed_since_seen'] for r in rep.values()), 'flagged': len(flagged)}, indent=0))


GENS = [(1, 151), (152, 251), (252, 386), (387, 493), (494, 649), (650, 721), (722, 809), (810, 905), (906, 1100)]


def _gen(sp):
    return next(i + 1 for i, (a, b) in enumerate(GENS) if a <= sp <= b) if sp <= 1100 else 9


def _sheet(items, path, title, cols=10, shiny=False):
    rows_n = (len(items) + cols - 1) // cols
    W = Image.new('RGB', (cols * 168 + 8, rows_n * 186 + 30), (52, 60, 78))
    d = ImageDraw.Draw(W)
    d.text((6, 8), title, fill=(255, 255, 190))
    for n, (png, label, mark) in enumerate(items):
        x, y = (n % cols) * 168 + 4, (n // cols) * 186 + 30
        t = Image.new('RGBA', (160, 160), (88, 160, 190, 255))
        t.alpha_composite(Image.open(png).convert('RGBA'))
        W.paste(t.convert('RGB'), (x, y))
        if mark:
            d.rectangle([x, y, x + 159, y + 159], outline=(255, 210, 60), width=3)
        d.text((x, y + 163), label[:27], fill=(255, 255, 255))
    W.save(path)


def sheets(doubts=None):
    REVIEW.mkdir(parents=True, exist_ok=True)
    for p in REVIEW.glob('*.png'):
        p.unlink()   # this folder is regenerated each prep
    rep = json.loads((OUT / 'report.json').read_text())
    tiles = sorted(rep.items(), key=lambda kv: (kv[1]['species'], kv[1]['form'], kv[0]))
    label = lambda s, r: f"{r['species']}-{r['form']} {r['name']}"
    def bucket(r):   # remapped Gen 9 species sit in reused slot numbers; custom designs get their own sheet
        return {'remapped': 'gen9-remapped', 'remapped_form': 'gen9-remapped', 'custom': 'custom'}.get(r.get('group'), f"gen{_gen(r['species'])}")
    for g in sorted({bucket(r) for _, r in tiles}):
        sub = [(s, r) for s, r in tiles if bucket(r) == g]
        for k in range(0, len(sub), 70):
            part = sub[k:k + 70]
            n = k // 70 + 1
            _sheet([(r['png'], label(s, r), r['changed_since_seen']) for s, r in part], REVIEW / f'{g}-{n}.png',
                   f'{g} part {n}: normal icons (yellow frame = changed since you last saw it)')
            _sheet([(r['shiny'], label(s, r), False) for s, r in part], REVIEW / f'{g}-{n}-shiny.png', f'{g} part {n}: shiny icons')
    ch = [(s, r) for s, r in tiles if r['changed_since_seen']]
    for k in range(0, len(ch), 35):   # pairs: what you saw | now
        part = ch[k:k + 35]
        items = []
        for s, r in part:
            seen = Path(MAIN_WORK / 'png-r4' / f'{s}_0.png') if r['batch'] == 'main' else C03_WORK / 'png-sheet03c' / f'{s}_0.png'
            items += [(seen, label(s, r) + ' (before)', False), (r['png'], label(s, r) + ' (now)', True)]
        _sheet(items, REVIEW / f'changed-{k // 35 + 1:02d}.png', 'Changed since you last saw it: before | now (pairs)')
    doubts = doubts or json.loads((OUT / 'doubts.json').read_text())
    _sheet([(rep[s]['png'], label(s, rep[s]) + ': ' + why, True) for s, why in doubts.items()], REVIEW / 'look-closely.png',
           "Please look closely (Claude's own doubts; reasons in look-closely.txt)", cols=6)
    (REVIEW / 'look-closely.txt').write_text('\n'.join(f"{rep[s]['species']}-{rep[s]['form']} {rep[s]['name']} ({s}): {why}" for s, why in doubts.items()) + '\n', encoding='utf-8')


if __name__ == '__main__':
    {'measure': measure, 'report': report, 'sheets': sheets}[sys.argv[1]]()
