"""WA map pins pass 8 -> private/wa-map-pins-08 (from -07): black-den fallback PNG baked against the pale snow/sea ground
with a tighter rim; the host's target is additive drawing from the layout values stored in the manifest; one-line reasons
for ids with no art.   python -B WA_map_pins8.py  -> layer + temp/wa/pins4/raid-compare-3.png
"""
import json, shutil, sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_map_pins3 as P3
import WA_map_pins4 as P4
import WA_map_pins6 as P6

SRC, LAYER = P6.LAYER, P6.LAYER.with_name('wa-map-pins-08')
GROUND = (150, 196, 212)            # pale sea/snow tone of the port's Paldea art (sampled around Glaseado)
ADD = tuple(min(255, round(g + c * 0.5)) for g, c in zip(GROUND, P6.PURPLE))
GLOW_SPEC = {
    'blend': 'additive (material flags 0x446a); PNG is only the fallback baked over ground %s' % (GROUND,),
    'colour': 'd453ff', 'texture': 'ymap_main_icon_raid_02^s (quarter, mirrored via texture SRT 0.5/2.0) x ymap_main_icon_raid_noise_00+r (scrolling)',
    'stacks': [
        {'pane': 'N_hard_kiwami_01', 'layers': ['P_hard_09', 'P_hard_10', 'P_hard_11'], 'size_units': 76, 'order': 'behind crystal'},
        {'pane': 'N_hard_kiwami_00', 'layers': ['P_hard_03', 'P_hard_04', 'P_hard_05'], 'size_units': 64, 'order': 'over symbol'}],
    'alpha': 'vertex alpha 0->128->0 per layer, three layers out of phase over 40 frames (keep.bflan); ~2 layers lit at once',
    'noise_scale': 'FLTS 1.0 -> 0.6 (stack 01) / 1.0 -> 0.4 (stack 00) per cycle',
    'flares': {'pane': 'N_hard_kiwami_02', 'texture': 'ymap_main_icon_raid_eff_01^t', 'colour': 'b1dbff', 'size_units': 20,
               'at': [[-10.1, 16.0], [-11.8, -14.3], [18.5, -0.8]], 'alpha': 'flicker 0-128, scale 1.0->0.8'},
    'units': 'layout units; pin canvas 80 units = 80 px at 1080p (unit 0.95 in the PNGs)'}
NO_ART = {
    'facility.academy': 'SV has no Academy pin: the Academy is painted into the far-zoom map art ymap_panorama_00^q',
    'objective.nusi_jimen.great_tusk': 'Scarlet Titan picture: needs the player Scarlet copy (none here); install step builds it like iron_treads',
    'pin.cave': 'SV map has no cave icon (Blueberry SU2_SPOT11 has no SV map pin art)',
    'pin.charging_point': 'SV map has no icon for these 3 stakes/points (MOKKAN/TSURUGI/UTSUWA); none in any ymap archive',
    'pin.town': "SV's town icon ymap_main_icon_town_00^q is a 16 px black placeholder filled at run time; no art"}


def glow(units, unit, rgb, alpha, tight=1.8):
    g = P3.mirror4(P3.tex('ymap_main_icon_raid_02^s')).resize((round(units * unit),) * 2, Image.Resampling.LANCZOS)
    a = (np.asarray(g)[..., 3].astype(np.float32) / 255) ** tight * 255 * alpha
    return Image.fromarray(np.dstack([np.full(a.shape, c, np.uint8) for c in rgb] + [np.clip(a, 0, 255).astype(np.uint8)]), 'RGBA')


def black_den(type_name, unit=0.95):
    can = Image.new('RGBA', (round(120 * unit),) * 2, (0, 0, 0, 0))
    c = can.width / 2
    put = lambda im: can.alpha_composite(im, (round(c - im.width / 2), round(c - im.height / 2)))
    for _ in range(2):
        put(glow(76, unit, ADD, 128 / 255 * 1.6))
    put(P3.tex('ymap_main_icon_raid_18^q').resize((round(48 * unit),) * 2, Image.Resampling.LANCZOS))
    i = P3.TYPES.index(type_name)
    put(P3.tint(P3.tex(f'grptxt_icon_type_{i:02d}_{type_name}_00^s').resize((round(48 * .7 * unit),) * 2, Image.Resampling.LANCZOS), (255, 255, 255)))
    put(glow(64, unit, P6.PURPLE, 0.18))
    bb = can.getchannel('A').point(lambda v: 255 if v > 6 else 0).getbbox()
    return can


def build():
    if LAYER.exists():
        shutil.rmtree(LAYER)          # -08 is this pass's own fresh layer (not yet handed out)
    tmp = LAYER.with_name(LAYER.name + '.tmp')
    shutil.copytree(SRC, tmp)
    man = json.loads((tmp / 'manifest.json').read_text(encoding='utf-8'))
    ic = man['icons']
    for t in P3.TYPES:
        im = black_den(t)
        f = f'png/raid.crystal.{t}.dark.png'
        im.save(tmp / f)
        ic[f'raid.crystal.{t}.dark'].update(sha256=sha256((tmp / f).read_bytes()).hexdigest(), size=list(im.size),
                                            anchor=[im.width // 2, im.height // 2], fallback_png=True, draw_target='additive glow: see raid_glow')
    man['raid_glow'] = GLOW_SPEC
    for k, why in NO_ART.items():
        ic.setdefault(k, {'file': None})
        ic[k].update(file=None, why=why)
    man['no_art'] = NO_ART
    man['layer'] = LAYER.name
    (tmp / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    tmp.rename(LAYER)


def compare():
    photo = Image.open(P3.PHOTOS[1]).convert('RGBA')
    W = Image.new('RGBA', (780, 220), (40, 40, 48, 255))
    d = ImageDraw.Draw(W)
    W.alpha_composite(photo.crop((963, 597, 1033, 667)).resize((180, 180), Image.Resampling.LANCZOS), (10, 10))
    d.text((10, 196), 'photo black den', fill=(255, 255, 255))
    for j, (t, gnd) in enumerate((('hikou', GROUND), ('hikou', (178, 136, 98)), ('dragon', GROUND))):
        bg = Image.new('RGBA', (180, 180), gnd + (255,))
        im = black_den(t, unit=1.9)
        bg.alpha_composite(im, ((180 - im.width) // 2, (180 - im.height) // 2))
        W.alpha_composite(bg, (200 + j * 190, 10)); d.text((200 + j * 190, 196), f'{t} fallback on {"sea/snow" if gnd == GROUND else "land"}', fill=(255, 255, 255))
    W.save(P4.T4 / 'raid-compare-3.png')


if __name__ == '__main__':
    build(); compare(); print('ok')
