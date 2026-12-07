"""XT round 31: xt-city-spawns-dk4 / -db4 = XT_city_spawns_dlc2 (dk2/db2) + river and lake water inside DLC towns.

Round 30 (XT_round30.md section 5): Mossui's brown band is its river. The DLC ground indexes have no water collider, so
v3's water rule (no surface / below the sea plane) found nothing and the steep banks read as cliffs.
Rule: water level of a town = median y of the region's SV/Compass points whose substance is one of W5D's measured
water substances for the region (W5D_spawn_plan.json water_substances: Kitakami [21]) inside the town's bounding box
+ 20 m; needs >= 3 such points and must lie >= 1.5 m below the town's median street, else the town has no inland water
(Blueberry's plaza 'water' points sit at street level). After v3's classify (and -05's stamp_water), every non-street
cell (building/slope class: the channel and its steep banks) whose LOWEST collider surface is at or below level + 0.5 m
becomes water (bridges and streets stay walkable), and walkable cells within 3 m of it become water's edge (v3's R_EDGE), where the
'water' kind places its spots.
Usage: XT_city_spawns_dlc3.py kitakami|blueberry    (rebuilds dk4/db4 + their radius-80 twins)
"""
import json, math, statistics, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XT_city_spawns4 as C4  # noqa: E402
import XT_city_spawns5 as C5  # noqa: E402
import XT_city_spawns_dlc as D  # noqa: E402
import XT_city_spawns_dlc2 as D2  # noqa: E402

D.REG['kitakami']['out'] = 'xt-city-spawns-dk4'
D.REG['blueberry']['out'] = 'xt-city-spawns-db4'
EDGE = 3.0


def levels(region):
    import AO_build_spawns as AO
    import XT_wild_towns as XTS
    from sv_source import selected
    from W5D_build_spawns import compass_layer, source_game
    plan = json.loads((D.W5D / 'W5D_spawn_plan.json').read_text())
    subs = set(plan['regions'][region]['water_substances'])
    d = selected(expected='violet', fixture=True)
    with source_game(d, compass_layer(d, d.edition, 'compass')) as g:
        pts, _ = AO.regions(g, ('paldea',))[0]['paldea']          # D.setup made 'paldea' mean this region
    out = {}
    for t, (name, tris) in XTS.footprints().items():
        xs = [v[0] for tr in tris for v in tr]; zs = [v[2] for tr in tris for v in tr]
        ys = [xyz[1] for xyz, lv, (a, b, s) in pts if s in subs and min(xs) - 20 <= xyz[0] <= max(xs) + 20
              and min(zs) - 20 <= xyz[2] <= max(zs) + 20]
        out[name] = round(statistics.median(ys), 2) if len(ys) >= 3 else None
        print('water level', name, out[name], 'from', len(ys), 'points, substances', sorted(subs))
    return out


def wrap_stamp(level_of):
    orig = C5.stamp_water

    def stamp(feat, cells, cell, name):
        feat = orig(feat, cells, cell, name)
        lv = level_of.get(name)
        if lv is None:
            return feat
        import XU_ground
        grounds = sorted(c[2] for c in cells.values() if c[2] is not None)
        street = grounds[len(grounds) // 2] if grounds else None
        if street is None or lv > street - 1.5:      # 'water' points at street level (plazas): not a river or lake
            print(name, 'water level', lv, 'not below street', street, '- no inland water')
            return feat
        water = set()
        for k, c in cells.items():                  # channel cells: not walkable street, lowest surface at water level
            if feat.get(k) in ('building', 'slope', 'water'):
                low = min((h for h, _ in XU_ground.surfaces(c[0], c[1], 0.0, 3000.0)), default=None)
                if low is not None and low <= lv + 0.5:
                    water.add(k)
        for k in water:
            feat[k] = 'water'
        n = int(math.ceil(EDGE / cell))
        for k in list(feat):
            if feat[k] in ('street', 'streetmiddle', 'open', 'wall', 'raised', 'doorband', 'tree') and any(
                    (k[0] + a, k[1] + b) in water for a in range(-n, n + 1) for b in range(-n, n + 1)
                    if math.hypot(a, b) * cell <= EDGE):
                feat[k] = 'wateredge'
        print(name, 'water cells', len(water), 'edge cells', sum(f == 'wateredge' for f in feat.values()))
        return feat
    C5.stamp_water = stamp


if __name__ == '__main__':
    region = sys.argv[1]
    r, SN = D.setup(region)
    C4.SUBS.extend(D2.FIX)
    assert not (D.PRIV / r['out']).exists(), r['out']
    D.pools(region)
    wrap_stamp(levels(region))
    C5.module().main()
    D.finish(region, r, SN)
    SN.main(r['out'], r['out'] + 'k2', 80.0)
