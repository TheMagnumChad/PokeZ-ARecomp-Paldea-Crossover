"""XP round 4: grass-volume ladder on the 75e setup (only tile 04_01's 36 W4V grass cells, always-loaded, plus2g).
Thins every 04_01 W4V grass set (.trins, 259 sets / 36 cells / 244,876 instances); set and cell structure kept,
each set keeps >= 1 instance, kept instances keep their order. Deterministic (subset chosen by sha256(set name)).
  xp-grass-d50 / d25 / d10 : every set to 50 / 25 / 10 %
  xp-grass-cap             : no set above CAP instances (clean runs' largest set read was 7,597; blocked 10,223)
Specs: clone of vhn-75e + the layer (76a..76d).   Usage: XP_grass.py --check | build
"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np
import W4V_grass as W

P = Path('D:/Games/Paldea/pc-agent-20261114/private')
STORE = Path('D:/Games/Paldea/shared-build/store/violet-station-assets@9e28c73ca8/romfs')
REL = 'world/scene/parts/field/w4v_grass/p1_wrld/04_01/'
CAP = 7000
VARIANTS = {'xp-grass-d50': ('frac', 0.5), 'xp-grass-d25': ('frac', 0.25), 'xp-grass-d10': ('frac', 0.1),
            'xp-grass-cap': ('cap', CAP)}


def keep(name, n, kind, v):
    k = max(1, math.ceil(n * v)) if kind == 'frac' else min(n, v)
    if k >= n:
        return np.arange(n)
    seed = int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], 'little')
    return np.sort(np.random.default_rng(seed).permutation(n)[:k])


def variant(kind, v):
    out, tot = {}, [0, 0]
    for f in sorted((STORE / REL).glob('*.trins')):
        raw = f.read_bytes(); n, m = W.read_trins(raw)
        assert n == len(m)
        sel = keep(f.name, n, kind, v)
        body = raw if len(sel) == n else W.trins_bytes(m[sel])
        if body is not raw:
            n2, m2 = W.read_trins(body)
            assert n2 == len(sel) and np.array_equal(m2, m[sel]), f.name
        out[REL + f.name] = body; tot[0] += n; tot[1] += len(sel)
    assert len(out) == 259, len(out)
    return out, tot


def main(a):
    if a in ([], ['--check']):
        for name, (kind, v) in VARIANTS.items():
            _, (n, k) = variant(kind, v)
            print(f'{name}: 04_01 instances {n} -> {k}')
        return
    assert a == ['build'], __doc__
    from LEAD_clone_vh import clone
    specs = []
    for lab, (name, (kind, v)) in zip(('76a', '76b', '76c', '76d'), VARIANTS.items()):
        root = P / name; assert not root.exists(), root
        files, (n, k) = variant(kind, v); rows = {}
        for rel, body in files.items():
            d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
            rows[rel] = {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
        (root / f'{name}.json').write_text(json.dumps({'src': 'XP_grass.py', 'kind': kind, 'value': v,
                                                        'instances': [n, k], 'files': rows}, indent=1))
        what = f'{int(v * 100)} %' if kind == 'frac' else f'per-set cap {v}'
        specs.append(clone('75e', lab, f'XP {lab}: 75e (only 0401 grass cells always-loaded, plus2g) with 04_01 W4V grass '
                                       f'thinned to {what}: {n} -> {k} instances. Ladder: where does the blow-up stop?',
                           add=[f'{name}/{name}.json']))
    print('\n'.join(specs))


if __name__ == '__main__':
    main(sys.argv[1:])
