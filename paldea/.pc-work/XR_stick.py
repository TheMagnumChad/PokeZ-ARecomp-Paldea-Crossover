"""XR: stick-figure render of a ported Pokémon's clip frames (side + front), to compare clip poses with captures.
Read-only. Usage: XR_stick.py pm1016_00_00 out.png clip:frame [clip:frame ...]   (clip 'rest' = bind pose)
Side view: +Z (forward) to the right, +Y up. Front view: +X to the right. Head/neck red, spine blue, legs green."""
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
from za_trinity import Skeleton, Animation, trs_matrix  # noqa: E402
import os
STORE = os.environ.get('XR_DATA', 'D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs/ik_pokemon/data/')


def sample(ch, f, default):
    if ch is None:
        return default
    frames, vals = ch
    if frames is None:
        return vals[0]
    i = int(np.argmin(np.abs(frames - f)))
    return vals[i]


def pose(skel, anim, f):
    out = [None] * len(skel.bones)
    for i, b in enumerate(skel.bones):
        tr = anim.tracks.get(b.name, {}) if anim else {}
        m = trs_matrix(sample(tr.get('t'), f, b.t), sample(tr.get('r'), f, b.q), sample(tr.get('s'), f, b.s))
        p = b.parent
        out[i] = out[p] @ m if 0 <= p < i else m
    return np.array([w[:3, 3] for w in out])


def colour(n):
    if any(k in n for k in ('head', 'neck', 'jaw', 'beak', 'hair')):
        return (220, 40, 40)
    if any(k in n for k in ('spine', 'waist', 'hips', 'chest')):
        return (40, 80, 230)
    if any(k in n for k in ('leg', 'foot')):
        return (30, 160, 60)
    return (150, 150, 150)


def main(folder, out, items):
    d = STORE + folder[:6] + '/' + folder + '/'
    skel = Skeleton(d + folder + '.trskl')
    W = 260
    img = Image.new('RGB', (W * 2 * len(items), W + 20), 'white')
    dr = ImageDraw.Draw(img)
    for k, it in enumerate(items):
        clip, f = (it.split(':') + ['0'])[:2]
        anim = None if clip == 'rest' else Animation(d + '%s_%s.tranm' % (folder, clip))
        P = pose(skel, anim, float(f))
        span = max(np.ptp(P[:, 1]), np.ptp(P[:, 2]), np.ptp(P[:, 0]), 1e-3)
        for v, (ax, label) in enumerate(((2, 'side'), (0, 'front'))):
            ox = (2 * k + v) * W
            def xy(p):
                return ox + W / 2 + (p[ax] - P[0, ax]) / span * W * 0.8, W - 10 - (p[1] - P[:, 1].min()) / span * W * 0.8
            for i, b in enumerate(skel.bones):
                if 0 <= b.parent < len(skel.bones) and b.parent != i and 'eyelid' not in b.name:
                    dr.line([xy(P[b.parent]), xy(P[i])], fill=colour(b.name), width=2)
            dr.text((ox + 4, W + 4), '%s f%s %s' % (clip[6:] or clip, f, label), fill='black')
    img.save(out)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
