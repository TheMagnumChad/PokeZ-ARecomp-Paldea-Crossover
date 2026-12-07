"""XT round 18: per-town check of the city-spawn tables (city2-<code>.tsv): spots, fighting spots (any Warlike species
on the spot's usual list) as count and share, fighters inside the calm zones (<= 40 m of a Pokemon Center or <= 12 m
of the footprint edge), distinct usual species, water spots. Writes D:/Games/Paldea/temp/xt/city-check-05.tsv. Static.
Usage: XT_city_check5.py"""
import csv, json, math, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import XT_city_spawns as C1  # noqa: E402
import XT_city_spawns4 as C4  # noqa: E402
import XT_wild_town as XWT  # noqa: E402
import XT_wild_towns as XTS  # noqa: E402

T, PRIV = C1.T, C1.PRIV


def main():
    fp = XTS.footprints()
    fly = json.loads((PRIV / 'chatgpt/SP/fly-03/host/fly_rows.json').read_text())['rows']
    pcs = [(r['marker_xyz'][0], r['marker_xyz'][2]) for r in fly if r['kind'] == 'POKECEN' and r['area'] == 'p1_wrlv']
    out = [['town', 'code', 'spots', 'fighting', 'fighting %', 'fighters in calm zones', 'species', 'water spots']]
    for t, code in {**C1.TOWNS, **C4.TOWNS4}.items():
        name, tris = fp[t]
        rows = list(csv.DictReader(open(T / f'city2-{code}.tsv', encoding='utf-8'), delimiter='\t'))
        fight = bad = 0
        species = set()
        for r in rows:
            p = (float(r['x']), float(r['z']))
            sps = [s.strip() for s in r['species (temperament)'].split(', ')]
            species |= {s.split(' (')[0] for s in sps}
            if any('(Warlike)' in s for s in sps):
                fight += 1
                edge = any(not XWT.inside(tris, p[0] + a, p[1] + b) for a in range(-12, 13) for b in range(-12, 13)
                           if math.hypot(a, b) <= 12)   # 1 m probe (BB repeats triangles, so no clean edge list)
                bad += edge or any(math.dist(p, c) <= 40 for c in pcs)
        n = len(rows)
        out.append([name, code, n, fight, f'{100 * fight / max(1, n):.0f}', bad, len(species),
                    sum(r['kind'] == 'water' for r in rows)])
    with open(T / 'city-check-05.tsv', 'w', newline='', encoding='utf-8') as f:
        csv.writer(f, delimiter='\t').writerows(out)
    for r in out:
        print('\t'.join(map(str, r)))


if __name__ == '__main__':
    main()
