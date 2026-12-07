"""VY: boundary-WIDTH metric (lead VY15: 'continuous' is necessary, not sufficient). Along every grid row and column of
each sub-mesh, a boundary segment is a run of vertices over which SV's own weight of one layer goes monotonically from
>= 0.9 to <= 0.1 (either direction). Its SV width = run length in metres; the drawn width = (number of the run's vertices
whose DRAWN weight of that layer lies strictly in 0.1..0.9, + 1) * texel. A segment is SHARPENED (a sawtooth tooth) when the
largest COLOUR step between neighbouring vertices along it (drawn blend, layer means, sRGB) exceeds both twice SV's own
largest step there and SV's step + 16 levels (weight swaps between look-alike layers do not count; a colour jump does). Drawn weights are per vertex
(continuous schemes: vy88, vy88-02, vy88-03). Edge jumps (VY_ground_edgemetric) still apply.
Usage: VY_ground_width.py TILES [schemes, default vy88,vy88-02,vy88-03]
"""
import importlib
import sys

import numpy as np

MEAN = None

import W4_ground_blend as G
import VY_ground_pairfix as F
from W4_area_import import TILE_TEXELS, TILE_WORLD

TEXEL = TILE_WORLD / TILE_TEXELS


def fade_fn(name):
    import VY_ground_pinwheel as P
    P = importlib.reload(P)
    if name == 'vy88':
        return P.fade
    import VY_ground_pinwheel2 as P2
    P2 = importlib.reload(P2)
    if name == 'vy88-02':
        return P2.fade
    import VY_ground_pinwheel3 as P3
    return importlib.reload(P3).fade


def segments(sv):
    """sv [side, side] weights of one layer -> list of (axis, fixed index, start, end) monotone 0.9 -> 0.1 runs."""
    out = []
    for axis in (0, 1):
        a = sv if axis == 0 else sv.T
        for r in range(a.shape[0]):
            row = a[r]; hi = row >= 0.9; lo = row <= 0.1
            last, kind = None, None
            for i in range(len(row)):
                if hi[i] or lo[i]:
                    k = 'h' if hi[i] else 'l'
                    if last is not None and kind != k and i - last >= 1:
                        seg = row[last:i + 1]; d = np.diff(seg)
                        if (d >= -1e-6).all() or (d <= 1e-6).all():
                            out.append((axis, r, last, i))
                    last, kind = i, k
    return out


if __name__ == '__main__':
    schemes = (sys.argv[2] if len(sys.argv) > 2 else 'vy88,vy88-02,vy88-03').split(',')
    res = {s: [0, 0, 0.0, 0.0] for s in schemes}                    # segments, sharpened, sum SV width, sum drawn width
    for s in schemes:
        fade = fade_fn(s)
        for t in sys.argv[1].split(','):
            for k, base, words, size, origin, si, sj, sp, cells in F.tile_iter(t):
                side = cells + 1; w = G.vertex_weights(sp, si * cells, sj * cells, cells).astype(np.float64)
                a = (np.arange(cells)[:, None] * side + np.arange(cells)[None, :]).ravel(); b, c, d = a + side, a + side + 1, a + 1
                tris = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]); tris = tris[F.store_mask(base, tris, cells)]
                if not len(tris):
                    continue
                wd, _ = fade(w, tris)
                csv_ = G.to_srgb8(np.clip(w @ G.layer_means(), 0, None)).astype(float).reshape(side, side, 3)
                cdr = G.to_srgb8(np.clip(wd @ G.layer_means(), 0, None)).astype(float).reshape(side, side, 3)
                for l in np.unique(w[np.unique(tris)].argmax(1)):
                    sv = w[:, l].reshape(side, side); dr = wd[:, l].reshape(side, side)
                    for axis, r, i0, i1 in segments(sv):
                        drow = (dr if axis == 0 else dr.T)[r, i0:i1 + 1]
                        wsv = (i1 - i0) * TEXEL; wdr = (((drow > 0.1) & (drow < 0.9)).sum() + 1) * TEXEL
                        cs = (csv_ if axis == 0 else csv_.transpose(1, 0, 2))[r, i0:i1 + 1]; cd = (cdr if axis == 0 else cdr.transpose(1, 0, 2))[r, i0:i1 + 1]
                        ssv = np.abs(np.diff(cs, axis=0)).max(); sdr = np.abs(np.diff(cd, axis=0)).max()
                        res[s][0] += 1; res[s][1] += sdr > max(2 * ssv, ssv + 16); res[s][2] += wsv; res[s][3] += wdr
        n, sh, a1, a2 = res[s]
        print(f'{s}: boundary segments {n}, sharpened {sh} ({100 * sh / max(n, 1):.1f} %), mean width SV {a1 / max(n, 1):.2f} m drawn {a2 / max(n, 1):.2f} m', flush=True)
