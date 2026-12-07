"""XT round 9: wild load per Violet Paldea area for the perf work -> D:/Games/Paldea/temp/xt/wild-load.tsv. Static.

Per spawner object (spn_bd_<point>, xt-wild-paldea-01): its Violet point (Compass AO points: xyz, area_no) and its
Z-A appearanceInfo.maxCount. Per area:
  za_max_50m  heaviest 50 m disc (Z-A spawner outer trigger radius, inferred from the stock capsule): sum of maxCount of
              every object within 50 m of an object in the area = most Pokemon Z-A can keep alive around the player
              there with our rows (no global wild cap exists in Z-A data; the job reach is 60 m)
  sv_max      SV's own ceiling there: Violet object_generation_range EncountPokemon maxGenerationNum 15 inside the
              25-40 m ring / 45 m destroy, i.e. min(15, objects within 45 m)
Columns: area, label (South Province (Area One) etc.: BB place.json text for a_wNN), points, za_max_50m, sv_max, za_over_sv, heavy (top 10).
Usage: XT_wild_load.py
"""
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W5R_build as w5r  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
LAYER = PRIV / 'xt-wild-paldea-01'
OUT = Path('D:/Games/Paldea/temp/xt/wild-load.tsv')


def main():
    import AO_build_spawns as AO
    from sv_source import selected
    from W5D_build_spawns import compass_layer, source_game
    from W9_archive import Game
    from W9_flat import Schema
    donor = selected(expected='violet', fixture=True)
    with source_game(donor, compass_layer(donor, donor.edition, 'compass')) as g:
        d, _ = AO.regions(g, ('paldea',))
    points = d['paldea'][0]
    # Violet main areas a_w01..a_w27 = encounter area_no 1..27; English names from BB's decoded place labels
    place = json.loads((PRIV / 'chatgpt/BB/map-travel-01/host/place.json').read_text())
    rows = place if isinstance(place, list) else next(v for v in place.values() if isinstance(v, list))
    labels = {int(r['id'][3:]): r['text'] for r in rows if isinstance(r, dict) and re.fullmatch(r'a_w\d+', str(r.get('id')))}
    files = json.loads((LAYER / 'xt-wild-paldea-01.json').read_text())['files']
    p, = [x for x in files if x.endswith('/pokemon_spawner_data_array.bin')]
    schema, _, _ = w5r.table('spawner')
    objs = []
    for row in w5r.rows_of(schema.decode((LAYER / 'romfs' / p).read_bytes(), enum_names=False)):
        for o in row['appearanceSpawnerObjectInfoList'] or []:
            m = re.fullmatch(r'spn_bd_(\d{14})', o['objectName'])
            if m and int(m[1]) < len(points):
                xyz, _, (area, _, _) = points[int(m[1])]
                objs.append((xyz, area, (o.get('appearanceInfo') or {}).get('maxCount', 1) or 1))
    grid = defaultdict(list)
    for i, (xyz, _, _) in enumerate(objs):
        grid[int(xyz[0] // 50), int(xyz[2] // 50)].append(i)

    def near(i, r):
        x, _, z = objs[i][0]
        gx, gz = int(x // 50), int(z // 50)
        out = []
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                out += [j for j in grid[gx + dx, gz + dz] if math.dist(objs[j][0], objs[i][0]) <= r]
        return out

    per = defaultdict(lambda: {'points': 0, 'za': 0, 'sv': 0})
    for i, (_, area, _) in enumerate(objs):
        a = per[area]
        a['points'] += 1
        a['za'] = max(a['za'], sum(objs[j][2] for j in near(i, 50)))
        a['sv'] = max(a['sv'], min(15, len(near(i, 45))))
    heavy = sorted(per, key=lambda a: -per[a]['za'])[:10]
    lines = ['area\tlabel\tpoints\tza_max_50m\tsv_max\tza_over_sv\theavy']
    for a in sorted(per):
        v = per[a]
        lines.append(f"{a}\t{labels.get(a, '')}\t{v['points']}\t{v['za']}\t{v['sv']}\t{v['za'] - v['sv']}\t"
                     f"{'TOP10' if a in heavy else ''}")
    OUT.write_text('\n'.join(lines) + '\n')
    print(len(objs), 'objects,', len(per), 'areas ->', OUT)
    for a in heavy:
        print(f"  area {a} {labels.get(a, '')}: Z-A {per[a]['za']} alive in 50 m vs SV {per[a]['sv']}")


if __name__ == '__main__':
    main()
