"""XA: turn the spawn checker's misses into a fix request for the spawn helper (static, read-only).
Input: D:/Games/Paldea/temp/xa/points-vs-nav-misses.tsv (XA_points_vs_nav.py / slot xa-spawn-check-02) and the same
navmesh it used (--nav). For every 'XT wild point' / 'XT town spawn' miss: the nearest navmesh face centre (xz distance,
height within 5 m of the point; else the nearest at any height, flagged) -> proposed position. Output:
  D:/Games/Paldea/temp/xa/request-xt-wild-misses.md   per-tile counts table + first rows + how to apply
  D:/Games/Paldea/temp/xa/request-xt-wild-misses.tsv  source, area, id, x, y, z, class, new_x, new_y, new_z, moved_m, note
  XA_spawn_requests.py [--nav TRNM]
"""
import argparse
import csv
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
XA = Path('D:/Games/Paldea/temp/xa')


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--nav', default='D:/Games/Paldea/pc-agent-20261114/private/xa-nav-paldea-01/romfs/field/navmesh/'
                                     'navmesh/p1_wrlv_xapaldea1_navmesh.trnm')
    a = ap.parse_args(argv)
    import XA_spawn_nav as S
    S.NAV = Path(a.nav)
    polys, U = S.faces()
    grid = defaultdict(list)                              # 32 m cells of face centres
    for p in polys:
        c = U.face_centroid(p)
        grid[(math.floor(c[0] / 32), math.floor(c[2] / 32))].append(c)
    rows = []
    with (XA / 'points-vs-nav-misses.tsv').open(encoding='utf-8') as fh:
        for r in csv.DictReader(fh, delimiter='\t'):
            if r['source'] not in ('XT wild point', 'XT town spawn'):
                continue
            x, y, z = float(r['x']), float(r['y']), float(r['z'])
            best, note = None, ''
            for ring in range(0, 4):                       # search 32 m rings outward
                cand = [c for i in range(-ring, ring + 1) for j in range(-ring, ring + 1)
                        for c in grid.get((math.floor(x / 32) + i, math.floor(z / 32) + j), ())]
                near = [c for c in cand if abs(c[1] - y) <= 5]
                if near:
                    best = min(near, key=lambda c: (c[0] - x) ** 2 + (c[2] - z) ** 2)
                    break
                if cand and best is None:
                    best, note = min(cand, key=lambda c: (c[0] - x) ** 2 + (c[2] - z) ** 2), 'height differs > 5 m'
            if best is None:
                rows.append([r['source'], r['area'], r['id'], x, y, z, r['class'], '', '', '', '', 'no face within 128 m: drop'])
            else:
                d = math.dist((x, z), (best[0], best[2]))
                rows.append([r['source'], r['area'], r['id'], x, y, z, r['class'], round(best[0], 1), round(best[1], 1),
                             round(best[2], 1), round(d, 1), note])
    with (XA / 'request-xt-wild-misses.tsv').open('w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, delimiter='\t')
        w.writerow(['source', 'area', 'id', 'x', 'y', 'z', 'class', 'new_x', 'new_y', 'new_z', 'moved_m', 'note'])
        w.writerows(rows)
    per = Counter((r[0], r[1]) for r in rows)
    far = Counter((r[0], r[1]) for r in rows if r[10] != '' and r[10] > 10)
    md = ['# Request to XT (spawn helper) from XA: spawn points with no navmesh under them',
          f'Navmesh: `{a.nav}`. Checker: `XA_points_vs_nav.py` (a face within 1.0 m in xz and 2 m in height). '
          'Proposed position = nearest navmesh face centre within 5 m of the point\'s height (else any height, noted). '
          'Rows with moved_m > 10 or a note need a look rather than a blind move. Full list: request-xt-wild-misses.tsv.',
          '', '| source | tile / town | misses | moved > 10 m |', '|---|---|---|---|']
    md += [f'| {s} | {ar} | {n} | {far[(s, ar)]} |' for (s, ar), n in sorted(per.items(), key=lambda kv: -kv[1])]
    md += ['', f'Total: {len(rows)} points; {sum(far.values())} would move more than 10 m; '
           f'{sum(1 for r in rows if r[11].startswith("no face"))} have no face within 128 m (drop them).',
           'Apply: move each row to new_x/new_y/new_z (or drop), then re-run slot xa-spawn-check-02.']
    (XA / 'request-xt-wild-misses.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(f'{len(rows)} rows, {len(per)} areas -> {XA / "request-xt-wild-misses.md"}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
