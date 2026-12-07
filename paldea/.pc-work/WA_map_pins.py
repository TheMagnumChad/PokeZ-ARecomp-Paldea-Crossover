"""WA: six original map-pin glyphs (Gym, Titan, Team Star, raid den, Academy, cave) in stock Z-A's map-pin style.

Style measured from stock Z-A hud_minimap_top_00_eng.arc (map_icon_*_color_01_q, map_icon_center_color_00_q):
80x80 RGBA, 60 px disc centred (10..69), navy fill (54,54,76), ~3 px light grey-green rim, soft drop shadow down-right,
flat white glyph about 36 px. Glyphs are drawn here from primitives (no SV or other game art).
One master per class; focus/disabled states come from the existing UI treatment (request-wa-pin-icons.md).
  python -B WA_map_pins.py          masters -> private/map-pins-wa-01 (new dir, unmounted) + temp/wa/pins/sheet-pins.png
"""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 4                      # supersampling
N = 80
FILL, RIM, GLYPH = (54, 54, 76, 255), (214, 220, 208, 255), (255, 255, 255, 255)
OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/map-pins-wa-01')
STOCK = Path('D:/Games/Paldea/temp/wa/pins/stock')
SHEET = Path('D:/Games/Paldea/temp/wa/pins/sheet-pins.png')


def P(*xy):                 # design units (0..80) -> supersampled pixels
    return [v * SS for v in xy]


def gym(d):                 # columned hall: pediment, three columns, base
    d.polygon(P(22, 33, 40, 21, 58, 33), fill=GLYPH)
    d.rectangle(P(22, 35, 58, 38), fill=GLYPH)
    for x in (25, 37, 49):
        d.rectangle(P(x, 40, x + 6, 53), fill=GLYPH)
    d.rectangle(P(20, 55, 60, 59), fill=GLYPH)


def titan(d):               # big paw print: pad + four toes
    d.ellipse(P(27, 38, 53, 59), fill=GLYPH)
    for cx, cy in ((24, 32), (33, 24), (47, 24), (56, 32)):
        d.ellipse(P(cx - 5, cy - 6, cx + 5, cy + 6), fill=GLYPH)


def star_pts(cx, cy, ro, ri, n=5, rot=-90):
    a = np.radians(rot + np.arange(2 * n) * 180 / n)
    r = np.where(np.arange(2 * n) % 2 == 0, ro, ri)
    return [(float(cx + r_ * np.cos(t)) * SS, float(cy + r_ * np.sin(t)) * SS) for r_, t in zip(r, a)]


def team_star(d):           # bold star with a slanted speed bar under it (generic, not the SV squad emblem)
    d.polygon(star_pts(40, 39, 18, 8), fill=GLYPH)
    d.polygon(P(23, 56, 57, 56, 54, 60, 20, 60), fill=GLYPH)


def raid_den(d):            # crystal cluster: tall hexagonal shard flanked by two short ones
    d.polygon(P(36, 30, 40, 20, 44, 30, 44, 56, 36, 56), fill=GLYPH)
    d.polygon(P(26, 42, 29, 35, 32, 42, 32, 56, 26, 56), fill=GLYPH)
    d.polygon(P(48, 40, 51, 33, 54, 40, 54, 56, 48, 56), fill=GLYPH)
    d.rectangle(P(22, 57, 58, 60), fill=GLYPH)


def academy(d):             # mortarboard cap with tassel
    d.polygon(P(18, 32, 40, 23, 62, 32, 40, 41), fill=GLYPH)
    d.polygon(P(28, 38, 40, 43, 52, 38, 52, 50, 40, 55, 28, 50), fill=GLYPH)
    d.line(P(58, 33, 58, 46), fill=GLYPH, width=2 * SS)
    d.ellipse(P(55, 45, 61, 51), fill=GLYPH)


def cave(d):                # rock outcrop with an arched opening (opening cut back to the disc colour)
    d.polygon(P(17, 58, 25, 36, 34, 28, 45, 25, 55, 33, 63, 58), fill=GLYPH)
    d.rectangle(P(31, 46, 49, 58), fill=FILL)
    d.ellipse(P(31, 37, 49, 55), fill=FILL)


GLYPHS = {'gym': gym, 'titan': titan, 'team_star': team_star, 'raid_den': raid_den, 'academy': academy, 'cave': cave}


def master(fn):
    big = Image.new('RGBA', (N * SS, N * SS), (0, 0, 0, 0))
    sh = Image.new('L', big.size, 0)
    ImageDraw.Draw(sh).ellipse(P(12, 12, 72, 72), fill=90)       # drop shadow, offset down-right like stock
    sh = sh.filter(ImageFilter.GaussianBlur(2 * SS))
    big.paste((0, 0, 8, 255), (0, 0), sh)
    d = ImageDraw.Draw(big)
    d.ellipse(P(10, 10, 69, 69), fill=RIM)
    d.ellipse(P(13, 13, 66, 66), fill=FILL)
    fn(d)
    return big.resize((N, N), Image.Resampling.LANCZOS)


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    tmp = OUT.with_name(OUT.name + '.tmp')
    tmp.mkdir(parents=True)
    files = {}
    ims = {}
    for name, fn in GLYPHS.items():
        im = master(fn)
        a = np.asarray(im)
        assert im.size == (80, 80) and a[..., 3][:4].max() == 0 and a[..., 3][-4:].max() < 40   # clear edge for the outline
        p = tmp / f'map_pin_{name}_00.png'
        im.save(p)
        files[p.name] = sha256(p.read_bytes()).hexdigest()
        ims[name] = im
    (tmp / 'manifest.json').write_text(json.dumps({'layer': OUT.name, 'mounted': False, 'size': [80, 80], 'review_slot': [60, 60],
                                                   'style_ref': 'stock Z-A map_icon_*_color_01_q / center_color_00_q',
                                                   'states': 'one master per class; focus/disabled from the existing UI treatment',
                                                   'files': files}, indent=1))
    tmp.rename(OUT)
    # review sheet: stock pins and new glyphs, at 80 px masters and in the 60x60 review slot, on a map-green ground
    stock = ['map_icon_center_color_00_q', 'map_icon_building_color_01_q', 'map_icon_cafe_color_01_q', 'map_icon_center_color_01_q']
    cells = [(f'stock {s[9:-2]}', Image.open(STOCK / f'{s}.png').convert('RGBA')) for s in stock] + [(n, im) for n, im in ims.items()]
    W = Image.new('RGB', (len(cells) * 100 + 10, 250), (120, 150, 120))
    d = ImageDraw.Draw(W)
    for i, (n, im) in enumerate(cells):
        x = 10 + i * 100
        W.paste(im, (x, 10), im)
        sm = im.resize((60, 60), Image.Resampling.LANCZOS)
        W.paste(sm, (x + 10, 110), sm)
        d.text((x, 180), n[:16], fill=(0, 0, 0))
    d.text((10, 220), 'row 1: 80x80 masters | row 2: 60x60 review slot | left 4: stock Z-A pins for reference', fill=(0, 0, 0))
    W.save(SHEET)
    print(json.dumps({'layer': str(OUT), 'files': len(files), 'sheet': str(SHEET)}))


if __name__ == '__main__':
    main()
