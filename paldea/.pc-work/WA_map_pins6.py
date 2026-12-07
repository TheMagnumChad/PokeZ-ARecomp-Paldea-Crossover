"""WA map pins pass 6: raid den states exactly as SV's ymap_main_raid_00 (layout + ptn_icon/keep animations, read with
WA_svmap_layout.py and WA_bflan.py).

ptn_icon frames (pane visibility):  0 normal  = base star + type gem (P_icon_00)
                                    1 black   = raid_18 crystal + white symbol + N_hard_kiwami_01 (behind) + N_hard_kiwami_00
                                                (in front, child of the symbol pane) + N_hard_kiwami_02 flares
                                    2 event   = base star + gem + N_hard_normal_00 + N_haishin_00 (distribution/event den)
                                    3 black, no flares
So the pink glow (N_hard_normal_00) is the EVENT den, not a difficulty; pass 4's "hard" files are renamed "event".
Black glow: 3 x raid_02^s (quarter, mirrored) per stack, colour d453ff, stack 01 = 40u x1.9 = 76u behind the crystal,
stack 00 = 40u x1.9 x1.2 x0.7 = 64u over it; keep.bflan cross-fades the three layers (vertex alpha 0..128, out of phase,
40 frames) so about two layers are lit at any time -> baked here as 2 x 128/255 per stack; noise scroll not baked.
Flares (N_hard_kiwami_02): raid_eff_01^t 20u, colour b1dbff, at (-10.1,16), (-11.8,-14.3), (18.5,-0.8), alpha peak 128.
  python -B WA_map_pins6.py -> private/wa-map-pins-07, temp/wa/pins4/raid-compare-2.png
"""
import json, shutil, sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_map_pins3 as P3
import WA_map_pins4 as P4
import WA_map_pins5 as P5

SRC, LAYER = P5.LAYER, P5.LAYER.with_name('wa-map-pins-07')
PURPLE, FLARE = (212, 83, 255), (177, 219, 255)
# SV adds the glow (additive blend, material flags 0x446a) onto the light map art; a PNG pin is alpha-blended, so the glow
# colour is baked as purple added onto the map's typical light-blue ground (126,168,196) at the lit alpha: pale pink-white.
ADD_ON = tuple(min(255, round(b + c * 0.5)) for b, c in zip((126, 168, 196), PURPLE))


def glow(units, unit, rgb, alpha):
    g = P3.mirror4(P3.tex('ymap_main_icon_raid_02^s')).resize((round(units * unit),) * 2, Image.Resampling.LANCZOS)
    a = np.asarray(g)[..., 3].astype(np.float32) * alpha
    return Image.fromarray(np.dstack([np.full(a.shape, c, np.uint8) for c in rgb] + [np.clip(a, 0, 255).astype(np.uint8)]), 'RGBA')


def black_den(type_name, unit=0.95):
    can = Image.new('RGBA', (round(120 * unit),) * 2, (0, 0, 0, 0))
    c = can.width / 2
    put = lambda im, dx=0, dy=0: can.alpha_composite(im, (round(c + dx * unit - im.width / 2), round(c - dy * unit - im.height / 2)))
    for _ in range(2):                                   # stack 01, behind: two of its three layers lit
        put(glow(76, unit, ADD_ON, 128 / 255 * 1.6))
    put(P3.tex('ymap_main_icon_raid_18^q').resize((round(48 * unit),) * 2, Image.Resampling.LANCZOS))
    i = P3.TYPES.index(type_name)
    put(P3.tint(P3.tex(f'grptxt_icon_type_{i:02d}_{type_name}_00^s').resize((round(48 * .7 * unit),) * 2, Image.Resampling.LANCZOS), (255, 255, 255)))
    # stack 00 (in front) is additive purple over the dark crystal: on the photo it only lifts the crystal's rim, so it is
    # baked as a faint purple lift; the N_hard_kiwami_02 flares are 2-frame sparkles (alpha 0-128 flicker), not baked.
    put(glow(64, unit, PURPLE, 0.18))
    return can


