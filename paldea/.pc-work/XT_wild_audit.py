"""XT round 7: row-by-row fidelity audit of a wild layer's added spawns against Violet (stock roster: the merge's AO input is ao-spawn-02-violet-f3).

For every added `id_spn_bd_<point>` spawner: Violet point (xyz, level band, area, biome, substance) -> the pool AO's
rule gives (AO.pool_at over the Compass roster, all species admitted) vs the spawner's encounter entries (row set and
weights = Violet lotvalue for that biome). For every added `ect_bd_<row>_<lo>_<hi>` encounter: species/form vs the
roster row (through the >1010 remap), levels inside the row's and point's band, sex (Violet sex 0 = random -> Z-A
-1), time condition vs Violet's timetable (AO.time_blocks), weather (Violet has none -> 0). Z-A-only fields (shiny
`rare`, `tokusei`, `seikaku`, alpha `oyabunProbability`/`oyabunAdditionalLevel`, IV/EV, moves, item) are compared
with the distribution of Z-A's own stock wild rows. Output D:/Games/Paldea/temp/xt/wild-audit.json + counts.
Usage: XT_wild_audit.py LAYER_JSON
"""
import json, re, sys
from collections import Counter, defaultdict
from math import ceil, floor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import AO_build_spawns as AO  # noqa: E402
import W5R_build as w5r  # noqa: E402
from W12_spawn_conditions import VERSION_KEY  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
COMPASS = False
ZA_ONLY = ('rare', 'tokusei', 'seikaku', 'oyabunProbability', 'oyabunAdditionalLevel', 'talentScale', 'talentVNum',
           'wazaList', 'holdItem', 'itemDropInfoList')


def norm(v):
    """Decoded tables fill flatbuffer defaults (op 0, param null) that AO's dicts omit."""
    if isinstance(v, dict):
        return {k: norm(x) for k, x in v.items() if not ((k == 'op' and x == 0) or x is None)}
    if isinstance(v, list):
        return [norm(x) for x in v]
    return v


def violet():
    from sv_source import selected
    from W5D_build_spawns import compass_layer, source_game
    donor = selected(expected='violet', fixture=True)   # launcher pair validation fails today (as RM --fixture)
    # The merged overlay's bd rows are stock-Violet AO ordinals (ect_bd_062 = Hoppip = stock row 62; Compass is 59)
    layer = compass_layer(donor, donor.edition, 'compass') if COMPASS else None
    with source_game(donor, layer) as game:
        data, _ = AO.regions(game, ('paldea',))
    return data['paldea']


def tables(layer_json):
    j = Path(layer_json)
    files = json.loads(j.read_text())['files']
    out = {}
    for key, name in (('spawner', 'pokemon_spawner_data_array.bin'), ('encount', 'encount_data_array.bin')):
        schema, stock, _ = w5r.table(key)
        path, = [p for p in files if p.endswith('/' + name)]
        rows = w5r.rows_of(schema.decode((j.parent / 'romfs' / path).read_bytes(), enum_names=False))
        sk = {r['id'] for r in w5r.rows_of(stock)}
        out[key] = ([r for r in rows if r['id'] not in sk], [r for r in w5r.rows_of(stock)])
    return out


