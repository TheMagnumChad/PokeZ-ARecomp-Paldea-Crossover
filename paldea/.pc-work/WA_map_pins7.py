"""WA close-view mock-up pass 7: no pin names (SV draws none); only SV's area names at their own positions with Compass
applied (WA_area_labels.py), and the pin-on-pin draw order. Pins from private/wa-map-pins-07.
Area label frame: SV Field3DPos -> XG uv = (x / 5000, 1 - z / 5000) -> map art as in WA_map_pins4 (uv / 1.3 + (0, 0.23068)).
Zoom: this view is SV's "In" zoom; rows shown when IsDisplayInZoomIn. Labels sit in the map layer, under every pin.
  python -B WA_map_pins7.py  -> temp/wa/pins4/mockup-paldea-close-3.png
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_map_pins3 as P3
import WA_map_pins4 as P4
import WA_map_pins6 as P6
import WA_area_labels as AL

ORDER = {'facility': 0, 'travel': 0, 'pin': 0, 'raid': 1, 'objective': 2}


def area_text(d, xy, text, size):
    f = P3.font(size)
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            if dx or dy:
                d.text((xy[0] + dx, xy[1] + dy), text, fill=(40, 50, 60), font=f, anchor='mm')
    d.text(xy, text, fill=(255, 255, 255), font=f, anchor='mm')


def main():
    icons = json.loads((P6.LAYER / 'manifest.json').read_text(encoding='utf-8'))['icons']
    rows, _ = AL.build()
    art = Image.open(P3.T / 'paldea_small.png').convert('RGBA')
    S = art.width
    box = (int(0.30 * S), int(0.27 * S), int(0.60 * S), int(0.27 * S) + int(0.30 * S * 1080 / 1920))
    k = 1920 / (box[2] - box[0])
    scr = art.crop(box).resize((1920, 1080), Image.Resampling.LANCZOS)
    to = lambda u, v: (((P4.ART_X[0] * u + P4.ART_X[1]) * S - box[0]) * k, ((P4.ART_Y[0] * v + P4.ART_Y[1]) * S - box[1]) * k)
    d = ImageDraw.Draw(scr)
    for r in rows:
        if not r['zoom'][2] or not r['text']:
            continue
        x, y = to(r['x'] / 5000, 1 - r['z'] / 5000)
        if 30 < x < 1890 and 90 < y < 1060:
            area_text(d, (x, y), r['text'], 22 if r['id'].endswith('_rec') else 30)
    items = []
    for r in P4.xg_rows():
        x, y = to(*r['uv'])
        if not (40 < x < 1880 and 100 < y < 1040):
            continue
        iid = 'objective.nusi_jimen.iron_treads' if r['icon_id'] == 'objective.nusi_jimen' else r['icon_id']
        e = icons.get(iid, {})
        if e.get('file'):
            items.append((ORDER.get(iid.split('.')[0], 0), x, y, e))
    for (fx, fy), key in (((0.30, 0.55), 'raid.crystal.koori.standard'), ((0.70, 0.20), 'raid.crystal.dragon.dark'), ((0.86, 0.33), 'raid.crystal.esper.event')):
        items.append((1, fx * 1920, fy * 1080, icons[key]))
    for _, x, y, e in sorted(items, key=lambda t: t[0]):
        im = Image.open(P6.LAYER / e['file']).convert('RGBA')
        ax, ay = e['anchor']
        scr.alpha_composite(im, (int(x - ax), int(y - ay)))
    hdr = Image.open(P3.FRAME).convert('RGBA').crop((0, 0, 2880, 118)).resize((1920, 79), Image.Resampling.LANCZOS)
    scr.alpha_composite(hdr, (0, 0))
    P3.side_by_side([Image.open(P3.PHOTOS[1])], scr, P4.T4 / 'mockup-paldea-close-3.png')


if __name__ == '__main__':
    main(); print('ok')
