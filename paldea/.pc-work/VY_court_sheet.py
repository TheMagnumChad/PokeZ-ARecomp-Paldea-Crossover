"""VY: side-by-side sheet SV court_alb (1024, bilinear-upscaled as the GPU samples it) vs vy29 (the 4096 file as built,
decoded from vy29-court): whole court + 3 zooms (centre circle edge, a straight line, a corner) + per-colour check.
Usage: VY_court_sheet.py OUT.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw
import VY_court as C
T = C.T
sv, _ = T.decode((C.SRC / C.REL).read_bytes()); sv = np.asarray(sv)[..., :3]
v29, _ = T.decode(open('D:/Games/Paldea/pc-agent-20261114/private/vy29-court/romfs/' + C.REL, 'rb').read()); v29 = np.asarray(v29)[..., :3]
W = 1024
rows = [(Image.fromarray(sv).resize((W, W), Image.BILINEAR), Image.fromarray(v29).resize((W, W), Image.LANCZOS), 'whole court')]
for (y, x, lab) in ((1880, 1440, 'centre circle edge'), (2000, 400, 'line'), (100, 400, 'corner')):
    a = Image.fromarray(sv[y // 4:y // 4 + 64, x // 4:x // 4 + 64]).resize((W, W), Image.BILINEAR)
    b = Image.fromarray(v29[y:y + 256, x:x + 256]).resize((W, W), Image.NEAREST)
    rows.append((a, b, f'zoom {lab} (x{x} y{y} of 4096)'))
sheet = Image.new('RGB', (2 * W + 30, len(rows) * (W + 40)), (255, 255, 255)); d = ImageDraw.Draw(sheet)
for i, (a, b, lab) in enumerate(rows):
    y = i * (W + 40)
    d.text((10, y + 10), f'SV 1024 (left)  |  vy29 4096 (right): {lab}', fill=(0, 0, 0))
    sheet.paste(a, (0, y + 35)); sheet.paste(b, (W + 30, y + 35))
sheet.save(sys.argv[1])
small = np.asarray(Image.fromarray(v29).resize((1024, 1024), Image.BOX)).astype(int)
pal = {tuple(c) for c in sv.reshape(-1, 3)[::97]}
print('mean abs diff vy29 box-downscaled vs SV per channel', np.abs(small - sv.astype(int)).mean((0, 1)).round(2),
      '| SV texels within 4 of a vy29 texel at same spot', round(float((np.abs(small - sv.astype(int)).max(-1) <= 4).mean()), 3))
