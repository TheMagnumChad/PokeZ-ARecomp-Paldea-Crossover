"""XN round 42: read the hair-card verdict pixels of a run (88hc1sb / 88hc2sb / a later -c twin) against the control.
Static, read-only. Frame: the advent hold (her pose is still for ~60 frames, so runs compare pixel for pixel):
twin f5890 (= original f12490; control vhn-91fy f12490). Boxes in the 2880x1620 frame:
  LOCK  x 1540-1600, y 500-630   fringe lock's outer edge over her right eye/cheek (strands over skin)
  ARC   x 1540-1615, y 275-320   tip of the upper fringe arc against the background
Per box: green = pixels with G > R + 30 and G > B + 10; edges = green/non-green changes along each row (strand gaps
raise it); ratios are run / control.
    XN_haircard_read.py RUN_FRAMES_DIR [FRAME]     (FRAME default 5890; control = vhn-91fy f12490)
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

CONTROL = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/vhn-91fy/data/build/frames/frame_12490.png')
BOXES = {'LOCK': (1540, 500, 1600, 630), 'ARC': (1540, 275, 1615, 320)}


def measure(path):
    im = np.asarray(Image.open(path).convert('RGB'), np.int16)
    out = {}
    for name, (x0, y0, x1, y1) in BOXES.items():
        c = im[y0:y1, x0:x1]
        g = (c[..., 1] > c[..., 0] + 30) & (c[..., 1] > c[..., 2] + 10)
        out[name] = {'green': int(g.sum()), 'edges': int(np.abs(np.diff(g.astype(np.int8), axis=1)).sum())}
    return out


def verdict(run, ctl):
    res = {}
    for b in BOXES:
        gr = run[b]['green'] / max(ctl[b]['green'], 1)
        er = run[b]['edges'] / max(ctl[b]['edges'], 1)
        res[b] = {'green_ratio': round(gr, 2), 'edge_ratio': round(er, 2),
                  'read': 'vanished' if gr < 0.5 else 'strands' if er >= 1.5 else 'solid (as control)'}
    return res


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    frame = int(a[1]) if len(a) > 1 else 5890
    run = measure(Path(a[0]) / f'frame_{frame:05d}.png')
    ctl = measure(CONTROL)
    print(json.dumps({'frame': frame, 'run': run, 'control': ctl, 'verdict': verdict(run, ctl)}, indent=1))
