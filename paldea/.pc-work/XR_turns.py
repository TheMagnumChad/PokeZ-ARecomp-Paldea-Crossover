"""XR: per turn clip, origin yaw (what Z-A turns the actor by) vs body yaw (world yaw of waist/head forward at the
end vs start, which includes the origin) for a model folder. Read-only.
Usage: XR_turns.py DATA_DIR pm1016_00_00 [...]"""
import math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import XR_stick as X  # noqa: E402
from za_trinity import Skeleton, Animation, trs_matrix  # noqa: E402


def world_rot(skel, anim, f):
    out = [None] * len(skel.bones)
    for i, b in enumerate(skel.bones):
        tr = anim.tracks.get(b.name, {})
        m = trs_matrix(X.sample(tr.get('t'), f, b.t), X.sample(tr.get('r'), f, b.q), X.sample(tr.get('s'), f, b.s))
        p = b.parent
        out[i] = out[p] @ m if 0 <= p < i else m
    return out


def yaw_of(skel, W, bone, rest):
    fwd = W[skel.index[bone]][:3, :3] @ (np.linalg.inv(rest[skel.index[bone]][:3, :3]) @ np.array([0, 0, 1.0]))
    return math.degrees(math.atan2(fwd[0], fwd[2]))


if __name__ == '__main__':
    data = sys.argv[1]
    for f in sys.argv[2:]:
        d = Path(data) / f[:6] / f
        s = Skeleton(str(d / (f + '.trskl')))
        rest = s.world_matrices()
        for p in sorted(d.glob(f + '_*turn*.tranm')):
            a = Animation(str(p))
            n = max(a.frames - 1, 0)
            row = []
            for bone in ('origin', 'waist', 'head'):
                if bone in s.index:
                    y0, y1 = yaw_of(s, world_rot(s, a, 0), bone, rest), yaw_of(s, world_rot(s, a, n), bone, rest)
                    ym = max((abs(yaw_of(s, world_rot(s, a, k), bone, rest) - y0) for k in range(0, n + 1, max(1, n // 12))))
                    row.append('%s %+.0f (max %.0f)' % (bone, y1 - y0, ym))
            print(f[:6], p.name.replace(f + '_', '')[:-6].ljust(22), 'n=%d' % a.frames, ' | '.join(row))
