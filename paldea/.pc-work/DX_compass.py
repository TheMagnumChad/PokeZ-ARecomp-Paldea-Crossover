"""Join W13 Compass Paldea encounter records to the SV resident town meshes and W5 row identities."""
from collections import Counter
from math import ceil, floor

import AO_build_spawns as ao
import DT_town_npcs as dt
import W5D_build_spawns as w5
from W4_collider_convert import legacy_triangles
from sv_source import compass

AREAS = 'world/scene/parts/field/resident_event/resident_area_collision_/resident_area_collision_0.trscn'
EXCLUSION = 'world/data/field/exclusion_area/exclusion_group_table/exclusion_group_table_array'
ZONE = dt.AREA+'_wild_dx01'
ZONE_LINK = f'../{dt.AREA}/sub_scene/{dt.AREA}_zone_/{dt.AREA}_zone.trscn'


def town_meshes(source):
    if source!=dt.za.SV_SOURCE:
        raise ValueError('W4Town and encounter point source must match')
    root = dt.towns._violet([AREAS])[AREAS]
    nodes = {}
    for obj in dt.sw.parse(root)['objects']:
        name = dt.towns.root_name(obj)
        if name.removeprefix('subarea_') not in dt.towns.TOWNS:
            continue
        path, = [p for p in dt.towns._strings(obj) if p.endswith('.trcol')]
        nodes[name] = path, dt.pose.pose(obj), 'invalid_encount_area' in dt.towns._strings(obj)
    if set(nodes) != {'subarea_' + town for town in dt.towns.TOWNS}:
        raise ValueError('Missing town collider')
    files = dt.towns._violet([p for p, _, _ in nodes.values()])
    meshes, receipts = {}, {}
    for name, (path, srt, exclusion) in nodes.items():
        triangles, info = legacy_triangles(files[path])
        if info['mode'] != 'decoded' or not triangles:
            raise ValueError(f'Cannot decode {name} collider')
        projected = []
        for triangle in triangles:
            a, b, c = [(v[0], v[2]) for v in (dt.bz.world_point([srt], p) for p in triangle)]
            if abs((b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])) > 1e-7:
                projected.append((a, b, c))
        meshes[name] = projected
        receipts[name] = dict(collider=path, sha256=dt.digest(files[path]), triangles=len(projected),
                              invalid_encount_area=exclusion)
    return w5.Locations(meshes), {'scene': dt.digest(root), 'meshes': receipts}


def project(source, admit):
    layer = compass(source)
    edition = layer.identity()['edition']
    with ao.SelectedImage(edition, source.romfs, layer) as game:
        data, provenance = ao.regions(game, ('paldea',), with_owners=True)
    for path, proof in provenance.items():
        if path.endswith('.bin'):
            body = layer.read(path)
            if body is None or dt.digest(body)!=proof['sha256']:
                raise ValueError(f'Missing Compass encounter input {path}')
    points, roster = data['paldea']
    polygons, proof = town_meshes(source)
    keys = frozenset(polygons.areas)
    index = w5.roster_index(roster, edition, admit)
    selected, ledger, withheld = [], [], Counter()
    counts = {code: [0, 0] for code in dt.towns.TOWNS}
    for i, (xyz, level, selectors) in enumerate(points):
        inside = polygons.containing(xyz[0], xyz[2])
        if not inside:
            continue
        area, biome, substance = selectors
        # Only admit named locations for which this mesh actually supplies membership.
        pool = []
        for ordinal, r, areas, locations, slot, form, weight, refusal in index[biome]:
            if areas and area not in areas:
                continue
            low, high = max(1, ceil(level[0]), r['minlevel']), min(100, floor(level[1]), r['maxlevel'])
            if low > high or not any(r['enabletable'][m] for m in ao.point_medium(biome, substance)):
                continue
            if locations and not locations & inside:
                if locations - keys:
                    withheld['unjoined_named_location'] += 1
                continue
            if refusal:
                withheld[refusal] += 1
                continue
            pool.append((ordinal, slot, form, low, high, r['sex'], weight, ao.masks(r), r['flagName']))
        for loc in inside:
            code = loc.removeprefix('subarea_')
            counts[code][0] += 1
            counts[code][1] += bool(pool)
        if pool:
            selected.append((i, xyz, selectors, tuple(pool)))
        ledger.append(dict(ordinal=i, xyz=xyz, towns=sorted(inside), pool=pool))
    policy = dt.towns._violet([EXCLUSION+'.bfbs', EXCLUSION+'.bin'])
    schema = dt.za.Schema(policy[EXCLUSION+'.bfbs'])
    def exclusions(raw):
        return {r['id']: r['content'] for r in schema.decode(raw)['values']}
    stock = exclusions(policy[EXCLUSION+'.bin'])
    changed = exclusions(layer.read(EXCLUSION+'.bin'))
    aliases = [dt.towns.scene_path('town_t07_field_streaming_'+b).replace('_0.trscn', f'_{i}.trscn')
               for b in ('m','s') for i in (0,1)]
    with ao.SelectedImage(edition, source.romfs, None) as game:
        stock_data, _ = ao.regions(game, ('paldea',))
    stock_counts = Counter(loc for xyz, _, _ in stock_data['paldea'][0]
                           for loc in polygons.containing(xyz[0], xyz[2]))
    return dict(source=source.identity(), compass=layer.identity(), inputs=provenance, geometry=proof,
                stock_counts={k: stock_counts['subarea_'+k] for k in counts},
                t07_aliases={p: layer.read(p) is not None for p in aliases},
                exclusions={k: [stock.get(k), changed.get(k)] for k in stock.keys() | changed.keys()
                            if stock.get(k) != changed.get(k)}, points=ledger, counts=counts,
                withheld=dict(withheld), w5=w5.project('dx', ZONE, 'dx01', selected), native_verified=False)


def native_files(plan):
    names = dict(area=dt.AREA, carrier='dx01', zone=ZONE, leaf=ZONE+'_pokemon_spawner',
                 base=f'{dt.za.SCN}/{dt.AREA}/sub_scene/{dt.AREA}_zone')
    zone = w5.ZoneScenes(None, scene_names=names)
    stock = {key: ao.za_table(key) for key in ao.LOGICAL}
    tables = ao.encode_tables(stock, plan['w5']) | zone.zone_tables()
    points = [(r['Name'], [r['Position'][axis] for axis in 'XYZ']) for r in plan['w5']['transform']]
    scenes = zone.files({'towns': points}, smoke=True)
    return scenes | {p:v[0] for p,v in tables.items()}, {p:v[1] for p,v in tables.items()}

