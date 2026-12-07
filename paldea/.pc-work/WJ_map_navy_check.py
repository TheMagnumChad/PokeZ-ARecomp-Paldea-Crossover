"""WJ: reimplementation of XG's 64 px flat-navy check for map art (XG's own script was not found; rule from
D:/Games/Paldea/temp/xg/paldea-atlas-faults-52.md: textured hatching is ignored, flat navy and missing alpha are flagged).
A 64 px cell (full cells only) is flagged when
  * any pixel has alpha < 254 (missing coverage; 254 = BC7 alpha noise in SV's tiles), or
  * it is flat (every RGB channel's std < 1) and navy (mean B > mean R + 30 and R+G+B < 300).
On the old paldea_small.png this flags 864 cells (XG reported 877 with its unpublished thresholds).
Usage: WJ_map_navy_check.py IMAGE [IMAGE ...]   -> one JSON line per image (flagged count + first cells)
"""
import json
import sys

import numpy as np
from PIL import Image

C = 64


def check(path):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(float)
    h, w = a.shape[0] // C, a.shape[1] // C
    c = a[:h * C, :w * C].reshape(h, C, w, C, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, C * C, 4)
    mean, std = c[..., :3].mean(axis=2), c[..., :3].std(axis=2).max(axis=2)
    alpha = c[..., 3].min(axis=2) < 254
    navy = (std < 1) & (mean[..., 2] > mean[..., 0] + 30) & (mean.sum(axis=2) < 300)
    bad = alpha | navy
    cells = [[int(x) * C, int(y) * C] for y, x in zip(*np.nonzero(bad))]
    return {'image': str(path), 'size': [a.shape[1], a.shape[0]], 'cells': h * w, 'flagged': int(bad.sum()),
            'flat_navy': int(navy.sum()), 'missing_alpha': int(alpha.sum()), 'first_cells_xy': cells[:8]}


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print(json.dumps(check(p)))
