"""XT round 3 (W11): where time of day matters in Violet's Paldea encounters. Static, reads the player's Violet.

Per Violet point (xyz, level band, area/biome/substance) the eligible roster rows are AO_build_spawns.pool_at's
rule with every species admitted (raw Violet, no Z-A slot refusals): biome weight, area list, level overlap, medium.
A row is time-limited when its morning/noon/evening/night mask != 15. Output:
  D:/Games/Paldea/temp/xt/time-spawns.json  per-area counts + every time-limited point
  stdout: per-area table, the five nearest places to the Cabo Poco arrival with a night-only or day-only row.
Usage: XT_time_spawns.py
"""
import json
import sys
from collections import Counter, defaultdict
from math import ceil, floor, dist
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import AO_build_spawns as AO  # noqa: E402
from W9_archive import Game  # noqa: E402
from W12_spawn_conditions import VERSION_KEY  # noqa: E402

ARRIVAL = (2521.1, 27.505, -729.3)          # vhn-73t4 travel_position (Cabo Poco court)
SPECIES = json.loads(Path('D:/Games/Paldea/pc-agent-20261114/private/w12/species-keys-01.json').read_text())['species']
PH = {1: 'morning', 2: 'noon', 4: 'evening', 8: 'night'}


def label(mask):
    if mask == 8:
        return 'night-only'
    if not mask & 8:
        return 'day-only'          # never at night (Violet night = 20:00-04:00 in the AO/AF mapping)
    return 'not-' + '/'.join(PH[b] for b in PH if not mask & b)


def main():
    with Game('violet') as g:
        data, _ = AO.regions(g, ('paldea',))
    points, roster = data['paldea']
    index = defaultdict(list)
    for ordinal, r in enumerate(roster):
        if not r['versiontable'][VERSION_KEY['violet']] or AO.masks(r) in (0, 15):
            continue
        areas = frozenset(int(a) for a in r['area'].replace('.', ',').split(',') if a)
        for i in range(1, 11):
            b, w = r.get(f'biome{i}'), r.get(f'lotvalue{i}')
            if b and w:
                index[b].append((ordinal, r, areas))
    per_area, hits = defaultdict(Counter), []
    for p_ord, (xyz, level, (area_no, biome, substance)) in enumerate(points):
        low, high = max(1, ceil(level[0])), min(100, floor(level[1]))
        for ordinal, r, areas in index[biome]:
            if areas and area_no not in areas:
                continue
            if max(low, r['minlevel']) > min(high, r['maxlevel']):
                continue
            if not any(r['enabletable'][m] for m in AO.point_medium(biome, substance)):
                continue
            m = AO.masks(r)
            per_area[area_no][(r['devid'], label(m))] += 1
            hits.append({'point': p_ord, 'xyz': [round(c, 1) for c in xyz], 'area': area_no, 'row': ordinal,
                         'dev': r['devid'], 'name': SPECIES.get(str(r['devid']), {}).get('name'), 'mask': m,
                         'kind': label(m), 'd': round(dist(xyz, ARRIVAL))})
    out = Path('D:/Games/Paldea/temp/xt/time-spawns.json')
    table = {a: {f'{SPECIES.get(str(d), {}).get("name", d)} ({k})': n for (d, k), n in sorted(c.items())}
             for a, c in sorted(per_area.items())}
    out.write_text(json.dumps({'arrival': ARRIVAL, 'per_area_points': table, 'points': hits}, indent=0))
    kinds = Counter(h['kind'] for h in {(h['row'], h['kind']): h for h in hits}.values())
    print('time-limited rows with a reachable point:', dict(kinds), '| point-hits', len(hits))
    for a, t in table.items():
        print(f'area {a}:', '; '.join(f'{k} x{n}' for k, n in list(t.items())[:8]))
    near = {}
    for h in sorted(hits, key=lambda h: h['d']):
        if h['kind'] in ('night-only', 'day-only'):
            key = (h['area'], h['dev'], h['kind'])
            near.setdefault(key, h)
    print('nearest to Cabo Poco:')
    for h in sorted(near.values(), key=lambda h: h['d'])[:5]:
        print(f"  {h['d']} m  area {h['area']}  {h['name']} ({h['kind']}, mask {h['mask']}) at {h['xyz']} tile "
              f"{AO.tile_at(h['xyz'][0], h['xyz'][2])}")


if __name__ == '__main__':
    main()