def main(layer_json):
    points, roster = violet()
    remap = json.loads((PRIV / 'w12/species-remap-01.json').read_text())['map']
    t = tables(layer_json)
    enc_added, enc_stock = t['encount']
    spn_added, _ = t['spawner']
    enc = {r['id']: r for r in enc_added}
    issues = defaultdict(list)
    # Z-A stock defaults for the Z-A-only fields
    za = {f: Counter(json.dumps(r.get(f), sort_keys=True) for r in enc_stock).most_common(3) for f in ZA_ONLY}
    ours = {f: Counter(json.dumps(r.get(f), sort_keys=True) for r in enc_added).most_common(3) for f in ZA_ONLY}
    for r in enc_added:
        m = re.fullmatch(r'ect_bd_(\d+)_(\d+)_(\d+)', r['id'])
        if not m:
            issues['encount_id_unparsed'].append(r['id'])
            continue
        row = roster[int(m[1])]
        slot = remap.get(str(row['devid']), row['devid'])
        if (r['devNo'], r['formNo']) != (slot, row['formno']):
            issues['species_form'].append((r['id'], r['devNo'], r['formNo'], slot, row['formno']))
        lo, hi = int(m[2]), int(m[3])
        if (r['minLevel'], r['maxLevel']) != (lo, hi) or lo < row['minlevel'] or hi > row['maxlevel']:
            issues['levels'].append((r['id'], r['minLevel'], r['maxLevel'], row['minlevel'], row['maxlevel']))
        want_sex = -1 if row['sex'] == 0 else row['sex'] - 1
        if r['sex'] != want_sex:
            issues['sex'].append((r['id'], r['sex'], row['sex']))
    for s in spn_added:
        objs = [o['objectName'] for o in s.get('appearanceSpawnerObjectInfoList') or []]
        ords = [int(o[7:]) for o in objs if re.fullmatch(r'spn_bd_\d{14}', o)]
        if not ords:
            continue
        if ords[0] >= len(points):
            issues['point_out_of_range'].append((s['id'], ords[0]))
            continue
        xyz, level, (area_no, biome, substance) = points[ords[0]]   # AO groups points of one pool key
        low, high = max(1, ceil(level[0])), min(100, floor(level[1]))
        want = {}
        for ordinal, r in enumerate(roster):
            if not r['versiontable'][VERSION_KEY['violet']] or not AO.masks(r) or r['locationName']:
                continue
            areas = {int(a) for a in r['area'].replace('.', ',').split(',') if a}
            if areas and area_no not in areas:
                continue
            w = next((r[f'lotvalue{i}'] for i in range(1, 5) if r.get(f'biome{i}') == biome), 0)
            if not w or max(low, r['minlevel']) > min(high, r['maxlevel']):
                continue
            if not any(r['enabletable'][x] for x in AO.point_medium(biome, substance)):
                continue
            want[ordinal] = (w, AO.masks(r))
        got = {}
        for e in s.get('encountDataInfoList') or []:
            mm = re.fullmatch(r'ect_bd_(\d+)_\d+_\d+', e['encountDataId'])
            if mm:
                got[int(mm[1])] = (e['weight'], e.get('activationCondition'), e.get('appearedWeatherCondition'),
                                   e.get('appearedTimeCondition'))
        missing, extra = set(want) - set(got), set(got) - set(want)
        if missing:
            issues['pool_rows_missing'].append((s['id'], sorted(missing)[:8]))
        if extra:
            issues['pool_rows_extra'].append((s['id'], sorted(extra)[:8]))
        for o in set(want) & set(got):
            if got[o][0] != want[o][0]:
                issues['weight'].append((s['id'], o, got[o][0], want[o][0]))
            cond = AO.time_blocks(want[o][1], roster[o]['flagName'])[0]
            if norm(got[o][1]) != norm(cond):
                issues['time_condition'].append((s['id'], o, want[o][1]))
            if got[o][2] not in (0, None):
                issues['weather'].append((s['id'], o, got[o][2]))
        ai = [o.get('appearanceInfo') for o in s.get('appearanceSpawnerObjectInfoList') or []]
        if any(a != {'minCount': 1, 'maxCount': 1} for a in ai):
            issues['appearance_not_single'].append((s['id'], ai[:2]))
    summary = {k: len(v) for k, v in issues.items()}
    Path('D:/Games/Paldea/temp/xt/wild-audit.json').write_text(json.dumps(
        {'counts': summary, 'za_stock_defaults': za, 'layer_values': ours,
         'examples': {k: v[:12] for k, v in issues.items()}}, indent=1, default=str))
    print('added encounters', len(enc_added), 'added spawners', len(spn_added), 'issues', summary)
    for f in ZA_ONLY:
        if za[f][0][0] != ours[f][0][0]:
            print(f'  Z-A field {f}: stock mode {za[f][0][0][:40]} vs layer {ours[f][0][0][:40]}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
