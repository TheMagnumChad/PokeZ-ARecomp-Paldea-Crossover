"""XT round 11 review of xt-wild-paldea-02 against Violet + Compass. Static. Outputs in D:/Games/Paldea/temp/xt/:
  cap-preview.tsv   Poco Path (2480,-940) and South Province (Area One)'s densest 50 m circle, N = 15/30/40, day 12:00 /
                    night 22:00: ours = expected alive per species under the cap (uniform refusal keeps the mix);
                    sv = SV's own mix: per Violet point within 45 m, its eligible rows' lottery shares (Compass roster,
                    AO rule), averaged, times min(15, points); ref40 = ours at N=40 (user decision 2026-12-04; stock Z-A densest 50 m = 30)
  daynight.tsv      per area: time-gated rows reachable there (Violet+Compass), and the total-variation distance
                    between the noon and night mix of our rows; top 3 printed
  placement.tsv     per area: spawner objects by medium (land / water / air from the Violet point's own medium), and
                    objects inside BB's town footprints. Every object sits at its Violet point transform (spn_bd_<ord>).
"""
import json, math, re, sys
from collections import defaultdict, Counter
from math import ceil, floor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W5R_build as w5r  # noqa: E402
import XT_cap_preview as CP  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
LAYER = PRIV / 'xt-wild-paldea-02'
T = Path('D:/Games/Paldea/temp/xt')
CAPS = (15, 30, 40)


