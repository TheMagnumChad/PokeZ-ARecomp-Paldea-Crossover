"""XR: size-outlier check for W12 ports. For the N ports whose mesh top / dex height is furthest from 1, list each
sub-mesh's max Y and the 99.5th-percentile vertex Y, flag effect/stray parts, and draw a side-view vertex plot sheet
(PIL scatter: X-Y of every vertex, a red line at the max-Y, green at the robust top) for checking by eye.
Read-only. Usage: XR_mesh_outliers.py [N]  -> D:/Games/Paldea/temp/XR-mesh-outliers.json/.png"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
from za_trinity import read_meshes  # noqa: E402
S = 'D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data/'
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
ports = json.load(open('D:/Games/Paldea/temp/XR-size.json'))['ports']
rank = sorted(ports.items(), key=lambda kv: -abs(math.log(kv[1]['rest_top_m'] / (kv[1]['height_cm'] / 100))))[:N]
out, tiles = {}, []
for g, p in rank:
    sms = read_meshes(S + g[:6] + '/' + g + '/' + g + '.trmsh')
    allv = np.concatenate([sm.attrs['POSITION'][:, :3] for sm in sms])
    per = sorted(((float(sm.attrs['POSITION'][:, 1].max()), sm.name) for sm in sms), reverse=True)
    robust = float(np.percentile(allv[:, 1], 99.5))
    body = [n for _, n in per if not any(k in n.lower() for k in ('eff', 'shadow', 'aura', 'fire', 'smoke', 'beam'))]
    top_body = max(float(sm.attrs['POSITION'][:, 1].max()) for sm in sms if sm.name in body) if body else per[0][0]
    out[g] = {'name': p['name'], 'dex_m': p['height_cm'] / 100, 'mesh_top': round(per[0][0], 3), 'robust_top': round(robust, 3),
              'body_top': round(top_body, 3), 'top_parts': per[:3], 'k_sv': round(per[0][0] / (p['height_cm'] / 100), 2)}
    W = 220
    im = Image.new('RGB', (W, W + 14), 'white')
    d = ImageDraw.Draw(im)
    span = max(np.ptp(allv[:, 0]), np.ptp(allv[:, 1]), 1e-3)
    pts = allv[:: max(1, len(allv) // 4000)]
    x0, y0 = allv[:, 0].min(), allv[:, 1].min()
    for x, y in pts[:, :2]:
        px, py = 10 + (x - x0) / span * (W - 20), W - 10 - (y - y0) / span * (W - 20)
        d.point((px, py), fill=(60, 60, 60))
    for yy, col in ((per[0][0], 'red'), (robust, 'green'), (p['height_cm'] / 100, 'blue')):
        py = W - 10 - (yy - y0) / span * (W - 20)
        d.line([(0, py), (W, py)], fill=col)
    d.text((2, W), '%s k%.1f' % (p['name'][:14], out[g]['k_sv']), fill='black')
    tiles.append(im)
sheet = Image.new('RGB', (5 * 220, math.ceil(len(tiles) / 5) * 234), 'white')
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % 5) * 220, (i // 5) * 234))
sheet.save('D:/Games/Paldea/temp/XR-mesh-outliers.png')
json.dump(out, open('D:/Games/Paldea/temp/XR-mesh-outliers.json', 'w'), indent=1)
for g, r in out.items():
    print('%s %-12s dex %.2f top %.2f robust %.2f body %.2f k %.2f top part %s' % (g[2:6], r['name'], r['dex_m'], r['mesh_top'], r['robust_top'], r['body_top'], r['k_sv'], r['top_parts'][0][1][-28:]))
