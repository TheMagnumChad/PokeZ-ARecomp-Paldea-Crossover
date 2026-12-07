"""VY: vy88-03 = vy88-02 (VY_ground_pinwheel2: colour-aware supports, 1 mm pinwheels) + layer MERGING before any drop.
Why (85c2u f09100, user/lead: grass-to-sand boundary drawn as a sawtooth): at Cabo Poco the grass edge meets TWO sand
layers (49 olive sand, 50 bright sand) whose dominance alternates vertex to vertex. With <= 2 layers per vertex and per
triangle, vy88 resolved every grass/49/50 triangle by dropping or forcing layers, so 1,060 of 16,974 SV grass-transition
vertices on 05_01 drew pure grass or pure sand (222 as pinwheel corners, 838 by dropping grass as a minor): the grass
weight jumps 0 -> 1 within one triangle = a row of teeth on the 1 m grid.
Fix: a triangle needing 3+ layers first MERGES its two most similar layers (smallest sRGB distance of the layer means,
allowed up to MERGE_MAX) at its corners: the weaker (summed over the triangle) gives its weight to the stronger. Total
weight per vertex is unchanged, so the other layer (grass) keeps SV's own gradient; only the two sands' split changes.
Repeated until no triangle needs 3+ layers or no pair is similar enough; the remainder goes through vy88-02's fade
(drop / pinwheel). Usage: VY_ground_pinwheel3.py count TILES | build OUT_DIR [TILES]
"""
import sys

import numpy as np

import W4_ground_blend as G
import VY_ground_pairfix as F
import VY_ground_pinwheel as P
import VY_ground_pinwheel2 as P2

MERGE_MAX = 100.0                                                  # sRGB max-channel distance between layer means
SRGB = G.to_srgb8(G.layer_means()).astype(float)
DIST = np.abs(SRGB[:, None, :] - SRGB[None, :, :]).max(2)


def merge(w, tris, minor=0.02, rounds=50):
    w = w.copy(); merges = 0
    for _ in range(rounds):
        o = np.argsort(-w, 1)[:, :2]; sup = o.copy()
        sup[np.take_along_axis(w, o[:, 1:], 1)[:, 0] < minor, 1] = -1
        s = np.sort(sup[tris].reshape(len(tris), 6), 1)
        nl = ((s[:, 1:] != s[:, :-1]) & (s[:, 1:] >= 0)).sum(1) + (s[:, 0] >= 0)
        need = np.where(nl > 2)[0]
        did = 0
        for t in need:
            cs = tris[t]; L = sorted(set(sup[cs].ravel().tolist()) - {-1})
            if len(L) <= 2:
                continue
            pairs = [(DIST[a, b], a, b) for i, a in enumerate(L) for b in L[i + 1:]]
            d, a, b = min(pairs)
            if d > MERGE_MAX:
                continue
            sa, sb = w[cs, a].sum(), w[cs, b].sum()
            src, dst = (a, b) if sa < sb else (b, a)
            w[cs, dst] += w[cs, src]; w[cs, src] = 0; did += 1
        merges += did
        if not did:
            break
    return w, merges


import importlib.util, os
_spec = importlib.util.spec_from_file_location('VY_ground_pinwheel_orig', P.__file__)
_orig = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_orig)
_fade1 = _orig.fade                                                # vy88's weight-based fade, never patched
_fade2 = _fade1 if os.environ.get('VY_STAGE2') == 'weight' else P2.fade


def fade(w, tris, minor=0.0):
    wm, _ = merge(w, tris)
    return _fade2(wm, tris)


P.fade = fade


if __name__ == '__main__':
    F.sub_mesh = P.sub_mesh
    if sys.argv[1] == 'count':
        tot = [0, 0, 0]
        for t in sys.argv[2].split(','):
            for k, base, words, size, origin, si, sj, sp, cells in F.tile_iter(t):
                for i, v in enumerate(P.sub_mesh(words, size, origin, si, sj, sp, cells, count_only=True, base=base)[:3]):
                    tot[i] += v
        print('pinwheels %d, triangles %d -> %d' % tuple(tot))
    else:
        F.build(sys.argv[2], sys.argv[3].split(',') if len(sys.argv) > 3 else F.RING)
