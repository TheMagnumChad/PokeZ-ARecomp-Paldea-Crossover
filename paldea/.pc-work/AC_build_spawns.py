"""Stage original encounter fixtures against already imported outdoor scenes. Static only."""

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from math import hypot
from pathlib import Path
import json
import re
from shutil import copytree
from struct import pack, unpack
import sys
from tempfile import mkdtemp
from time import monotonic
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

from W4_area_import import CHUNK, GRID, STAGING, TEXEL_NATIVE
from W9_boss_build import T, za_table
from W9_flat_write import encode
import W12_spawn_rules as rules
from za_native_gate_building_capacity import building_counts, load_typed_building
from za_native_gate_building_geometry import world_grid_records
from za_poco_independent_scene import (
    ACCEPTED_SCENE_SHA, COLLIDER_SHA, SCENE, _Budget, admitted_terrain, support_height,
)


from W4_area_import import STAGING_BASE, SV_SOURCE

PRIVATE = STAGING_BASE.parent.parent
OUTPUT = PRIVATE / 'w5'
W12 = PRIVATE / 'w12'
TILES = re.compile(r'p1_t(\d\d_\d\d)_s(1|2|4|8)_(\d+)_(\d+)')
TABLE_KEYS = {'encount': 'id', 'spawner': 'id', 'transform': 'Name'}
STOCK_ANCHORS = {
    'encount': 'ect_a0102_w01_v01_z661',
    'spawner': 'id_spn_a0102_w01_v01_011_PH',
    'transform': 'spn_a0102_w01_v01_011',
}
STOCK_CONTROL = ((661, 0, 100),)
OUTDOOR_POOL = ((661, 0, 70), (25, 0, 30))
DAY_POOL = ((396, 0, 60), (191, 0, 40))
NIGHT_POOL = ((93, 0, 100),)


def json_source(path):
    raw = path.read_bytes()
    return json.loads(raw), sha256(raw).hexdigest()


