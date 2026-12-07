"""WA map pins pass 13: pass-12 scenes on WJ's v3 art (temp/wj/map/note-wa-v3.md). Pass 12 untouched.
close-6:    paldea_small_v3.png, x = 300 + 3000u, y = 600 + 3000v (SV's own core row order; fitted on 32/34 Center squares)
overview-6: paldea_far_v1.png, x = 51.7 + 794.0u, y = 123.7 + 813.1v (fitted on SV's own gym icon panes, rms 8 px)
Layering as SV: place pins draw over area names (the user's photo shows SV's Center pin over "Montenevera").
   python -B WA_map_pins13.py  -> temp/wa/pins4/mockup-paldea-close-6.png, mockup-paldea-overview-6.png
"""
import json, sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_map_pins3 as P3
import WA_map_pins4 as P4
import WA_map_pins7 as P7
import WA_map_pins10 as P10
import WA_map_pins12 as P12
import WA_area_labels as AL

V3 = P3.T / 'paldea_small_v3.png'
TX, TY = (300, 3000), (600, 3000)
FX, FY = (51.7, 794.0), (123.7, 813.1)


def close(icons):
    art = Image.open(V3).convert('RGBA')
    u0, v0, uw = 0.39, 0.0516, 0.39                     # same world framing as close-4/-5
    x0, y0 = TX[0] + TX[1] * u0, TY[0] + TY[1] * v0
    box = (round(x0), round(y0), round(x0 + TX[1] * uw), round(y0 + TX[1] * uw * 1080 / 1920))
    k = 1920 / (box[2] - box[0])
    scr = art.crop(box).resize((1920, 1080), Image.Resampling.LANCZOS)
    to = lambda u, v: ((TX[0] + TX[1] * u - box[0]) * k, (TY[0] + TY[1] * v - box[1]) * k)
    d = ImageDraw.Draw(scr)
    for r in AL.build()[0]:
        x, y = to(r['x'] / 5000, 1 - r['z'] / 5000)
        if r['zoom'][2] and r['text'] and 30 < x < 1890 and 90 < y < 1060:
            P7.area_text(d, (x, y), r['text'], 22 if r['id'].endswith('_rec') else 30)
    items = P12.items_for(to, icons, lambda x, y: 40 < x < 1880 and 100 < y < 1040)
    for (fx, fy), key in (((0.30, 0.55), 'raid.crystal.koori.standard'), ((0.70, 0.20), 'raid.crystal.dragon.dark'), ((0.86, 0.33), 'raid.crystal.esper.event')):
        e = icons[key]
        items.append((1, fx * 1920, fy * 1080, Image.open(P12.LAYER / e['file']).convert('RGBA'), e['anchor'], key))
    P12.paste(scr, items); P10.header(scr)
    P3.side_by_side([Image.open(P3.PHOTOS[1])], scr, P4.T4 / 'mockup-paldea-close-6.png')


def overview(icons):
    art = Image.open(P12.FAR).convert('RGBA')
    H = 1080 - 90; k = H / art.height; W = round(art.width * k); ox = (1920 - W) // 2
    scr = Image.new('RGBA', (1920, 1080), P12.NAVY_BG)
    scr.alpha_composite(art.resize((W, H), Image.Resampling.LANCZOS), (ox, 85))
    to = lambda u, v: (ox + (FX[0] + FX[1] * u) * k, 85 + (FY[0] + FY[1] * v) * k)
    P12.paste(scr, [t for t in P12.items_for(to, icons, lambda x, y: True) if t[0] == 2])
    P10.header(scr)
    P3.side_by_side([Image.open(P3.PHOTOS[0])], scr, P4.T4 / 'mockup-paldea-overview-6.png')


if __name__ == '__main__':
    ic = json.loads((P12.LAYER / 'manifest.json').read_text(encoding='utf-8'))['icons']
    close(ic); overview(ic); print('ok')
