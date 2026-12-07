"""Stage one DT settlement or the union of the sealed individual layers."""
import argparse
from collections import defaultdict
import json
import math

import DT_town_npcs as dt


# Source town code and the independent human census for the counts fixture.
PALDEA = {
    'cabo-poco': ('t01', 2), 'los-platos': ('t02', 22), 'cortondo': ('t03', 34),
    'artazon': ('t04', 79), 'porto-marinada': ('t05', 66), 'medali': ('t06', 60),
    'zapapico': ('t07', 37), 'montenevera': ('t08', 20), 'alfornada': ('t09', 37),
    'cascarrafa': ('c02', 133), 'levincia': ('c03', 150), 'mesagoza-exterior': ('c01', 4),
}
KITAKAMI, TERARIUM = 'p1_dk1v', 'p1_db2v'
RECEIPTS = {KITAKAMI: 'fixture-sv-v3-1e32385be9c12aa39f26',
            TERARIUM: 'fixture-sv-v3-c6af421de71a70e9c575'}
# Exact SV actor-name families in the DR appearance census. Biome groups 02+
# are field encounters outside the plazas. The Mossui nurse is a nested actor.
DLC = {
    'mossui': (KITAKAMI, ('village_', 'pokecen_woman'), 47),
    'kitakami-hall': (KITAKAMI, ('shrine_',), 50),
    'loyalty-plaza': (KITAKAMI, ('tomokko_shrine_',), 4),
    'woods-camp': (KITAKAMI, ('s1_side02_0030_sazare',), 1),
    'central-plaza': (TERARIUM, ('dome_center_00_',), 44),
    'canyon-plaza': (TERARIUM, ('dome_valley_01_',), 7),
    'coastal-plaza': (TERARIUM, ('dome_tropical_01_',), 12),
    'polar-plaza': (TERARIUM, ('dome_iceSea_01_',), 9),
    'savanna-plaza': (TERARIUM, ('dome_savannah_01_',), 7),
}
TOWNS = tuple(PALDEA) + tuple(DLC)


def area_code(town):
    return (dt.AREA, PALDEA[town][0]) if town in PALDEA else (DLC[town][0], town.replace('-', '_'))


def label(town):
    return 'dt-' + town + ('-a02' if town == 'cortondo' else '-a01')


def records(town):
    area, code = area_code(town)
    if town in PALDEA:
        return dt.records(code)
    receipt = dt.ROOT.parent / 'DR/dlc-01/layers' / area / RECEIPTS[area] / 'layer.json'
    plan = json.loads(receipt.read_bytes())['plan']
    if plan['sv_identity'] != dt.za.SV_SOURCE.identity() or plan['area'] != area:
        raise ValueError('DLC census belongs to a different source')
    by_scene = defaultdict(dict)
    for h in plan['appearance_holders']:
        if h['name'].startswith(DLC[town][1]):
            trail = tuple(h['node'])
            if trail in by_scene[h['scene']]:
                raise ValueError('Duplicate DR source path')
            by_scene[h['scene']][trail] = h
    out = []
    for path, raw in dt.towns._violet(sorted(by_scene)).items():
        scene = dt.sw.parse(raw)
        wanted = by_scene[path]
        for i in sorted({node[0] for node in wanted}):
            for rec in dt.humans(scene['objects'][i]):
                trail = (i, *rec['node'])
                if trail not in wanted:
                    continue
                h = wanted.pop(trail)
                if (rec['descriptor'], rec['appearance']) != (h['descriptor'], h['appearance']) or math.dist(rec['xyz'], h['xyz']) > .001:
                    raise ValueError('Live source disagrees with DR appearance or world position')
                key = dt.digest(f'{area}/{path}/{trail}'.encode())[:13]
                out.append(dict(rec, name=h['name'], area=area, town=code, ordinal=i, scene=path,
                                id='npc_dt_'+key, spawner='spawner_dt_'+key))
        if wanted:
            raise ValueError('DR holder missing from selected scene')
    if len(out) != DLC[town][2]:
        raise ValueError(f'Incomplete {town} census')
    return out


def stage(town, release):
    if town != 'combined':
        area, code = area_code(town)
        return dt.stage(release, records(town), {area: [code]})
    source, areas = [], defaultdict(list)
    for name in TOWNS:
        individual = label(name)
        receipt = dt.check(individual)
        folder = dt.release_dir(individual)
        area, code = area_code(name)
        areas[area].append(code)
        rows = records(name)
        mapped, pending, _ = dt.resolve(rows)
        for key, current in [('placements', mapped), ('pending', pending)]:
            sealed = json.loads(dt.checked(folder, key+'.json', receipt[key]))
            if json.loads(json.dumps(current)) != sealed:
                raise ValueError(f'Changed {name} {key} since individual stage')
        source.extend(rows)
    return dt.stage(release, source, areas)


def fixture(town, release):
    manifest = dt.check(release)
    root = dt.release_dir(release)
    rows, todos = (json.loads(dt.checked(root, name+'.json', manifest[name]))
                   for name in ('placements', 'pending'))
    for name in TOWNS if town == 'combined' else [town]:
        area, code = area_code(name)
        expected = (PALDEA[name] if name in PALDEA else DLC[name])[-1]
        info = manifest['areas'][area]
        placed = sum(r['town'] == code and r['area'] == area for r in rows)
        pending = sum(r['town'] == code and r['area'] == area for r in todos)
        assert (placed, pending) == (expected, 0), (name, placed, pending)
        assert placed == info['towns'][code]
        if placed:
            leaf, = [p for p in info['files'] if p.endswith(f'/{area}_dt_{code}.trscn')]
            scene = dt.sw.parse(dt.checked(root/area, leaf, info['files'][leaf]))
            assert len(scene['objects']) == placed
    for area, info in manifest['areas'].items():
        if not info['mapped']:
            continue
        def read(path):
            return dt.checked(root/area, path, info['files'][path])
        def table(name):
            path = dt.za.L[name]
            return dt.za.Schema(dt.za._za(path+'.bfbs')).decode(read(path+'.bin'))
        placements = sum(r['id'].startswith('npc_dt_') for g in table('placement')['values'] for r in g['root'])
        transforms = sum(r['Name'].startswith('spawner_dt_') for g in table('transform')['values'] for r in g['root'])
        assert placements == len(rows) and transforms == 9 * placements
        assert len(dt.flat._rows(read(dt.za.NPC_TALK))) - len(dt.flat._rows(dt.za._za(dt.za.NPC_TALK))) == sum(
            any(not l['condition'] for l in r['lines']) for r in rows)
        assert len(dt.za.T.rows(read(dt.za.MAP_TRIGGER))) - len(dt.za.T.rows(dt.za._za(dt.za.MAP_TRIGGER))) == sum(
            any(not l['condition'] and l['kind'] == 'talk' for l in r['lines']) for r in rows)
        count = len({(l['bank'], l['label']) for r in rows for l in r['lines']})
        for lang in dt.SV_LANG:
            prefix = f'ik_message/dat/{lang}/script/{dt.BANK}'
            assert len(dt.msg.Msg(read(prefix+'.dat'), read(prefix+'.tbl')).lines) == count
    return len(rows), len(todos)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['stage', 'fixture'])
    parser.add_argument('town', choices=[*TOWNS, 'combined'])
    parser.add_argument('--release')
    args = parser.parse_args()
    release = args.release or label(args.town)
    if args.operation == 'stage':
        stage(args.town, release)
    print(args.town, *fixture(args.town, release))
