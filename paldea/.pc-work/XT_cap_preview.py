"""XT round 10: expected wild Pokemon alive near the player at cap N = 15/25/40, day (12:00) and night (22:00),
from xt-wild-paldea-01's rows. Static; expected values, not a simulation.

Per spawner object within R = 50 m of the place: capacity = appearanceInfo.maxCount; its species mix = the spawner's
encounter entries eligible at the hour (AO conditions: force = always, time_noon_condition = 04-20, time_night_condition
= 20-04, time_current_condition op 8 = OR of [start, end] hour spans) weighted by entry weight. Uncapped expected count
of a species = sum(capacity x weight share); at cap N every species scales by min(1, N / total capacity) (the cap
refuses spawns uniformly, so the mix is kept). Places: South Province (Area One)'s densest 50 m circle, and Poco Path
at (2480, -940) between Cabo Poco and Los Platos (inferred centre of the path).
Output D:/Games/Paldea/temp/xt/cap-preview.tsv + a short print.
"""
import json, math, re, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W5R_build as w5r  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
LAYER = PRIV / 'xt-wild-paldea-01'
CAPS, HOURS, R = (15, 25, 40), {'day': 12, 'night': 22}, 50.0


def eligible(cond, hour):
    if not cond:
        return True
    names = json.dumps(cond)
    if 'time_noon_condition' in names:
        return 4 <= hour < 20
    if 'time_night_condition' in names:
        return not 4 <= hour < 20
    spans = re.findall(r'"param": \["(\d+)", "(\d+)"\]', names)
    if spans:
        return any(int(a) <= hour <= int(b) for a, b in spans)
    return True


def main():
    files = json.loads((LAYER / 'xt-wild-paldea-01.json').read_text())['files']
    tab = {}
    for k, n in (('spawner', 'pokemon_spawner_data_array.bin'), ('transform', 'pokemon_spawner_transform_array.bin'),
                 ('encount', 'encount_data_array.bin')):
        p, = [x for x in files if x.endswith('/' + n)]
        schema, _, _ = w5r.table(k)
        tab[k] = w5r.rows_of(schema.decode((LAYER / 'romfs' / p).read_bytes(), enum_names=False))
    pos = {r['Name']: (r['Position']['X'], r['Position']['Z']) for r in tab['transform'] if r['Name'].startswith('spn_b')}
    enc = {r['id']: (r['devNo'], r['formNo']) for r in tab['encount']}
    keys = json.loads((PRIV / 'w12/species-keys-01.json').read_text())['species']
    inv = {v: int(k) for k, v in json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map'].items()}
    name = lambda dev, form: keys.get(str(inv.get(dev, dev)), {}).get('name', str(dev)) + (f' f{form}' if form else '')  # noqa
    objs = []
    for s in tab['spawner']:
        ents = [(e['encountDataId'], e['weight'], e.get('activationCondition')) for e in s['encountDataInfoList'] or []]
        for o in s['appearanceSpawnerObjectInfoList'] or []:
            if o['objectName'] in pos:
                objs.append((pos[o['objectName']], (o.get('appearanceInfo') or {}).get('maxCount') or 1, ents))
    # South Province (Area One) = Violet encounter area_no 1 of the object's own Compass AO point
    import AO_build_spawns as AO
    from sv_source import selected
    from W5D_build_spawns import compass_layer, source_game
    donor = selected(expected='violet', fixture=True)
    with source_game(donor, compass_layer(donor, donor.edition, 'compass')) as g:
        points = AO.regions(g, ('paldea',))[0]['paldea'][0]
    area1 = {(round(p[0][0], 2), round(p[0][2], 2)) for p in points if p[2][0] == 1}
    inside = lambda x, z: (round(x, 2), round(z, 2)) in area1  # noqa: E731
    grid = defaultdict(list)
    for i, (p, _, _) in enumerate(objs):
        grid[int(p[0] // 50), int(p[1] // 50)].append(i)
    def near(x, z):
        return [j for dx in (-1, 0, 1) for dz in (-1, 0, 1) for j in grid[int(x // 50) + dx, int(z // 50) + dz]
                if math.dist(objs[j][0], (x, z)) <= R]
    best = max((sum(objs[j][1] for j in near(*p)), p) for p, _, _ in objs if inside(*p))
    places = {'South Province (Area One), densest 50 m': best[1], 'Poco Path (2480, -940)': (2480.0, -940.0)}
    out = ['place\tphase\tcap\tspecies\texpected_alive']
    for label, (x, z) in places.items():
        js = near(x, z)
        for phase, hour in HOURS.items():
            mix = defaultdict(float)
            for j in js:
                _, capm, ents = objs[j]
                ok = [(eid, w) for eid, w, c in ents if w and eligible(c, hour) and eid in enc]
                tot = sum(w for _, w in ok)
                for eid, w in ok:
                    mix[name(*enc[eid])] += capm * w / tot
            total = sum(mix.values())
            print(f'{label} {phase}: uncapped {total:.0f}', end='')
            for n in CAPS:
                f = min(1.0, n / total) if total else 0
                top = sorted(mix.items(), key=lambda kv: -kv[1])
                for sp, v in top:
                    out.append(f'{label}\t{phase}\t{n}\t{sp}\t{v * f:.1f}')
                print(f' | N={n}: ' + ', '.join(f'{sp} {v * f:.1f}' for sp, v in top[:5]), end='')
            print()
    Path('D:/Games/Paldea/temp/xt/cap-preview.tsv').write_text('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