def main():
    import AO_build_spawns as AO
    from sv_source import selected
    from W5D_build_spawns import compass_layer, source_game
    from W12_spawn_conditions import VERSION_KEY
    donor = selected(expected='violet', fixture=True)
    with source_game(donor, compass_layer(donor, donor.edition, 'compass')) as g:
        points, roster = AO.regions(g, ('paldea',))[0]['paldea']
    keys = json.loads((PRIV / 'w12/species-keys-01.json').read_text())['species']
    nm = lambda d, f=0: keys.get(str(d), {}).get('name', str(d)) + (f' f{f}' if f else '')  # noqa: E731
    place = json.loads((PRIV / 'chatgpt/BB/map-travel-01/host/place.json').read_text())
    names, towns = {}, []
    def walk(o):
        if isinstance(o, dict):
            if re.fullmatch(r'a_w\d+', str(o.get('id'))) and o.get('text'):
                names[int(o['id'][3:])] = o['text']
            if o.get('kind') not in (None, 'province') and o.get('triangles_xyz'):
                towns.append((o.get('text'), o['triangles_xyz']))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(place)
    # Violet pools per point (AO rule, all species admitted) -> SV shares
    by_biome = defaultdict(list)
    for o, r in enumerate(roster):
        if r['versiontable'][VERSION_KEY['violet']] and AO.masks(r) and not r['locationName']:
            areas = {int(a) for a in r['area'].replace('.', ',').split(',') if a}
            for i in range(1, 5):
                if r.get(f'biome{i}') and r.get(f'lotvalue{i}'):
                    by_biome[r[f'biome{i}']].append((o, r, areas, r[f'lotvalue{i}']))
    def pool(pt):
        xyz, level, (area, biome, sub) = pt
        lo, hi = max(1, ceil(level[0])), min(100, floor(level[1]))
        return [(o, r, w) for o, r, areas, w in by_biome[biome] if (not areas or area in areas)
                and max(lo, r['minlevel']) <= min(hi, r['maxlevel'])
                and any(r['enabletable'][m] for m in AO.point_medium(biome, sub))]
    def phase_ok(mask, hour):
        bit = 1 if 4 <= hour < 8 else 2 if 8 <= hour < 16 else 4 if 16 <= hour < 20 else 8
        return bool(mask & bit)
    # our objects
    files = json.loads((LAYER / 'xt-wild-paldea-02.json').read_text())['files']
    tab = {}
    for k, n in (('spawner', 'pokemon_spawner_data_array.bin'), ('encount', 'encount_data_array.bin')):
        p, = [x for x in files if x.endswith('/' + n)]
        schema, _, _ = w5r.table(k)
        tab[k] = w5r.rows_of(schema.decode((LAYER / 'romfs' / p).read_bytes(), enum_names=False))
    enc = {r['id']: (r['devNo'], r['formNo']) for r in tab['encount']}
    inv = {v: int(k) for k, v in json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map'].items()}
    objs = []
    for s in tab['spawner']:
        ents = [(e['encountDataId'], e['weight'], e.get('activationCondition')) for e in s['encountDataInfoList'] or []]
        for o in s['appearanceSpawnerObjectInfoList'] or []:
            m = re.fullmatch(r'spn_bd_(\d{14})', o['objectName'])
            if m and int(m[1]) < len(points):
                objs.append((int(m[1]), (o.get('appearanceInfo') or {}).get('maxCount') or 1, ents))
    xz = lambda ordn: (points[ordn][0][0], points[ordn][0][2])  # noqa: E731
    grid = defaultdict(list)
    for i, (ordn, _, _) in enumerate(objs):
        x, z = xz(ordn)
        grid[int(x // 50), int(z // 50)].append(i)
    def near(x, z, r):
        return [j for dx in (-1, 0, 1) for dz in (-1, 0, 1) for j in grid[int(x // 50) + dx, int(z // 50) + dz]
                if math.dist(xz(objs[j][0]), (x, z)) <= r]
    def ours(js, hour):
        mix = defaultdict(float)
        for j in js:
            _, capm, ents = objs[j]
            ok = [(eid, w) for eid, w, c in ents if w and CP.eligible(c, hour) and eid in enc]
            tot = sum(w for _, w in ok)
            for eid, w in ok:
                d, f = enc[eid]
                mix[nm(inv.get(d, d), f)] += capm * w / tot
        return mix
    def sv(x, z, hour):
        pts = [i for i, p in enumerate(points) if abs(p[0][0] - x) <= 45 and abs(p[0][2] - z) <= 45
               and math.dist((p[0][0], p[0][2]), (x, z)) <= 45]
        mix = defaultdict(float)
        for i in pts:
            pl = [(o, r, w) for o, r, w in pool(points[i]) if phase_ok(AO.masks(r), hour)]
            tot = sum(w for *_, w in pl)
            for o, r, w in pl:
                mix[nm(r['devid'], r['formno'])] += w / tot
        n = len(pts)
        return {k: v / n * min(15, n) for k, v in mix.items()} if n else {}
    area1 = [j for j, (ordn, _, _) in enumerate(objs) if points[ordn][2][0] == 1]
    best = max(area1, key=lambda j: sum(objs[k][1] for k in near(*xz(objs[j][0]), 50)))
    places = {'Poco Path (2480,-940)': (2480.0, -940.0), 'South Province (Area One) densest 50 m': xz(objs[best][0])}
    out = ['place\tphase\tspecies\tsv\tours_N15\tours_N30\tref_N40']
    for label, (x, z) in places.items():
        js = near(x, z, 50)
        for phase, hour in (('day', 12), ('night', 22)):
            m, s = ours(js, hour), sv(x, z, hour)
            total = sum(m.values()) or 1
            for sp in sorted(set(m) | set(s), key=lambda k: -(s.get(k, 0) + m.get(k, 0) / total * 15)):
                out.append(f'{label}\t{phase}\t{sp}\t{s.get(sp, 0):.1f}\t' +
                           '\t'.join(f'{m.get(sp, 0) * min(1, n / total):.1f}' for n in CAPS))
    (T / 'cap-preview.tsv').write_text('\n'.join(out) + '\n')
    # day/night per area
    rows_dn, per_area = ['area\tname\ttime_gated_rows\tday_night_tvd\tday_only\tnight_only'], defaultdict(list)
    for j, (ordn, _, _) in enumerate(objs):
        per_area[points[ordn][2][0]].append(j)
    gated = defaultdict(set)
    for i, pt in enumerate(points):
        for o, r, w in pool(pt):
            if AO.masks(r) != 15:
                gated[pt[2][0]].add((nm(r['devid'], r['formno']), AO.masks(r)))
    scores = []
    for a, js in sorted(per_area.items()):
        d, n = ours(js, 12), ours(js, 22)
        td, tn = sum(d.values()) or 1, sum(n.values()) or 1
        tvd = 0.5 * sum(abs(d.get(k, 0) / td - n.get(k, 0) / tn) for k in set(d) | set(n))
        do = sorted(k for k in d if k not in n)[:5]
        no = sorted(k for k in n if k not in d)[:5]
        scores.append((tvd, a))
        rows_dn.append(f"{a}\t{names.get(a, '')}\t{len(gated[a])}\t{tvd:.3f}\t{', '.join(do)}\t{', '.join(no)}")
    (T / 'daynight.tsv').write_text('\n'.join(rows_dn) + '\n')
    # placement
    def in_town(x, z):
        for label, tris in towns:
            for a, b, c in tris:
                for zz in (z, -z):
                    d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
                    if d:
                        l1 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (zz - c[2])) / d
                        l2 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (zz - c[2])) / d
                        if l1 >= 0 and l2 >= 0 and l1 + l2 <= 1:
                            return label
        return None
    pl = defaultdict(Counter)
    for ordn, _, _ in objs:
        xyz, _, (area, biome, sub) = points[ordn]
        med = AO.point_medium(biome, sub)
        pl[area]['water' if 'up_water' in med or 'underwater' in med else 'land'] += 1
        if towns and in_town(xyz[0], xyz[2]):
            pl[area]['in_town'] += 1
    rows_pl = ['area\tname\tobjects_land\tobjects_water\tin_town_footprint']
    for a in sorted(pl):
        rows_pl.append(f"{a}\t{names.get(a, '')}\t{pl[a]['land']}\t{pl[a]['water']}\t{pl[a]['in_town']}")
    (T / 'placement.tsv').write_text('\n'.join(rows_pl) + '\n')
    print('towns with footprints:', len(towns))
    for label in places:
        print(label, '|', '; '.join(l.split('\t', 2)[2] for l in out if l.startswith(label) and '\tday\t' in l)[:420])
    for tvd, a in sorted(scores, reverse=True)[:3]:
        print(f'day/night differs most: area {a} {names.get(a, "")} tvd {tvd:.2f}')
    print('area 1 gated rows:', sorted(gated[1]), '| placement totals:', dict(sum(pl.values(), Counter())))


if __name__ == '__main__':
    main()


def capacity(points_xz=(('Cabo Poco court', 2521.1, -729.3), ('Poco Hill QA landing', 2299.0, -865.0),
                        ('Poco Path', 2480.0, -940.0)), layer=LAYER, r=50.0):
    """Uncapped capacity (sum of appearance maxCount) within r of each place, from the layer's transforms."""
    files = json.loads((layer / f'{layer.name}.json').read_text())['files']
    tab = {}
    for k, n in (('spawner', 'pokemon_spawner_data_array.bin'), ('transform', 'pokemon_spawner_transform_array.bin')):
        p, = [x for x in files if x.endswith('/' + n)]
        schema, _, _ = w5r.table(k)
        tab[k] = w5r.rows_of(schema.decode((layer / 'romfs' / p).read_bytes(), enum_names=False))
    pos = {t['Name']: (t['Position']['X'], t['Position']['Y'], t['Position']['Z']) for t in tab['transform']}
    objs = [(pos[o['objectName']], (o.get('appearanceInfo') or {}).get('maxCount') or 1)
            for s in tab['spawner'] for o in s['appearanceSpawnerObjectInfoList'] or [] if o['objectName'] in pos]
    return {lbl: sum(m for p, m in objs if p[1] > -500 and math.dist((p[0], p[2]), (x, z)) <= r)
            for lbl, x, z in points_xz}