def build():
    if LAYER.exists():
        return json.loads((LAYER / 'manifest.json').read_text(encoding='utf-8'))['icons']
    tmp = LAYER.with_name(LAYER.name + '.tmp')
    shutil.copytree(SRC, tmp)
    man = json.loads((tmp / 'manifest.json').read_text(encoding='utf-8'))
    ic = man['icons']
    for t in P3.TYPES:
        old = ic.pop(f'raid.crystal.{t}.hard')
        (tmp / old['file']).rename(tmp / f'png/raid.crystal.{t}.event.png')
        ic[f'raid.crystal.{t}.event'] = dict(old, file=f'png/raid.crystal.{t}.event.png',
                                            source=['N_hard_normal_00 + N_haishin_00: event/distribution den (ptn_icon frame 2)'])
        im = black_den(t)
        f = f'png/raid.crystal.{t}.dark.png'
        im.save(tmp / f)
        ic[f'raid.crystal.{t}.dark'] = {'file': f, 'sha256': sha256((tmp / f).read_bytes()).hexdigest(), 'size': list(im.size),
                                        'anchor': [im.width // 2, im.height // 2],
                                        'source': ['ymap_main_icon_raid_18^q', 'type symbol x0.7', 'N_hard_kiwami_01/00 glow d453ff', 'N_hard_kiwami_02 flares b1dbff']}
    ic['raid.crystal']['variants'] = 'raid.crystal.<tera_type>.<standard|dark|event>'
    ic['raid.crystal'].pop('hard', None)
    ic['raid.crystal']['event'] = 'distribution/event den: pink/rainbow glow N_hard_normal_00 (animated colour), not a difficulty'
    man['layer'] = LAYER.name
    (tmp / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    tmp.rename(LAYER)
    return ic


def compare():
    photo = Image.open(P3.PHOTOS[1]).convert('RGBA')
    W = Image.new('RGBA', (1180, 420), (40, 40, 48, 255))
    d = ImageDraw.Draw(W)
    x = 10
    for b in ((963, 597, 1033, 667), (520, 510, 590, 580)):   # black den at the close photo's right edge; dark ghost (normal) den
        W.alpha_composite(photo.crop(b).resize((180, 180), Image.Resampling.LANCZOS), (x, 10)); d.text((x, 195), f'photo {b[:2]}', fill=(255, 255, 255)); x += 190
    for t in ('dragon', 'ghost', 'fairy' if 'fairy' in P3.TYPES else 'yousei'):
        bg = Image.new('RGBA', (180, 180), (126, 168, 196, 255))
        im = black_den(t, unit=1.9)
        bg.alpha_composite(im, ((180 - im.width) // 2, (180 - im.height) // 2))
        W.alpha_composite(bg, (x, 10)); d.text((x, 195), f'{t} dark (layout values)', fill=(255, 255, 255)); x += 190
    x = 10
    for t in ('dragon', 'ghost', 'yousei'):
        im = Image.open(LAYER / f'png/raid.crystal.{t}.dark.png').convert('RGBA')
        bg = Image.new('RGBA', (130, 130), (126, 168, 196, 255)); bg.alpha_composite(im, ((130 - im.width) // 2, (130 - im.height) // 2))
        W.alpha_composite(bg, (x, 230)); x += 140
    im = Image.open(LAYER / 'png/raid.crystal.esper.event.png').convert('RGBA')
    bg = Image.new('RGBA', (130, 130), (126, 168, 196, 255)); bg.alpha_composite(im, ((130 - im.width) // 2, (130 - im.height) // 2))
    W.alpha_composite(bg, (x, 230)); d.text((x, 365), 'event den', fill=(255, 255, 255))
    W.save(P4.T4 / 'raid-compare-2.png')


if __name__ == '__main__':
    build(); compare(); print('ok')
