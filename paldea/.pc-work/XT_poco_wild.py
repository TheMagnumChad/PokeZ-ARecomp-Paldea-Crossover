"""XT round 4: what Violet spawns on the Cabo Poco beach and the path up to the house, by time of day. Static.
Points within 90 m of the segment court (2521, -729) -> house landing (2305, -744); AO's eligibility rule.
Output D:/Games/Paldea/temp/xt/poco-wild.json and a short table.
"""
import json, sys
from collections import defaultdict
from math import ceil, floor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import AO_build_spawns as AO  # noqa: E402
from W9_archive import Game  # noqa: E402
from W12_spawn_conditions import VERSION_KEY  # noqa: E402
from XT_time_spawns import SPECIES, label  # noqa: E402

A, B, R = (2521.1, -729.3), (2304.8, -744.2), 90.0


def seg_dist(x, z):
    ax, az = A; bx, bz = B
    t = max(0, min(1, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)))
    return ((x - ax - t * (bx - ax)) ** 2 + (z - az - t * (bz - az)) ** 2) ** .5


def main():
    with Game('violet') as g:
        data, _ = AO.regions(g, ('paldea',))
    points, roster = data['paldea']
    group_keys = [k for k in roster[0] if 'group' in k.lower() or 'num' in k.lower()]
    sp = defaultdict(lambda: {'points': 0, 'levels': [999, 0], 'mask': None, 'group': None, 'medium': set()})
    near = 0
    for xyz, level, (area_no, biome, substance) in points:
        if seg_dist(xyz[0], xyz[2]) > R:
            continue
        near += 1
        low, high = max(1, ceil(level[0])), min(100, floor(level[1]))
        for r in roster:
            if not r['versiontable'][VERSION_KEY['violet']] or not AO.masks(r):
                continue
            areas = {int(a) for a in r['area'].replace('.', ',').split(',') if a}
            if areas and area_no not in areas:
                continue
            if not any(r.get(f'biome{i}') == biome and r.get(f'lotvalue{i}') for i in range(1, 11)):
                continue
            lo, hi = max(low, r['minlevel']), min(high, r['maxlevel'])
            meds = [m for m in AO.point_medium(biome, substance) if r['enabletable'][m]]
            if lo > hi or not meds:
                continue
            key = (r['devid'], r['formno'])
            s = sp[key]
            s['points'] += 1
            s['levels'] = [min(s['levels'][0], lo), max(s['levels'][1], hi)]
            s['mask'] = AO.masks(r)
            s['group'] = {k: r[k] for k in group_keys}
            s['medium'] |= set(meds)
    rows = sorted(({'species': SPECIES.get(str(d), {}).get('name', d), 'form': f, 'when': label(v['mask']) if v['mask'] != 15
                    else 'any time', 'mask': v['mask'], 'levels': v['levels'], 'points': v['points'],
                    'group': v['group'], 'medium': sorted(v['medium'])} for (d, f), v in sp.items()),
                  key=lambda r: -r['points'])
    Path('D:/Games/Paldea/temp/xt/poco-wild.json').write_text(json.dumps({'points_near': near, 'rows': rows}, indent=1))
    print('points near path:', near, '| group fields:', group_keys)
    for r in rows[:20]:
        print(f"{r['species']:12s} f{r['form']} {r['when']:10s} Lv{r['levels'][0]}-{r['levels'][1]} pts {r['points']:4d} "
              f"{r['medium']} {r['group']}")


if __name__ == '__main__':
    main()
