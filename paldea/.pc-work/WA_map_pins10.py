"""WA mock-ups pass 10: Z-A map header rebuilt from Z-A's own map_top_00.bflyt + textures (ui/data/map/map_info_00_eng.arc),
composited over the Paldea art; nothing cut from the Lumiose capture any more. Layer unchanged (wa-map-pins-09).
Header (1080p): N_header_00 band 102u; P_header_00 colour 5b5b5b alpha 215, P_header_01 1a1a49 alpha 153, P_header_02 cyan
2fb3eb vertical gradient alpha 0 -> 0x4d x 204/255 (translucent, so the map shows through, as in Z-A). Visible height 79 px as
measured on Z-A's capture. Title: grptext_map_title_00^s shadow (black a=26, +10/+10), scanline 2fb3eb a=208, glow ^t lerp
2fb3eb -> white; map_title_line_00^q at x=63. Weather L_weather_00 at x=1722 scale 0.8 (cmn_weather_00^s); zoom L_zoom_00
at x=1853 (map_zoom_00: base 14x66 white a=0x2e, end icons, bar, R-stick key icon_key_stick_r_01^t at -38, line at -80).
The zone-completion counter (crown x 14, N_comp_00) is a Lumiose statistic and is left out.
  python -B WA_map_pins10.py -> temp/wa/pins4/mockup-paldea-overview-5.png, mockup-paldea-close-5.png
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WA_map_pins3 as P3
import WA_map_pins4 as P4
import WA_map_pins9 as P9

Z = Path('D:/Games/Paldea/temp/wa/pins4/zamap')
HB, CY = 79, 30            # visible header height, item centre line (1080p, from Z-A's capture)


def t(name):
    return Image.open(Z / f"{name.replace('^', '_')}.png").convert('RGBA')


def flat(size, rgb, a):
    return Image.new('RGBA', size, rgb + (round(a * 255),))


def lerp(im, black, white):
    a = np.asarray(im).astype(np.float32)
    k = a[..., :1] / 255
    rgb = np.array(black, np.float32) * (1 - k) + np.array(white, np.float32) * k
    return Image.fromarray(np.dstack([rgb, a[..., 3:]]).astype(np.uint8), 'RGBA')


def coverage(im, rgb, alpha=1.0):
    a = np.asarray(im)[..., 3].astype(np.float32) * alpha
    return Image.fromarray(np.dstack([np.full(a.shape, c, np.uint8) for c in rgb] + [a.astype(np.uint8)]), 'RGBA')


def header(scr):
    W = scr.width
    scr.alpha_composite(flat((W, HB), (0x5b,) * 3, 215 / 255))
    scr.alpha_composite(flat((W, HB), (0x1a, 0x1a, 0x49), 153 / 255))
    g = np.zeros((HB, W, 4), np.uint8); g[..., :3] = (0x2f, 0xb3, 0xeb)
    g[..., 3] = (np.linspace(0, 0x4d, HB)[:, None] * 204 / 255).astype(np.uint8)
    scr.alpha_composite(Image.fromarray(g, 'RGBA'))
    tx = 960 - 960 + 102 - 115 + 300    # title panes are left-origin: left edge at x=-13 (text 97..281 of 600 -> x 84..268)
    title = t('grptext_map_title_00^s')
    scr.alpha_composite(coverage(title, (0, 0, 0), 26 / 255), (tx - 300 + 10, CY - 66 + 10))
    scr.alpha_composite(coverage(t('grptext_map_title_scanline_00^s'), (0x2f, 0xb3, 0xeb), 208 / 255), (tx - 300, CY - 66))
    scr.alpha_composite(lerp(t('grptext_map_title_glow_00^t'), (0x2f, 0xb3, 0xeb), (255, 255, 255)), (tx - 300, CY - 66))
    ln = t('map_title_line_00^q'); scr.alpha_composite(ln, (63 - 45, CY - 57))
    w = t('cmn_weather_00^s').resize((61, 61), Image.Resampling.LANCZOS)
    scr.alpha_composite(coverage(w, (0, 0, 0), 18 / 255), (1722 - 30 + 4, CY - 30 + 4))
    scr.alpha_composite(coverage(w, (255, 255, 255)), (1722 - 30, CY - 30))
    zx = 1853
    scr.alpha_composite(flat((14, 66), (255, 255, 255), 0x2e / 255), (zx - 7, CY - 33))
    for dy, n in ((-26, 'map_zoom_icon_00^s'), (26, 'map_zoom_icon_01^s')):
        scr.alpha_composite(coverage(t(n), (255, 255, 255), 0.5), (zx - 5, CY + dy - 5))
    scr.alpha_composite(flat((10, 24), (255, 255, 255), 1.0), (zx - 5, CY - 12))
    k = t('icon_key_stick_r_01^t'); scr.alpha_composite(k, (zx - 38 - 18, CY - 16))
    scr.alpha_composite(flat((3, 28), (255, 255, 255), 31 / 255), (zx - 80, CY - 14))


if __name__ == '__main__':
    P9.header = header          # same scenes as pass 9, Z-A's own header instead of the Lumiose strip
    ic = __import__('json').loads((P9.LAYER / 'manifest.json').read_text(encoding='utf-8'))['icons']
    P9.P4.T4 = P4.T4
    import shutil
    P9.close(ic); P9.overview(ic)
    for a, b in (('close-4', 'close-5'), ('overview-4', 'overview-5')):
        shutil.move(P4.T4 / f'mockup-paldea-{a}.png', P4.T4 / f'mockup-paldea-{b}.png')
    print('ok')
