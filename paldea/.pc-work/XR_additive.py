"""XR: classify clips as absolute or additive by frame-0 local rotations of the main chain: an absolute clip sits
near the rest pose, an additive (delta) clip near identity. Read-only.
Usage: XR_additive.py DATA_DIR pm0752_00_00 [...]  -> lines 'slot rest_deg ident_deg ADD?'"""
import math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
from za_trinity import Skeleton, Animation  # noqa: E402

CHAIN = ('waist', 'spine', 'spine_01', 'spine_02', 'neck', 'neck_01', 'head', 'hips')


def qang(a, b):
    return math.degrees(2 * math.acos(min(1.0, abs(float(np.dot(a, b))))))


def classify(data, folder):
    d = Path(data) / folder[:6] / folder
    s = Skeleton(str(d / (folder + '.trskl')))
    out = {}
    for p in sorted(d.glob(folder + '_*.tranm')):
        a = Animation(str(p))
        r, i, n = 0.0, 0.0, 0
        for b in CHAIN:
            if b not in s.index or b not in a.tracks or 'r' not in a.tracks[b]:
                continue
            q = a.tracks[b]['r'][1][0]
            rest = s.bones[s.index[b]].q
            if qang(rest, (0, 0, 0, 1)) < 20:
                continue                                  # bone whose rest is ~identity cannot tell
            r += qang(q, rest); i += qang(q, (0, 0, 0, 1)); n += 1
        if n:
            out[p.name.replace(folder + '_', '')] = (round(r / n, 1), round(i / n, 1), i < r)
    return out


if __name__ == '__main__':
    for f in sys.argv[2:]:
        res = classify(sys.argv[1], f)
        add = [k for k, v in res.items() if v[2]]
        print(f, 'clips', len(res), 'additive-looking', len(add), ' '.join(a.split('.')[0] for a in add)[:600])