def json_output(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


def f32(value):
    return unpack('<f', pack('<f', value))[0]


def sites_to_avoid():
    result = defaultdict(list)
    for kind in ('raid', 'fly'):
        base = SV_SOURCE.workspace(STAGING_BASE.parent)
        data, _ = json_source(base / f'W4-scene-points-{kind}.json')
        for name, points in data.items():
            if kind == 'raid' and not name.endswith('/world_raid_point_0.trscn'):
                continue
            for point in points:
                if point['tile']:
                    x, _, z = point['xyz']
                    result[point['tile']].append((x, z))
    return result


class Terrain:
    def __init__(self, tile, items, counts, avoid):
        self.report, self.digest = json_source(STAGING / f'p1_t{tile}' / 'manifest.json')
        if self.report.get('sv_identity') != SV_SOURCE.identity():
            raise ValueError(f'W4 terrain {tile} belongs to a different SV source')
        if self.report['tile'] != tile or self.report['status'] != 'ok':
            raise ValueError(f'Unexpected W4 terrain manifest for {tile}')
        self.origin = self.report['origin_world_xz']
        self.items, self.counts, self.avoid = items, counts, avoid
        self.cells = {}
        for row in self.report['files']:
            source = Path(row['file'])
            match = TILES.fullmatch(source.stem)
            if not match or match[1] != tile or source.parent != STAGING / f'p1_t{tile}' / 'colliders':
                raise ValueError(f'Unexpected W4 collider {source}')
            cell = tuple(map(int, match.groups()[1:]))
            if cell in self.cells:
                raise ValueError(f'Duplicate W4 collider cell {tile} {cell}')
            self.cells[cell] = row

    def candidate(self, offsets, *, allowed=None, reserved=()):
        if self.report['max_word'] <= 32:
            return None
        x0, z0 = self.origin
        for dx, dz in offsets:
            x, z = x0 + 250 + dx, z0 + 250 + dz
            if any(hypot(x - rx, z - rz) < 18 for rx, rz in self.avoid):
                continue
            if any(hypot(x - rx, z - rz) < 24 for rx, _, rz in reserved):
                continue
            ci, cj = ((v * GRID) // (TEXEL_NATIVE * CHUNK) for v in (x - x0, z - z0))
            matches = [self.cells[key] for stride in (1, 2, 4, 8)
                       if (key := (stride, int(ci // stride), int(cj // stride))) in self.cells]
            if len(matches) != 1:
                raise ValueError(f'Expected one W4 collision cell supporting {x}, {z}')
            row, = matches
            if allowed is not None and row['sha256'] not in allowed:
                continue
            raw = Path(row['file']).read_bytes()
            if len(raw) != row['bytes'] or sha256(raw).hexdigest() != row['sha256']:
                raise ValueError(f'Changed W4 collider {row["file"]}')
            vertices, faces = world_grid_records(raw, self.items, self.counts)
            terrain = SimpleNamespace(vertices=vertices, faces=faces)
            ground = support_height(terrain, x, z)
            try:
                heights = [support_height(terrain, x + i, z + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            except ValueError:
                continue  # This probe straddles two chunks. Try a point within one chunk.
            if ground > 0.5 and max(abs(ground - y) for y in heights) <= 0.6:
                return {'xyz': [f32(x), f32(ground + 0.05), f32(z)], 'ground_y': ground,
                        'collider_sha256': row['sha256'], 'tile_manifest_sha256': self.digest}
        return None


def admitted_dev(dev, form, species, remap):
    info = species.get(str(dev))
    if info is None or not (info.get('in_za_before') or info.get('w12', {}).get('ported')):
        raise ValueError(f'No staged species entry for {dev}/{form}')
    if form != 0:
        raise ValueError(f'Exact wild behavior and model admission still needed for {dev}/{form}')
    if dev <= 1010:
        return dev
    mapping = remap.get('mapping', {}).get(str(dev), {})
    slot = remap.get('map', {}).get(str(dev))
    if type(slot) is not int or not 1 <= slot <= 1010 or mapping.get('slot') != slot or mapping.get('ok') is not True:
        raise ValueError(f'No admitted W12 slot for {dev}/{form}')
    if info['w12'].get('za_slot') != slot:
        raise ValueError(f'W12 slot inventories disagree for {dev}/{form}')
    return slot


def make_point(area, tile, variant, support, pool, levels, species, remap, *, admit=None):
    suffix = f'{area}_{tile}_{variant}'
    entries = []
    for dev, form, weight in pool:
        if admit is None:
            slot = admitted_dev(dev, form, species, remap)
        else:
            slot, form, refusal = admit(dev, form)
            if refusal:
                raise ValueError(f'{dev}/{form}: {refusal}')
        if weight <= 0 or not 1 <= levels[0] <= levels[1] <= 91:
            raise ValueError(f'Invalid weight or alpha level bounds at {suffix}')
        entries.append({'id': f'ect_ac_{suffix}_{slot:04}_{form:02}', 'source_dev': dev, 'dev': slot,
                        'form': form, 'weight': weight, 'levels': levels, 'time': rules.time_rule(slot, form)})
    if len({entry['time'] for entry in entries}) != 1:
        raise ValueError(f'Split time-gated entries into separate spawners at {suffix}')
    return {**support, 'tile': tile, 'spawner_id': f'id_spn_ac_{suffix}', 'object_name': f'spn_ac_{suffix}',
            'actor_scene': f'{area}_pokemon_object', 'zone_id': f'ac_{area}', 'entries': entries,
            'time': entries[0]['time'], 'weather': None}


def plan_areas(species, remap):
    sites = sites_to_avoid()
    template, items = load_typed_building()
    counts = building_counts(template, items)
    offsets = ((8, -8), (14, 18), (-18, -14), (-24, 31), (36, -21), (54, 11),
               (-55, 21), (63, -70), (-89, -52), (113, 87), (-103, 131), (159, -136), (-171, -153))
    terrain = {}
    areas = []
    for path in sorted(STAGING.glob('p1_????/overlay/overlay-manifest.json')):
        report, digest = json_source(path)
        if report.get('kind') in ('w4_streamed_world', 'w4d_streamed_dlc'):
            continue  # AO and W5D own the streamed maps, which have no independent terrain tile list.
        area = report['area_id']
        if area != path.parent.parent.name or not re.fullmatch(r'p1_[a-z0-9]{4}', area):
            raise ValueError(f'Unexpected W4 area at {path}')
        if not report['tiles'] or len(report['tiles']) != len(set(report['tiles'])):
            raise ValueError(f'Missing or repeated W4 tiles for {area}')
        area_row = {'area': area, 'scene': report['scene'], 'scene_sha256': report['scene_sha256'],
                    'area_manifest_sha256': digest, 'points': [], 'deferred_tiles': [],
                    'registration': 'requires native scene-object, streaming and provider binding'}
        areas.append(area_row)
        if report.get('place_roots'):
            area_row['deferred_tiles'] = [{'tile': t, 'reason': 'building and walkable clearance unresolved'}
                                          for t in report['tiles']]
            continue
        colliders = {r['sha256'] for r in report['files'] if r['logical_path'].endswith('.trcol')}
        for tile in report['tiles']:
            if tile not in terrain:
                source = Terrain(tile, items, counts, sites[tile])
                terrain[tile] = (source, source.candidate(offsets))
            source, point = terrain[tile]
            if point is not None and point['collider_sha256'] not in colliders:
                point = source.candidate(offsets, allowed=colliders)
            if point is None:
                area_row['deferred_tiles'].append({'tile': tile, 'reason': 'no admitted local ground sample'})
                continue
            opening = area in ('p1_0501', 'p1_s1a1') and not area_row['points']
            band = [4, 6] if opening else [6, 9] if area == 'p1_s1a1' else [9, 13]
            pool = STOCK_CONTROL if area == 'p1_0501' else OUTDOOR_POOL
            area_row['points'].append(make_point(area, tile, 'base', point, pool, band, species, remap))
            if area == 'p1_s1a1' and opening:
                for variant, roster, search in (('day', DAY_POOL, offsets[3::2]),
                                                 ('night', NIGHT_POOL, offsets[4::2])):
                    spot = source.candidate(search, allowed=colliders,
                                            reserved=[p['xyz'] for p in area_row['points']])
                    if spot:
                        area_row['points'].append(make_point(area, tile, variant, spot, roster, [7, 10], species, remap))
                    else:
                        area_row['deferred_tiles'].append({'tile': tile, 'reason': f'no separate {variant} support'})
    budget = _Budget()
    budget.deadline = monotonic() + 45
    poco, _ = admitted_terrain(budget)
    x, _, z = poco.anchor
    x, z = f32(x + 0.5), f32(z - 0.5)
    ground = support_height(poco, x, z)
    point = {'xyz': [x, f32(ground + 0.05), z], 'ground_y': ground, 'collider_sha256': COLLIDER_SHA}
    areas.insert(0, {'area': 'p1_poco', 'scene': SCENE, 'scene_sha256': ACCEPTED_SCENE_SHA,
                     'points': [make_point('p1_poco', '05_01', 'base', point, STOCK_CONTROL, [4, 6], species, remap)],
                     'deferred_tiles': [], 'registration': 'requires native scene-object, streaming and provider binding'})
    return areas


def rows_for(points):
    rows = {key: [] for key in TABLE_KEYS}
    for point in points:
        appearance = {'objectName': point['object_name'], 'createScenePath': point['actor_scene'],
                      'zoneInfo': {'zoneId': point['zone_id']}, 'appearanceInfo': {'minCount': 1, 'maxCount': 1}}
        force = [{'element': [{'param': [{'condition': 'force_condition'}]}]}]
        spawner = {'id': point['spawner_id'], 'appearanceSpawnerObjectInfoList': [appearance],
                   'activationCondition': force, 'coolTimeInfo': {'condition': 2, 'time': 180.0}, 'encountDataInfoList': []}
        for e in point['entries']:
            # These sentinels ask the game to generate the specimen's native values and moves.
            random_stats = dict.fromkeys(('hp', 'atk', 'def', 'spAtk', 'spDef', 'agi'), -1)
            wild = {'id': e['id'], 'devNo': e['dev'], 'formNo': e['form'], 'minLevel': e['levels'][0],
                    'maxLevel': e['levels'][1], 'sex': -1, 'rare': 1073741823, 'tokusei': 255,
                    'seikaku': -1, 'talentScale': -1, 'talentVNum': 0, 'talentValue': random_stats,
                    'strengthenValue': random_stats}
            rows['encount'].append(rules.encount_alpha(wild))
            spawner['encountDataInfoList'].append({'encountDataId': e['id'], 'weight': e['weight'], 'maxCount': 1,
                                                   'repopProbability': {'afterCaptured': 100, 'afterDefeated': 100}})
        rows['spawner'].append(rules.apply_spawner_time(spawner, point['time']))
        rows['transform'].append({'Name': point['object_name'], 'Position': dict(zip('XYZ', point['xyz'])),
                                  'Rotation': dict.fromkeys('XYZ', 0.0), 'AttachTransformEnable': False})
    return rows


def same_fields(expected, readback):
    if isinstance(expected, dict):
        return isinstance(readback, dict) and all(k in readback and same_fields(v, readback[k]) for k, v in expected.items())
    if isinstance(expected, list):
        return isinstance(readback, list) and len(expected) == len(readback) and all(map(same_fields, expected, readback))
    return expected == readback


def encode_layer(points, stock):
    rows = rows_for(points)
    compiled = {}
    for key, added in rows.items():
        schema, original, raw = stock[key]
        row_key = TABLE_KEYS[key]
        groups = [db['root'] for db in original['values']]
        native_ids = {row[row_key] for group in groups for row in group}
        added_ids = {row[row_key] for row in added}
        if len(added_ids) != len(added) or native_ids & added_ids:
            raise ValueError(f'Nonunique encounter fixture ID in {key}')
        group, = (i for i, group in enumerate(groups) if any(r[row_key] == STOCK_ANCHORS[key] for r in group))
        combined = {'values': [{'root': [*current, *added] if i == group else current}
                               for i, current in enumerate(groups)]}
        body = encode(schema, combined)
        after = [db['root'] for db in schema.decode(body, enum_names=False)['values']]
        if len(after) != len(groups) or after[group][:len(groups[group])] != groups[group]:
            raise ValueError(f'Round-trip changed original {key} rows')
        if any(left != right for i, (left, right) in enumerate(zip(groups, after)) if i != group):
            raise ValueError(f'Round-trip changed peer {key} groups')
        if not same_fields(added, after[group][len(groups[group]):]):
            raise ValueError(f'Round-trip changed new {key} rows')
        compiled[T[key] + '.bin'] = (body, sha256(raw).hexdigest(), sum(map(len, groups)), len(added))
    return compiled


def write_layer(output, name, points, files):
    manifest = {'name': name, 'native_registration_verified': False, 'points': len(points), 'files': []}
    for logical, (data, source_sha, original_count, addition_count) in files.items():
        relative = Path('mods', name, 'romfs', logical)
        dst = output / name / relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open('xb') as stream:
            stream.write(data)
        manifest['files'].append({'logical_path': logical, 'relative_file': relative.as_posix(), 'size': len(data),
                                  'sha256': sha256(data).hexdigest(), 'stock_sha256': source_sha,
                                  'stock_rows': original_count, 'added_rows': addition_count})
    json_output(output / name / 'overlay-manifest.json', manifest)
    return manifest['files']


def stage_forms(revision):
    from DI_form_slots import planned, verified
    from W5D_build_spawns import admission, w12_inputs
    from sv_source import fixture_or_selected

    output = OUTPUT / f'{revision}-f3'
    if output.exists():
        raise FileExistsError(output)
    base = OUTPUT / 'ac-spawn-02'
    plan, _ = json_source(base / 'AC_spawn_plan.json')
    for name, digest in plan['layers'].items():
        manifest = json.loads(verified(base / name / 'overlay-manifest.json', digest))
        for row in manifest['files']:
            verified(base / name / row['relative_file'], row['sha256'])
    exact = planned(fixture_or_selected().identity())
    baseline = w12_inputs()
    admit = exact.apply(admission(baseline['remap'], baseline['catalog_forms'], baseline['remap_forms']), wild=True)
    if (refusal := admit(666, 18)[2]):
        raise ValueError(f'666/18: {refusal}')
    area, = (a for a in plan['areas'] if a['area'] == 'p1_0501')
    support, = area['points']
    points = [make_point('p1_0501', '05_01', 'form_probe', support, ((665, 18, 100),),
                         [8, 10], None, None, admit=admit)]
    stock = {key: za_table(key) for key in TABLE_KEYS}
    name = 'ac-w5-form-probe'
    staged = Path(mkdtemp(prefix=f'{output.name}-partial-', dir=OUTPUT))
    for layer in plan['layers']:
        copytree(base / layer, staged / layer)
    write_layer(staged, name, points, encode_layer(points, stock))
    plan['layers'][name] = sha256((staged / name / 'overlay-manifest.json').read_bytes()).hexdigest()
    plan.update(deferred_forms=[], w12_03b=exact.receipt, separate_form_probe=points)
    json_output(staged / 'AC_spawn_plan.json', plan)
    staged.rename(output)
    print(json.dumps({'output': str(output), 'recovered_rows': len(points)}))


def stage(revision):
    output = OUTPUT / revision
    if output.exists():
        raise FileExistsError(f'Use a new staging revision. Existing output: {output}')
    keys, keys_sha = json_source(W12 / 'species-keys-01.json')
    remap_path = W12 / 'species-remap-01.json'
    remap, remap_sha = json_source(remap_path) if remap_path.is_file() else ({}, None)
    _, time_sha = json_source(rules.CONDITIONS)
    areas = plan_areas(keys['species'], remap)
    if not {'p1_poco', 'p1_0501', 'p1_s1a1'} <= {a['area'] for a in areas if a['points']}:
        raise ValueError('Missing terrain proof for an opening area')
    smoke, = (a['points'] for a in areas if a['area'] == 'p1_0501')
    probe = None
    if remap:
        point = make_point('p1_0501', '05_01', 'remap', smoke[0], ((1011, 0, 100),), [8, 10], keys['species'], remap)
        probe = [point]
    manifest = {'kind': 'original_za_wild_spawn_fixtures', 'species_sha256': keys_sha,
                'remap_sha256': remap_sha, 'time_conditions_sha256': time_sha,
                'deferred_forms': [{'dev': 665, 'form': 18, 'evolves_to': [666, 18],
                                    'reason': 'exact wild_single admission or native fallback remains unverified'}],
                'areas': areas, 'separate_remap_probe': probe, 'layers': {}}
    write_original_stage(output, manifest)


def write_original_stage(output, manifest):
    """Encode the original AC cohorts from their selected terrain points and source receipts."""
    areas = manifest['areas']
    smoke, = (a['points'] for a in areas if a['area'] == 'p1_0501')
    full = [p for a in areas for p in a['points']]
    if {p['time'] for p in full if p['time']} != set(rules.APPEARED):
        raise ValueError('Expected both daytime and nighttime controls in the full fixture')
    cohorts = {'ac-w5-spawn-smoke': smoke, 'ac-w5-spawns': full}
    if manifest['separate_remap_probe']:
        cohorts['ac-w5-remap-probe'] = manifest['separate_remap_probe']
    stock = {key: za_table(key) for key in TABLE_KEYS}
    files = {name: encode_layer(points, stock) for name, points in cohorts.items()}
    output.mkdir(parents=True, exist_ok=False)
    manifest = dict(manifest, layers={})
    for name, points in cohorts.items():
        write_layer(output, name, points, files[name])
        manifest['layers'][name] = sha256((output / name / 'overlay-manifest.json').read_bytes()).hexdigest()
    json_output(output / 'AC_spawn_plan.json', manifest)
    print(json.dumps({'output': str(output), 'areas': len(areas), 'point_count': len(full),
                      'areas_with_points': sum(bool(a['points']) for a in areas),
                      'layers': manifest['layers']}))


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('revision', help='fresh staging folder name, e.g. ac-spawn-01')
    cli.add_argument('--w12', choices=('03b',))
    args = cli.parse_args()
    if not re.fullmatch(r'ac-spawn-[0-9]{2,}', args.revision):
        cli.error('revision must be ac-spawn- followed by at least two digits')
    if args.w12:
        stage_forms(args.revision)
    else:
        stage(args.revision)


if __name__ == '__main__':
    main()
