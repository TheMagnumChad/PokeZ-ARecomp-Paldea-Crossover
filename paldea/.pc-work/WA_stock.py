import sys, json
from pathlib import Path
sys.path.insert(0, r'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work')
from W12_env import TOOLKIT
sys.path.insert(0, str(TOOLKIT / 'source'))
import za_formats as zf
import numpy as np
Z = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/za-root/ik_pokemon/data')
OUT = Path('D:/Games/Paldea/temp/wa/stock')
picks = {int(a): b for a, b in (x.split(':') for x in sys.argv[1:])}
res = {}
for sp, label in picks.items():
    d = Z / f'pm{sp:04d}/pm{sp:04d}_00_00/icon'
    for v in (0, 1):
        f = d / f'pm{sp:04d}_00_00_00_{v}.bntx'
        if not f.exists(): print('missing', f); continue
        tex, = zf.Bntx(f.read_bytes()).textures
        img = tex.decode()
        img.save(OUT / f'{sp:04d}_{label}_{v}.png')
        a = np.asarray(img)[..., 3]
        ys, xs = np.nonzero(a > 16)
        if v == 0:
            rgb = np.asarray(img)[..., :3].astype(float).mean(2)
            m = a > 128
            # light direction: luminance centroid vs alpha centroid
            w = rgb * m
            cx, cy = xs.mean(), ys.mean()
            lx = (w.sum(0) * np.arange(a.shape[1])).sum() / w.sum() - (m.sum(0) * np.arange(a.shape[1])).sum() / m.sum()
            ly = (w.sum(1) * np.arange(a.shape[0])).sum() / w.sum() - (m.sum(1) * np.arange(a.shape[0])).sum() / m.sum()
            edge = [int(a[0].max() > 16), int(a[-1].max() > 16), int(a[:, 0].max() > 16), int(a[:, -1].max() > 16)]
            res[sp] = dict(label=label, fmt=tex.format_name, size=[tex.width, tex.height], mips=tex.mip_count,
                           bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                           cover_pct=round(100 * (a > 16).mean(), 1), touches_TBLR=edge,
                           alpha_levels=len(np.unique(a)), light_bias_xy=[round(lx, 2), round(ly, 2)])
json.dump(res, open(OUT / 'measure.json', 'w'), indent=1)
for k, v in res.items(): print(k, v)
