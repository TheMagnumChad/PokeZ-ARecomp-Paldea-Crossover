"""XP round 8: W4V grass density budget, as a post-step on W4V_grass.py's output (W4V = Claude child, W4 visuals; its
generator is not edited). The full-scenery battle ran at 9-32 fps: tile 04_01 alone carries 244,876 tufts in 259 sets
(largest 10,223) where stock Z-A's largest instancer set is 852 (2,730 sets, 72,569 instances in the packs read).
Per tile: every set capped at CAP, then thinned uniformly to the tile budget (deterministic subset per set name, set
and cell structure kept, >= 1 per set, kept order). Z-A's instancer has no per-set cull distance we can set (only the
global instancingCullingDistanceMultiplier 2.0 in trinity_config), so no distance thinning: instead the kept main-grass
tufts grow by GROW = min(1.3, thinning ** -0.25) so coverage near the camera drops less than the count.
  xp-gb-60k / xp-gb-30k / xp-gb-15k : tiles 04_01 + 05_01, budget per tile 60k / 30k / 15k
Previews (top-down density, before | after): D:/Games/Paldea/temp/xp-grass-budget/<layer>_<tile>.png
Specs: clone of vhn-83a (all scenery forced, mh-74, copy-at-submit on) + the layer.
Usage: XP_grass_budget.py --check | build"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np
import W4V_grass as W
from XP_grass import keep

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
STORE = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
REL = 'world/scene/parts/field/w4v_grass/p1_wrld/{t}/'
TILES = ('04_01', '05_01')
CAP = 1500                       # ~2x stock's largest set (852)
BUDGETS = {'xp-gb-60k': 60000, 'xp-gb-30k': 30000, 'xp-gb-15k': 15000}
LABELS = {'xp-gb-60k': '88a', 'xp-gb-30k': '88b', 'xp-gb-15k': '88c'}
PREV = Path('D:/Games/Paldea/temp/xp-grass-budget')


def tile_sets(t):
    out = []
    for f in sorted((STORE / REL.format(t=t)).glob('*.trins')):
        n, m = W.read_trins(f.read_bytes()); assert n == len(m), f
        out.append((f.name, m))
    return out


def plan(sets, budget):
    capped = {name: min(len(m), CAP) for name, m in sets}
    tot = sum(capped.values())
    f = min(1.0, budget / tot) if tot else 1.0
    want = {name: max(1, math.ceil(c * f)) for name, c in capped.items()}
    return want, f


def variant(t, budget):
    sets = tile_sets(t)
    want, f = plan(sets, budget)
    grow = min(1.3, f ** -0.25) if f < 1 else 1.0
    files, before, after, pts0, pts1 = {}, 0, 0, [], []
    for name, m in sets:
        k = want[name]
        sel = keep(name, len(m), 'cap', k)
        mm = m[sel].astype(np.float32).copy()
        if 'grass' in name and grow > 1:
            mm[:, :3, :3] *= grow
        body = W.trins_bytes(mm)
        n2, back = W.read_trins(body)
        assert n2 == len(sel) and np.allclose(back, mm), name
        files[REL.format(t=t) + name] = body
        before += len(m); after += len(sel)
        pts0.append(m[:, 3, [0, 2]]); pts1.append(mm[:, 3, [0, 2]])
    return files, before, after, f, grow, np.concatenate(pts0), np.concatenate(pts1)


def preview(path, a, b):
    from PIL import Image
    lo, hi = a.min(0), a.max(0); N = 384
    def img(p):
        h, _, _ = np.histogram2d(p[:, 1], p[:, 0], bins=N, range=[[lo[1], hi[1]], [lo[0], hi[0]]])
        return np.log1p(h)
    ha, hb = img(a), img(b); top = max(ha.max(), 1e-9)
    pix = np.concatenate([ha, np.full((N, 8), top), hb], 1) / top * 255
    Image.fromarray(pix[::-1].astype(np.uint8), 'L').save(path)


def main(a):
    rows = {}
    for name, budget in BUDGETS.items():
        rows[name] = {t: variant(t, budget) for t in TILES}
        print(name, {t: f'{v[1]} -> {v[2]} (thin {v[3]:.3f}, grass x{v[4]:.2f})' for t, v in rows[name].items()})
    if a in ([], ['--check']):
        return
    assert a == ['build'], __doc__
    from LEAD_clone_vh import clone
    PREV.mkdir(parents=True, exist_ok=True)
    VH = Path('D:/Games/Paldea/temp/vh'); QA = P / 'unified-za-qa'
    for name, budget in BUDGETS.items():
        lab = LABELS[name]
        assert not (VH / f'vhn-{lab}-spec.json').exists() and not (QA / f'vhn-{lab}').exists(), lab
        root = P / name; assert not root.exists(), root
        files, counts = {}, {}
        for t, (fs, n0, n1, f, g, p0, p1) in rows[name].items():
            for rel, body in fs.items():
                d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
                files[rel] = {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
            counts[t] = [n0, n1]
            preview(PREV / f'{name}_{t}.png', p0, p1)
        (root / f'{name}.json').write_text(json.dumps({'src': 'XP_grass_budget.py', 'cap': CAP, 'budget_per_tile': budget,
                                                       'instances': counts, 'files': files}, indent=1))
        print(clone('83a', lab, f'XP {lab}: 83a (all scenery forced, mh-74, copy-at-submit on) + {name}: W4V grass on 04_01/05_01 '
                                f'capped at {CAP} per set, {budget} per tile ({counts}). Read: planes count + battle fps.',
                    add=[f'{name}/{name}.json']))


if __name__ == '__main__':
    main(sys.argv[1:])
