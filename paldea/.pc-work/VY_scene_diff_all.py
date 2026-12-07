"""VY: all-Paldea SV scene classes (crawl cache scene-diff-sv-all.json, VY_all_jobs.py crawl) with per-class totals,
route share (six route tiles + Cabo Poco t01 / Los Platos t02) and the route table's port status
(scene-diff-route.tsv). Extra classes that only occur off the route are matched first.
Output D:/Games/Paldea/temp/vy/scene-diff-all.tsv. Usage: VY_scene_diff_all.py
"""
import collections, csv, json, re
from pathlib import Path

import VY_scene_diff_table as T

D = Path('D:/Games/Paldea/temp/vy')
ROUTE = {'04_01', '05_01', '04_02', '05_02', '04_03', '05_03'}
EXTRA = [   # off-route classes (scene folder / root name); first match wins, before the route rules
    ('Team Star bases (dan_*)', r'/dan_|world_dan_battle'),
    ('gym tests / gym props (gym_*)', r'/gym_'),
    ('Titan arenas + walls (nushi)', r'nushi|Nushi'),
    ('cave entrances', r'world_cave_entrance'),
    ('story sub-events (s1/s2 sub, side)', r'/s[12]_(sub|side)'),
    ('invisible walls', r'invisible_wall'),
    ('effect areas (env particles by area)', r'/effect_area|/env_area|world_effect_|effect_field_resident'),
    ('world environment points', r'world_environment_'),
    ('sound areas (w*_sound)', r'/w\d+_sound_'),
    ('navmesh / outdoor resident', r'outdoor_navmesh|outdoor_resident'),
    ('base objects', r'/base_object_'),
    ('totter prohibit volumes', r'prohibittotter'),
]


def classify(r):
    hay = ' '.join([r['scene'], r['name']])
    for name, pat in EXTRA:
        if re.search(pat, hay):
            return name
    return T.classify(r)


def main():
    rows = json.loads((D / 'scene-diff-sv-all.json').read_text())['rows']
    status = {}
    for x in csv.DictReader(open(D / 'scene-diff-route.tsv', encoding='utf-8'), delimiter='\t'):
        status.setdefault(x['class'], x['status'])
    tot, route, tiles, towns = collections.Counter(), collections.Counter(), collections.defaultdict(set), collections.defaultdict(set)
    for r in rows:
        c = classify(r); tot[c] += 1
        on = r['tile'] in ROUTE or re.search(r'town_t0[12]_', r['scene'])
        route[c] += bool(on); tiles[c].add(r['tile'])
        m = re.search(r'town_(c\d\d|t\d\d)', r['scene'])
        if m:
            towns[c].add(m.group(1))
    out = []
    for c, n in tot.most_common():
        out.append([c, n, route[c], n - route[c], len(tiles[c]), ','.join(sorted(towns[c])),
                    status.get(c, 'NOT ON ROUTE: unreviewed' if not route[c] else 'route: see table')])
    with open(D / 'scene-diff-all.tsv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter='\t'); w.writerow(['class', 'sv_roots', 'route', 'off_route', 'tiles', 'towns', 'route_status']); w.writerows(out)
    for o in out:
        print(f'{o[0][:46]:46} {o[1]:5} route {o[2]:4} off {o[3]:5} {o[6][:28]}')


if __name__ == '__main__':
    main()
