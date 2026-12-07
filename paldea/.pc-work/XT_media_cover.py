"""XT round 35: share of SV's Paldea spawn points (Compass, cached r29-paldea-compass-points.pkl, 62,133 points) that get
a non-empty Violet pool, split by class, under the OLD rules (AO as built for wrlv-03 -> xt-wild-paldea-02/03c,
xt-city-spawns-06) and the NEW rules (XT_ao_rules water + named locations with the r35 polygons -> -04 chain twin).
Classes (INFERRED biome names, pkNX SV enum order: 8 river, 9 lake, 10 sea, 11 underground, 13 cave, 22 cave water):
  water = a point whose medium (new rules) includes underwater/up_water; cave = biome 11, 13 or 22; land = the rest.
Covered = the point's pool holds at least one WATER-ONLY row (up_water/underwater, no land/air medium): every point has
some pool (land/air rows), so that is the measure that matters for water dwellers.
Output: one JSON line + D:/Games/Paldea/temp/xt/r35-media-cover.json
"""
import json, pickle, sys, types
from collections import Counter, defaultdict
from math import ceil, floor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
XT = Path('D:/Games/Paldea/temp/xt')
CAVE = {11, 13, 22}


def main():
    import AO_build_spawns as AO
    from W12_spawn_conditions import VERSION_KEY
    pts, ro = pickle.loads((XT / 'r29-paldea-compass-points.pkl').read_bytes())
    index = defaultdict(list)
    for o, r in enumerate(ro):
        if not r['versiontable'][VERSION_KEY['violet']] or not AO.masks(r):
            continue
        areas = frozenset(int(a) for a in r['area'].replace('.', ',').split(',') if a) if r['area'] else frozenset()
        for i in range(1, 5):
            if r[f'lotvalue{i}'] > 0:
                index[r[f'biome{i}']].append((o, r, areas, r['devid'], r['formno'], r[f'lotvalue{i}'], None))
    old_pool = AO.pool_at
    def wet(pool):          # a row that can ONLY appear in water (no land/air medium): the water dwellers
        for e in pool:
            t = ro[e[0]]['enabletable']
            if (t.get('up_water') or t.get('underwater')) and not (t.get('land') or t.get('air1') or t.get('air2')):
                return True
        return False
    old = [wet(old_pool(index, *sel, max(1, ceil(lv[0])), min(100, floor(lv[1])))[0]) for xyz, lv, sel in pts]
    src = (HERE / 'XT_ao_rules.py').read_text(encoding='utf-8').replace(
        "POLY = XT / 'r29-paldea-locations.json'", "POLY = XT / 'r35-paldea-locations.json'")
    R = types.ModuleType('XT_ao_rules_cover'); R.__file__ = str(HERE / 'XT_ao_rules.py')
    exec(compile(src.replace("if __name__ == '__main__':", 'if False:'), R.__name__, 'exec'), R.__dict__)
    LOC = R.apply_rules(AO)
    known = frozenset(LOC.areas)
    out = defaultdict(Counter)
    for (xyz, lv, sel), was in zip(pts, old):
        biome, substance = sel[1], sel[2]
        cls = 'cave' if biome in CAVE else 'water' if 'underwater' in AO.point_medium(biome, substance) else 'land'
        now = wet(AO.pool_at(index, *sel, LOC.containing(xyz[0], xyz[2]) & known,
                             max(1, ceil(lv[0])), min(100, floor(lv[1])))[0])
        c = out[cls]
        c['points'] += 1; c['old_covered'] += was; c['new_covered'] += now
    rep = {k: {**v, 'old_share': round(v['old_covered'] / v['points'], 3), 'new_share': round(v['new_covered'] / v['points'], 3)}
           for k, v in out.items()}
    (XT / 'r35-media-cover.json').write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


if __name__ == '__main__':
    main()
