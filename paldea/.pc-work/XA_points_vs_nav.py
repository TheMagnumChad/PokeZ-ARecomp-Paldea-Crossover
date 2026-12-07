"""XA: which placed points fall in a navmesh hole (static, read-only).

Points: XT town spawns (D:/Games/Paldea/temp/xt/city2-*.tsv), DT/XN NPC placements (XU's npc-heights4.json rows, at
their snapped height new_y else SV y), XU walk-path waypoints (XU_npc_paths.paths(), every waypoint), optional XT wild
points (r26-sv-points.pkl). Navmesh: --nav TRNM (default = UQ whole-Paldea uqworld01; after the map job runs pass
private/xa-nav-paldea-01/romfs/field/navmesh/navmesh/p1_wrlv_xapaldea1_navmesh.trnm).
Class per point: covered (a face within --grow m in xz and 2 m in height), height (a face in xz at another height),
sv-lacks (no face in xz at all). Table per source and town -> D:/Games/Paldea/temp/xa/points-vs-nav.json (+ misses tsv).
  XA_points_vs_nav.py [--nav TRNM] [--grow 1.0] [--wild]
"""
import argparse
import csv
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--nav')
    ap.add_argument('--grow', type=float, default=1.5)
    ap.add_argument('--wild', action='store_true')
    a = ap.parse_args(argv)
    import XA_spawn_nav as S
    if a.nav:
        S.NAV = Path(a.nav)
    S.GROW = a.grow
    polys, U = S.faces()
    cov = S.covered_fn(polys, U)

    def cls(x, y, z):
        if cov(x, y, z):
            return 'covered'
        old, S.DY = S.DY, 1e9
        try:
            return 'height' if cov(x, y, z) else 'sv-lacks'
        finally:
            S.DY = old
    pts = []                                          # (source, area, id, x, y, z)
    for f in sorted(Path('D:/Games/Paldea/temp/xt').glob('city2-*.tsv')):
        with f.open(encoding='utf-8') as fh:
            for i, r in enumerate(csv.DictReader(fh, delimiter='\t'), start=2):
                try:
                    pts.append(('XT town spawn', f.stem.split('-')[1], f'{f.name}:{i}', float(r['x']), float(r['y']), float(r['z'])))
                except (KeyError, ValueError):
                    pass
    for r in json.loads(Path('D:/Games/Paldea/temp/xu/npc-heights4.json').read_text()):
        x, y, z = r['xyz']
        y = r.get('new_y') if r.get('new_y') is not None else y
        pts.append(('NPC placement', r['layer'].split('@')[0], r['name'], x, y, z))
    try:
        import XU_npc_paths as P
        for p in P.paths():
            for k, w in enumerate(p['waypoints']):
                x, y, z = w['xyz']
                pts.append(('XU walk waypoint', p['name'][:3], f"{p['name']}#{k}", x, y, z))
    except Exception as e:                            # XU's reader unavailable: say so, keep the rest
        print('XU paths skipped:', str(e)[:120])
    if a.wild:
        for k, (pos, *_) in enumerate(pickle.loads(Path('D:/Games/Paldea/temp/xt/r26-sv-points.pkl').read_bytes())):
            pts.append(('XT wild point', f'{int(pos[0] // 500):02d}_{int(-pos[2] // 500):02d}', str(k), *pos))
    table = defaultdict(Counter)
    misses = []
    for src, area, pid, x, y, z in pts:
        c = cls(x, y, z)
        table[(src, area)][c] += 1
        if c != 'covered':
            misses.append((src, area, pid, round(x, 1), round(y, 1), round(z, 1), c))
    rep = {f'{s} | {ar}': dict(v) for (s, ar), v in sorted(table.items())}
    Path('D:/Games/Paldea/temp/xa/points-vs-nav.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    Path('D:/Games/Paldea/temp/xa/points-vs-nav-misses.tsv').write_text(
        'source\tarea\tid\tx\ty\tz\tclass\n' + '\n'.join('\t'.join(map(str, m)) for m in misses) + '\n', encoding='utf-8')
    tot = defaultdict(Counter)
    for (s, _), v in table.items():
        tot[s].update(v)
    print(json.dumps({s: dict(v) for s, v in tot.items()}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
