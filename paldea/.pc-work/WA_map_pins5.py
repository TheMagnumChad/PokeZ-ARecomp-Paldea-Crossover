"""WA map pins pass 5: SV's own Pokemon Center pin on Paldea, Violet's Asado Titan under its edition id, and Z-A's
pin-collision rule applied in the close mock-up. Builds private/wa-map-pins-06 from -05 (files copied, not edited).

Collision rule (for XG/VX renderer; from Z-A's stock map frame za-map-observation-04 frame_02300 and SV's layouts):
  1. pins are never moved off their real place;
  2. draw order bottom -> top: place pins (Center, fly, tower) < raid dens < objective pins (gym, Team Star, Titan)
     < player marker; on the Z-A frame the player marker sits over the Pokemon Center pin, pins simply overlap;
  3. a label is hidden when its text box is covered by any pin drawn above it, or by a label of a higher-priority pin;
  4. the number tab belongs to the objective pin and is drawn with it (never under a place pin).
  python -B WA_map_pins5.py   -> private/wa-map-pins-06, temp/wa/pins4/mockup-paldea-close-2.png
"""
import json, shutil, sys
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_map_pins3 as P3
import WA_map_pins4 as P4

SRC = P4.LAYER
LAYER = SRC.with_name('wa-map-pins-06')
PRIO = {'objective': 3, 'raid': 2}


def build():
    if LAYER.exists():
        return json.loads((LAYER / 'manifest.json').read_text(encoding='utf-8'))['icons']
    tmp = LAYER.with_name(LAYER.name + '.tmp')
    shutil.copytree(SRC, tmp)
    man = json.loads((tmp / 'manifest.json').read_text(encoding='utf-8'))
    icons = man['icons']

    def save(key, im, **meta):
        f = f'png/{key}.png'
        im.save(tmp / f)
        icons[key] = {'file': f, 'sha256': sha256((tmp / f).read_bytes()).hexdigest(), 'size': list(im.size), **meta}

    (tmp / 'png' / 'facility.center.sv.png').unlink()
    save('facility.center', P3.za_wrap(P3.tex('ymap_main_icon_center_01^u'), 60), source=['ymap_main_icon_center_01^u'],
         note="SV's own Center pin (red rounded square, Poke Ball, blue wing) for Paldea; Z-A's round Center stays Lumiose-only. "
              "SV's map art also has a small red Center square painted at each Center (ymap_ter_small tiles, SV's own art, "
              "not added by the composition); SV draws its pin over it, so keep both exactly as SV does.")
    row = next(r for r in P4.xg_rows() if r['icon_id'] == 'objective.nusi_jimen')
    save('objective.nusi_jimen.iron_treads', P3.za_objective('chara_n_jimen_s_00', P3.RING['legends'], int(row['badge'])),
         source=['chara_n_jimen_s_00 (Violet: Iron Treads)'], badge=row['badge'], edition='violet')
    icons['objective.nusi_jimen.great_tusk'] = {'file': None, 'edition': 'scarlet',
        'why': 'Scarlet copy not on this PC; the install step builds it from the player Scarlet chara_n_jimen_s_00 the same way'}
    add_anchors(icons)
    man['layer'] = LAYER.name
    man['collision_rule'] = __doc__.split('Collision rule')[1].split('python -B')[0].strip()
    (tmp / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    tmp.rename(LAYER)
    return icons


def add_anchors(icons):
    """Anchor = canvas pixel that sits on the map point: disc centre (40,56) on the 104x96 objective canvas, centre else."""
    for v in icons.values():
        if v.get('file') and 'size' in v:
            v['anchor'] = [40, 56] if v['size'] == [104, 96] else [v['size'][0] // 2, v['size'][1] // 2]


def close_mock(icons):
    art = Image.open(P3.T / 'paldea_small.png').convert('RGBA')
    S = art.width
    box = (int(0.30 * S), int(0.27 * S), int(0.60 * S), int(0.27 * S) + int(0.30 * S * 1080 / 1920))
    k = 1920 / (box[2] - box[0])
    scr = art.crop(box).resize((1920, 1080), Image.Resampling.LANCZOS)
    to = lambda uv: (((P4.ART_X[0] * uv[0] + P4.ART_X[1]) * S - box[0]) * k, ((P4.ART_Y[0] * uv[1] + P4.ART_Y[1]) * S - box[1]) * k)
    items = []
    for r in P4.xg_rows():
        x, y = to(r['uv'])
        if not (40 < x < 1880 and 120 < y < 1040):
            continue
        iid = r['icon_id']
        if iid == 'objective.nusi_jimen':
            iid = 'objective.nusi_jimen.iron_treads'
        f = icons.get(iid, {}).get('file')
        if not f:
            continue
        key = r['icon_id'].partition('.')[2]
        name = P4.NAMES.get(key) or (None if r['name'].startswith(('DAN_', 'PLACENAME', 'PC_')) or iid == 'facility.center' else r['name'])
        items.append((PRIO.get(iid.split('.')[0], 1), x, y, Image.open(LAYER / f).convert('RGBA'), name, icons[iid]['anchor']))
    for (fx, fy), key in (((0.30, 0.55), 'raid.crystal.koori.standard'), ((0.70, 0.20), 'raid.crystal.dragon.dark'), ((0.80, 0.40), 'raid.crystal.denki.hard')):
        items.append((2, fx * 1920, fy * 1080, Image.open(LAYER / icons[key]['file']).convert('RGBA'), 'sample den', [40, 40]))
    items.sort(key=lambda t: t[0])
    boxes = []                                  # (prio, box) of every drawn pin
    for prio, x, y, im, _, (ax, ay) in items:
        boxes.append((prio, (x - 30, y - 30, x + 30, y + 30)))
        if im.width > 90:                      # number tab of an objective pin
            boxes.append((prio, (x + 26, y - 50, x + 62, y - 24)))
        scr.alpha_composite(im, (int(x - ax), int(y - ay)))
    d = ImageDraw.Draw(scr)
    hit = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    shown, hidden = [], []
    for prio, x, y, im, name, _ in sorted(items, key=lambda t: -t[0]):     # higher-priority labels claim space first
        if not name:
            continue
        size = 20 if name == 'sample den' else 26
        w = d.textlength(name, font=P3.font(size))
        lb = (x + 36, y - size * 0.6, x + 36 + w, y + size * 0.6)
        own = (x - 30, y - 30, x + 30, y + 30)
        covered = any(hit(lb, b) and p >= prio and not hit(b, own) for p, b in boxes) or any(hit(lb, s) for s in shown)
        (hidden if covered else shown).append(lb if not covered else name)
        if not covered:
            P3.label(d, (x + 36, y), name, size)
    hdr = Image.open(P3.FRAME).convert('RGBA').crop((0, 0, 2880, 118)).resize((1920, 79), Image.Resampling.LANCZOS)
    scr.alpha_composite(hdr, (0, 0))
    P3.side_by_side([Image.open(P3.PHOTOS[1])], scr, P4.T4 / 'mockup-paldea-close-2.png')
    return [n for n in hidden]


if __name__ == '__main__':
    ic = build()
    if 'anchor' not in ic['facility.center']:       # -06 staged before anchors were recorded: add them to its manifest
        m = json.loads((LAYER / 'manifest.json').read_text(encoding='utf-8'))
        add_anchors(m['icons'])
        (LAYER / 'manifest.json').write_text(json.dumps(m, indent=1), encoding='utf-8')
        ic = m['icons']
    print('hidden labels:', close_mock(ic))
