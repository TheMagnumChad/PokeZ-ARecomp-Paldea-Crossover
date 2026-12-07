"""WA map pins pass 12: mock-ups on WJ's corrected art (twin of pass 9/10 scenes; pass 9/10 untouched).
close-5:    paldea_small_v2.png (3600 px), x = 300 + 3000u, y = 300 + 3000v; area names (SV + Compass, in-zoom rows); all pins.
overview-5: paldea_far_v1.png (SV ymap_panorama_00^q, towers + Academy painted in), x = 48.2 + 802.5u, y = 128.2 + 802.5v
            (WJ fit, about +-5 px), drawn over navy (26,48,80); objectives only.
Both: Z-A header rebuilt from map_top_00 (WA_map_pins10.header), Z-A stock Center pin, no number tabs, pins from wa-map-pins-10;
dark dens drawn with the real additive glow over the map pixels underneath (WA_map_pins11, pulse low frame).
   python -B WA_map_pins12.py  -> temp/wa/pins4/mockup-paldea-close-5.png, mockup-paldea-overview-5.png
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_map_pins3 as P3
import WA_map_pins4 as P4
import WA_map_pins7 as P7
import WA_map_pins9 as P9
import WA_map_pins10 as P10
import WA_map_pins11 as P11
import WA_area_labels as AL

LAYER = P11.LAYER
V2, FAR = P3.T / 'paldea_small_v2.png', P3.T / 'paldea_far_v1.png'
NAVY_BG = (26, 48, 80, 255)
UNIT = 0.95                      # pin px per layout unit at 1080p (same as the layer PNGs)


def items_for(to, icons, ok):
    stock = Image.open(P9.STOCK_CENTER).convert('RGBA')
    out = []
    for r in P4.xg_rows():
        if r['region'] != 'paldea':
            continue
        x, y = to(*r['uv'])
        if not ok(x, y):
            continue
        iid = 'objective.nusi_jimen.iron_treads' if r['icon_id'] == 'objective.nusi_jimen' else r['icon_id']
        if iid == 'facility.center':
            out.append((0, x, y, stock, (stock.width // 2, stock.height // 2), iid)); continue
        e = icons.get(iid, {})
        if e.get('file'):
            out.append((P7.ORDER.get(iid.split('.')[0], 0), x, y, Image.open(LAYER / e['file']).convert('RGBA'), e['anchor'], iid))
    return out


def dark_live(scr, x, y, type_name, px=6):
    """Additive SV glow over the actual map pixels (what the host draws), pulse-low frame."""
    s = round(120 * UNIT); x0, y0 = round(x - s / 2), round(y - s / 2)
    bg = scr.convert('RGB').crop((x0, y0, x0 + s, y0 + s)).resize((round(120 * px),) * 2, Image.Resampling.BICUBIC)
    sim = P11.black_den(type_name, P11.LOW, np.asarray(bg).astype(np.float32), px)
    scr.paste(Image.fromarray(np.clip(sim, 0, 255).astype(np.uint8)).resize((s, s), Image.Resampling.LANCZOS), (x0, y0))


def paste(scr, items):
    for o, x, y, im, (ax, ay), iid in sorted(items, key=lambda t: t[0]):
        if iid.startswith('raid.') and iid.endswith('.dark'):
            dark_live(scr, x, y, iid.split('.')[2])
        else:
            scr.alpha_composite(im, (int(x - ax), int(y - ay)))


def close(icons):
    art = Image.open(V2).convert('RGBA')
    # same framing as close-4 (u 0.39..0.78 of the island), in v2 pixels
    u0, v0, uw = 0.39, 0.0516, 0.39
    box = (300 + 3000 * u0, 300 + 3000 * v0); box = (round(box[0]), round(box[1]), round(box[0] + 3000 * uw), round(box[1] + 3000 * uw * 1080 / 1920))
    k = 1920 / (box[2] - box[0])
    scr = art.crop(box).resize((1920, 1080), Image.Resampling.LANCZOS)
    to = lambda u, v: ((300 + 3000 * u - box[0]) * k, (300 + 3000 * v - box[1]) * k)
    d = ImageDraw.Draw(scr)
    for r in AL.build()[0]:
        x, y = to(r['x'] / 5000, 1 - r['z'] / 5000)
        if r['zoom'][2] and r['text'] and 30 < x < 1890 and 90 < y < 1060:
            P7.area_text(d, (x, y), r['text'], 22 if r['id'].endswith('_rec') else 30)
    items = items_for(to, icons, lambda x, y: 40 < x < 1880 and 100 < y < 1040)
    for (fx, fy), key in (((0.30, 0.55), 'raid.crystal.koori.standard'), ((0.70, 0.20), 'raid.crystal.dragon.dark'), ((0.86, 0.33), 'raid.crystal.esper.event')):
        e = icons[key]
        items.append((1, fx * 1920, fy * 1080, Image.open(LAYER / e['file']).convert('RGBA'), e['anchor'], key))
    paste(scr, items); P10.header(scr)
    P3.side_by_side([Image.open(P3.PHOTOS[1])], scr, P4.T4 / 'mockup-paldea-close-5.png')
    return box


def overview(icons):
    art = Image.open(FAR).convert('RGBA')
    H = 1080 - 90; k = H / art.height; W = round(art.width * k)
    ox = (1920 - W) // 2
    scr = Image.new('RGBA', (1920, 1080), NAVY_BG)
    scr.alpha_composite(art.resize((W, H), Image.Resampling.LANCZOS), (ox, 85))
    to = lambda u, v: (ox + (48.2 + 802.5 * u) * k, 85 + (128.2 + 802.5 * v) * k)
    paste(scr, [t for t in items_for(to, icons, lambda x, y: True) if t[0] == 2])     # far zoom: the objectives
    P10.header(scr)
    P3.side_by_side([Image.open(P3.PHOTOS[0])], scr, P4.T4 / 'mockup-paldea-overview-5.png')


if __name__ == '__main__':
    ic = json.loads((LAYER / 'manifest.json').read_text(encoding='utf-8'))['icons']
    print('close box', close(ic)); overview(ic); print('ok')
