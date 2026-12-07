"""XA: spawn points with no navmesh under them (static, read-only).

Navmesh = UQ's whole-Paldea conversion (private/ui/nav-p1_wrlv_uqworld01, SV ter_navmesh joined; not mounted in any
run yet - today NO Paldea area mounts a navmesh, so every spawn point is uncovered in the shipped stack).
A point is covered when a navmesh face contains it in xz within 1.5 m (any face whose xz-box, grown by 1.5 m, holds
it and whose height there is within 2 m of the point).
Points: wild = XT's SV point set D:/Games/Paldea/temp/xt/r26-sv-points.pkl (the source XT_wild_paldea splits;
shortcut: the layer's own spawner binary is not decoded here); towns = XT's city2-<code>.tsv (12 towns).

  XA_spawn_nav.py [N]   -> D:/Games/Paldea/temp/xa/spawn-nav.json + per-area table (N: every Nth wild point)
"""
import csv
import json
import math
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
NAV = Path('D:/Games/Paldea/pc-agent-20261114/private/ui/nav-p1_wrlv_uqworld01/mods/violet-station-assets/romfs/'
           'field/navmesh/navmesh/p1_wrlv_uqworld01_navmesh.trnm')
XT = Path('D:/Games/Paldea/temp/xt')
CELL, GROW, DY = 8.0, 1.5, 2.0


def faces():
    import UI_navmesh as U
    tg = U.root_tag(NAV.read_bytes())
    navs = [v['variant']['@ptr'] for v in tg.decode_item(2, depth=1) if v['name'] == 'NavMesh']
    out = []
    for nav in navs:
        m = U.read_mesh(tg, nav)
        out += [m.face_points(f) for f in range(len(m.faces))]
    return out, U


def covered_fn(polys, U):
    grid = defaultdict(list)
    for k, p in enumerate(polys):
        xs, zs = [q[0] for q in p], [q[2] for q in p]
        for gx in range(math.floor((min(xs) - GROW) / CELL), math.floor((max(xs) + GROW) / CELL) + 1):
            for gz in range(math.floor((min(zs) - GROW) / CELL), math.floor((max(zs) + GROW) / CELL) + 1):
                grid[gx, gz].append(k)

    def on(x, y, z):
        for k in grid.get((math.floor(x / CELL), math.floor(z / CELL)), ()):
            p = polys[k]
            for i in range(1, len(p) - 1):
                h = U._tri_height(x, z, p[0], p[i], p[i + 1])
                if h is not None and abs(h - y) <= DY:
                    return True
        return False

    def covered(x, y, z):                          # on a face, or within GROW m of one (5 probes)
        return any(on(x + dx, y, z + dz) for dx, dz in ((0, 0), (GROW, 0), (-GROW, 0), (0, GROW), (0, -GROW)))
    return covered


def main():
    every = int(sys.argv[1]) if len(sys.argv) > 1 else 1      # sample every Nth wild point (counts scaled back)
    polys, U = faces()
    covered = covered_fn(polys, U)
    rep = {'navmesh_faces': len(polys), 'wild': {}, 'towns': {}}
    wild = pickle.loads((XT / 'r26-sv-points.pkl').read_bytes())
    tot, miss = Counter(), Counter()
    for pos, *_ in wild[::every]:
        x, y, z = pos
        tile = f'{int(x // 500):02d}_{int(-z // 500):02d}'
        tot[tile] += 1
        if not covered(x, y, z):
            miss[tile] += 1
    rep['wild'] = {t: {'points': tot[t], 'no_navmesh': miss[t]} for t in sorted(tot)}
    rep['wild_total'] = {'points': sum(tot.values()), 'no_navmesh': sum(miss.values()), 'sampled_every': every}
    for f in sorted(XT.glob('city2-*.tsv')):
        code = f.stem.split('-')[1]
        n = m = 0
        with f.open(encoding='utf-8') as fh:
            for row in csv.DictReader(fh, delimiter='\t'):
                try:
                    x, y, z = float(row['x']), float(row['y']), float(row['z'])
                except (KeyError, ValueError):
                    continue
                n += 1
                m += not covered(x, y, z)
        rep['towns'][code] = {'points': n, 'no_navmesh': m}
    Path('D:/Games/Paldea/temp/xa/spawn-nav.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps({'faces': len(polys), 'wild_total': rep['wild_total'], 'towns': rep['towns']}))
    worst = sorted(rep['wild'].items(), key=lambda kv: -kv[1]['no_navmesh'])[:10]
    print('worst wild tiles', worst)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
