"""Stage a verified donor model, optionally with collision, at proven native station paths."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_stage import DATA, LAYER as DONOR_LAYER, MAX_BYTES, MAX_TOTAL_BYTES, asset_path, source_stamp
from violet_scene_dependencies import _Budget, archive_members, fnv, index_romfs
from za_native_scene_delivery import QA, ingredient, label


DONOR = 'violet-room-za-collision-01'
LAYER = Path('mods/violet-station-assets/romfs')
FILE_COUNT = 15
HOUSE_SWAP_ASSET_SET = 'violet-house-a02-native-model-swap'
ACADEMY_MODEL_INGREDIENT = 'violet-hotel-academy-main-01'
ACADEMY_FLOOR_INGREDIENT = 'violet-hotel-academy-floor-01'
ACADEMY_WALL_PAIR = 'violet-academy-wall-pair-01'
ACADEMY_WALL_SUPPORT = 'violet-academy-wall-support-01'
ACADEMY_RISE_PAIR = 'violet-academy-rise-pair-01'
ACADEMY_RISE_SUPPORT = 'violet-academy-rise-support-01'
ACADEMY_WALK_PAIR = 'violet-academy-walk-pair-01'
ACADEMY_WALK_SUPPORT = 'violet-academy-walk-support-01'
ACADEMY_FULL_COLLISION = 'violet-acad-full-col-01'
ACADEMY_FULL_STOCK_NPC = 'violet-acad-full-npc-01'
BEDROOM_MODEL_INGREDIENT = 'violet-hotel-bedroom-main-01'
BEDROOM_FLOOR_INGREDIENT = 'violet-bedroom-upper-floor-01'
BEDROOM_CALIBRATION_INGREDIENT = 'violet-bedroom-cal-floor-01'
BEDROOM_RAISED_CALIBRATION_INGREDIENT = 'violet-bedroom-cal-raised-01'
BEDROOM_ALIGNED_ENTRY_INGREDIENT = 'hotel-bedroom-door-align-01'
BEDROOM_STAIR_ROUTE_INGREDIENT = 'violet-bedroom-stair-route-01'
BEDROOM_STAIR_HEAD_INGREDIENT = 'hotel-bedroom-stair-head-01'
BEDROOM_LARGE_SECTION_INGREDIENT = 'violet-bedroom-large-s1-01'
BEDROOM_ADDITIVE_COLLISION_INGREDIENT = 'violet-bedroom-add-s2-01'
BEDROOM_COLLISION_PAIR_INGREDIENT = 'violet-bedroom-s1-s2-01'
BEDROOM_FULL_COLLISION_INGREDIENT = 'violet-bedroom-three-parts-01'
BEDROOM_GROUND_SEAM_CONTROL = 'violet-bedroom-ground-s1-01'
BEDROOM_GROUND_SEAM_PAIR = 'violet-bedroom-ground-s1-s2-01'
BEDROOM_QUIET_GROUND_CONTROL = 'vb-ground-s1-quiet-01'
BEDROOM_QUIET_GROUND_PAIR = 'vb-ground-pair-quiet-01'
BEDROOM_QUIET_FULL_GROUND = 'vb-house-ground-01'
BEDROOM_MOTHER_PREVIEW = 'vb-house-mother-preview-01'
BEDROOM_STOCK_FRIEND = 'vb-ground-friend-01'
BEDROOM_SINGLE_STOCK_NPC = 'vb-house-stock-npc-01'
BEDROOM_MODEL_STOCK_NPC = 'vb-model-stock-npc-01'
BEDROOM_MOTHER_APPEARANCE = 'vb-mother-appearance-01'


def receipt(path):
    if path.resolve(strict=True) != path or not 0 < path.stat().st_size <= 128 * 1024:
        raise ValueError('station_asset_receipt_out_of_bounds')
    return json.loads(path.read_text(encoding='utf-8'))


def native_delivery(control, run, *, model_only=False):
    source = receipt(ingredient(control) / 'receipt.json')
    observed = receipt(QA / label(run) / 'station-asset-read-report.json')
    if (source['kind'] != 'za_station_asset_identity' or observed['kind'] != 'za_station_asset_identity_runtime'
            or observed['ingredient'] != control or observed['run'] != run or observed['native_exit_code'] != 0
            or not observed['completed_native_render_series']):
        raise ValueError('station_native_runtime_control_unverified')
    if model_only:
        staged, = source['files']
        model, collision = asset_path(staged['logical_path']), None
        pack = staged['source_pack']
        if (not model.endswith('.trmdl') or source['delivery_mode'] != 'model_only'
                or observed['delivery_mode'] != 'model_only' or source['pairs'] or observed['pairs']):
            raise ValueError('station_native_model_only_proof_mismatch')
        expected_paths = {model}
    else:
        expected, = source['pairs']
        seen, = observed['pairs']
        model, collision = asset_path(expected['model']), asset_path(expected['collision'])
        pack = expected['pack']
        if (not model.endswith('.trmdl') or not collision.endswith('.trcol')
                or (seen['model'], seen['collision']) != (model, collision)
                or not seen['joint_exact_reads']):
            raise ValueError('station_native_pair_not_jointly_verified')
        expected_paths = {model, collision}
    prepared = {row['logical_path']: row for row in source['files']}
    delivered = {row['logical_path']: row for row in observed['files']}
    if (len(source['files']) != len(expected_paths) or len(observed['files']) != len(expected_paths)
            or prepared.keys() != delivered.keys() or prepared.keys() != expected_paths):
        raise ValueError('station_native_pair_file_set_changed')
    ordinals = set()
    for path, row in prepared.items():
        event = delivered[path]
        complete = event['runtime_complete'] and event['covered_bytes'] == row['size']
        if observed.get('native_run_verified') and observed['overlay_mounted']:
            complete |= event.get('traced_bytes') == row['size'] and not event['runtime_digest_mismatch']
        if (row['source_pack'] != pack or row['member_hash'] != f'{fnv(path):016x}'
                or not re.fullmatch(r'[0-9a-f]{64}', row['sha256']) or not 0 < row['size'] <= MAX_BYTES
                or not event['exact_requested'] or not complete
                or event['sha256'] != row['sha256'] or event['size'] != row['size']
                or not 0 < event['first_read_ordinal']):
            raise ValueError('station_native_runtime_file_mismatch')
        ordinals.add(event['first_read_ordinal'])
    if len(ordinals) != len(expected_paths):
        raise ValueError('station_native_pair_missing_distinct_requests')
    return model, collision, pack


def native_pair(control, run):
    return native_delivery(control, run)


def donor_paths(metadata, reference, native_model, native_collision):
    omitted = ('.trscn', '.trcol') if native_collision is None else ('.trscn',)
    file_count = FILE_COUNT - (native_collision is None)
    source_files = [row for row in metadata['files'] if not row['logical_path'].endswith(omitted)]
    files = {asset_path(row['logical_path']): row for row in source_files}
    if (metadata['kind'] != 'violet_scene_part' or not metadata['sources_unchanged']
            or len(files) != file_count or len(source_files) != file_count or metadata['unchecked_second_hop_literals']):
        raise ValueError('station_donor_resource_surface_changed')
    model, = [path for path in files if path.endswith('.trmdl')]
    source_model, = [row for row in reference['verified_archive_dependencies'] if row['path'] == model]
    mesh, = source_model['archive_verified_mesh_entries']
    if source_model['decoded_sha256'] != files[model]['sha256']:
        raise ValueError('station_donor_root_provenance_mismatch')
    aliases = {model: native_model}
    if native_collision is not None:
        collision, = [path for path in files if path.endswith('.trcol')]
        translated = metadata['collision_conversion']
        if translated['request_path'] != collision or translated['converted_sha256'] != files[collision]['sha256']:
            raise ValueError('station_donor_root_provenance_mismatch')
        aliases[collision] = native_collision

    edges = {model: [(mesh['model_reference'], mesh['archive_path'])]}
    for row in metadata['literal_external_witnesses'] + metadata['material_texture_witnesses']:
        if not row['payload_staged']:
            raise ValueError('station_donor_dependency_not_staged')
        target, = row['archive_path_candidates']
        edges.setdefault(row['source'], []).append((row['literal'], target))
    todo = [model]
    while todo:
        parent = todo.pop()
        for literal, dependency in edges.get(parent, ()):
            if ('/' in literal or dependency not in files
                    or str(PurePosixPath(parent).parent / literal) != dependency):
                raise ValueError('station_donor_dependency_is_not_verified_relative')
            path = asset_path(str(PurePosixPath(aliases[parent]).parent / literal))
            if dependency in aliases:
                if aliases[dependency] != path:
                    raise ValueError('station_donor_dependency_rebase_conflict')
                continue
            aliases[dependency] = path
            todo.append(dependency)
    if aliases.keys() != files.keys() or len({path.casefold() for path in aliases.values()}) != file_count:
        raise ValueError('station_donor_dependency_closure_changed')
    return files, aliases


def checked_payloads(root, files, layer):
    result = []
    total = 0
    for row in files:
        relative = layer / asset_path(row['logical_path'])
        file = root / relative
        if (row['relative_file'] != relative.as_posix() or file.resolve(strict=True) != file
                or not 0 < file.stat().st_size == row['size'] <= MAX_BYTES or total + row['size'] > MAX_TOTAL_BYTES):
            raise ValueError('station_asset_stage_file_out_of_bounds')
        with file.open('rb') as stream:
            content = stream.read(row['size'] + 1)
        if len(content) != row['size'] or sha256(content).hexdigest() != row['sha256']:
            raise ValueError('station_asset_stage_digest_mismatch')
        total += len(content)
        result.append((row, content))
    return result


def write_files(root, payloads):
    for row, content in payloads:
        target = root / (LAYER / asset_path(row['logical_path']))
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(content)


def stage(args):
    model_only = getattr(args, 'model_only', False)
    model, collision, pack = native_delivery(args.native_control, args.native_run, model_only=model_only)
    donor_root = ingredient(DONOR)
    metadata = receipt(donor_root / 'receipt.json')
    reference = receipt(DATA / 'violet-scene-dependencies-01.json')
    files, aliases = donor_paths(metadata, reference, model, collision)
    image = DATA / 'za/romfs.bin'
    before = source_stamp(image)
    replacements = {model} if collision is None else {model, collision}
    dependency_aliases = set(aliases.values()) - replacements
    owners = archive_members(image, before[0], {fnv(path) for path in aliases.values()}, _Budget())
    if any(owners[fnv(path)] != [pack] for path in replacements):
        raise ValueError('station_native_pair_archive_owner_changed')
    loose = {row['path'].casefold() for row in index_romfs(image)}
    if any(owners[fnv(path)] or path.casefold() in loose for path in dependency_aliases):
        raise ValueError('station_donor_dependencies_would_replace_native_resources')
    if source_stamp(image) != before:
        raise ValueError('station_native_source_changed')
    payloads = []
    for row, content in checked_payloads(donor_root, files.values(), DONOR_LAYER):
        path = aliases[row['logical_path']]
        staged = {'logical_path': path, 'relative_file': (LAYER / path).as_posix(), 'donor_path': row['logical_path'],
                  'sha256': row['sha256'], 'size': row['size']}
        payloads.append((staged, content))
    root = ingredient(args.ingredient)
    root.mkdir(parents=True)
    write_files(root, payloads)
    result = {'kind': 'violet_station_asset_substitution', 'native_control': args.native_control,
              'native_run': args.native_run, 'delivery_mode': 'model_only' if model_only else 'pair',
              'donor_ingredient': DONOR, 'files': [row for row, _ in payloads],
              'sources_unchanged': True,
              'native_scene_owner_replaced': False, 'donor_runtime_bytes_verified': False,
              'visible_geometry_verified': False, 'collision_contact_verified': False}
    if model_only:
        result['native_model'] = {'logical_path': model, 'pack': pack}
    else:
        result['native_pair'] = {'model': model, 'collision': collision, 'pack': pack}
    with (root / 'receipt.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'ingredient': args.ingredient, 'delivery_mode': result['delivery_mode'],
                      'pair_replacements_staged': 0 if model_only else 2, 'model_replacements_staged': 1,
                      'dependencies_rebased': len(dependency_aliases), 'scene_files_staged': 0,
                      'donor_runtime_bytes_verified': False, 'visible_geometry_verified': False,
                      'collision_contact_verified': False}), flush=True)


def mount_stock_npc(data):
    from za_native_hotel_npc_control import PATH as spawner_path
    from za_native_hotel_npc_root46 import NAME as single_root
    from za_native_scene_delivery import prepared

    spawner, _, payload = prepared(single_root)
    if (spawner['logical_path'] != spawner_path or spawner['original_root_ordinal'] != 46
            or spawner['retained_roots'] != 1
            or spawner['sha256'] != '5e49b4d8b4d2b95eab5d84f6ec78e8a7faa3712ada28e74ac854423816cb061b'):
        raise ValueError('Use the exact stock single-actor spawner verified in native Z-A')
    write_files(data, [(spawner, payload)])


def mount(name, data):
    if (data.name != 'data' or data.parent.parent != QA or data.resolve(strict=True) != data
            or (data / 'mods').exists()):
        raise ValueError('expected_fresh_private_station_qa_data')
    root = ingredient(name)
    if name == BEDROOM_MOTHER_APPEARANCE:
        from za_native_mother_appearance_trial import mount_appearance

        mount(BEDROOM_MODEL_STOCK_NPC, data)
        mount_appearance(data)
        return
    if name == BEDROOM_STOCK_FRIEND:
        from za_native_hotel_npc_subset import NAME as SUBSET_HOTEL, mount_subset_spawner

        mount(BEDROOM_GROUND_SEAM_PAIR, data)
        mount_subset_spawner(ingredient(SUBSET_HOTEL), data)
        return
    if name in (BEDROOM_QUIET_GROUND_CONTROL, BEDROOM_QUIET_GROUND_PAIR):
        from za_native_hotel_npc_empty import NAME as EMPTY_HOTEL, mount_empty_spawner

        mount(BEDROOM_GROUND_SEAM_CONTROL if name == BEDROOM_QUIET_GROUND_CONTROL else BEDROOM_GROUND_SEAM_PAIR, data)
        mount_empty_spawner(ingredient(EMPTY_HOTEL), data)
        return
    if name == ACADEMY_MODEL_INGREDIENT:
        from violet_scene_academy_hotel_stage import mount_academy

        mount_academy(root, data)
        return
    if name == ACADEMY_FLOOR_INGREDIENT:
        from violet_scene_academy_floor_stage import mount_floor

        mount_floor(root, data)
        return
    if name in (ACADEMY_WALL_PAIR, ACADEMY_WALL_SUPPORT):
        from violet_scene_academy_wall_stage import mount_wall

        mount_wall(data, support_only=name == ACADEMY_WALL_SUPPORT)
        return
    if name in (ACADEMY_RISE_PAIR, ACADEMY_RISE_SUPPORT):
        from violet_scene_academy_rising_wall import mount_rise

        mount_rise(data, support_only=name == ACADEMY_RISE_SUPPORT)
        return
    if name in (ACADEMY_WALK_PAIR, ACADEMY_WALK_SUPPORT):
        from violet_scene_academy_walk_seam import mount_walk

        mount_walk(data, support_only=name == ACADEMY_WALK_SUPPORT)
        return
    if name in (ACADEMY_FULL_COLLISION, ACADEMY_FULL_STOCK_NPC):
        from violet_scene_academy_full_collision import mount_full

        mount_full(data, stock_npc=name == ACADEMY_FULL_STOCK_NPC)
        return
    if name in (BEDROOM_MODEL_INGREDIENT, BEDROOM_MODEL_STOCK_NPC):
        from violet_scene_bedroom_hotel_stage import mount_bedroom

        mount_bedroom(ingredient(BEDROOM_MODEL_INGREDIENT), data)
        if name == BEDROOM_MODEL_STOCK_NPC:
            mount_stock_npc(data)
        return
    if name in (BEDROOM_FLOOR_INGREDIENT, BEDROOM_CALIBRATION_INGREDIENT, BEDROOM_RAISED_CALIBRATION_INGREDIENT,
                BEDROOM_ALIGNED_ENTRY_INGREDIENT, BEDROOM_STAIR_ROUTE_INGREDIENT, BEDROOM_STAIR_HEAD_INGREDIENT,
                BEDROOM_LARGE_SECTION_INGREDIENT, BEDROOM_GROUND_SEAM_CONTROL):
        from violet_scene_bedroom_upper_floor_stage import mount_trial

        if name == BEDROOM_GROUND_SEAM_CONTROL:
            mount_trial(ingredient(BEDROOM_LARGE_SECTION_INGREDIENT), data, ground_seam=True)
        else:
            mount_trial(root, data)
        return
    if name in (BEDROOM_ADDITIVE_COLLISION_INGREDIENT, BEDROOM_COLLISION_PAIR_INGREDIENT, BEDROOM_GROUND_SEAM_PAIR):
        from violet_scene_bedroom_additive_collision import mount_additive

        mount_additive(ingredient(BEDROOM_ADDITIVE_COLLISION_INGREDIENT), data,
                       full_stair_section=name != BEDROOM_ADDITIVE_COLLISION_INGREDIENT,
                       ground_seam=name == BEDROOM_GROUND_SEAM_PAIR)
        return
    if name in (BEDROOM_FULL_COLLISION_INGREDIENT, BEDROOM_QUIET_FULL_GROUND, BEDROOM_MOTHER_PREVIEW,
                BEDROOM_SINGLE_STOCK_NPC):
        from violet_scene_bedroom_three_parts import mount_full_collision

        quiet = name != BEDROOM_FULL_COLLISION_INGREDIENT
        mount_full_collision(root=ingredient(BEDROOM_FULL_COLLISION_INGREDIENT), data=data, ground_seam=quiet,
                             mother_preview=name == BEDROOM_MOTHER_PREVIEW)
        if name == BEDROOM_SINGLE_STOCK_NPC:
            mount_stock_npc(data)
        elif quiet:
            from za_native_hotel_npc_empty import NAME as EMPTY_HOTEL, mount_empty_spawner

            mount_empty_spawner(ingredient(EMPTY_HOTEL), data)
        return
    manifest = receipt(root / 'receipt.json')
    paths = [asset_path(row['logical_path']) for row in manifest['files']]
    mode = manifest.get('delivery_mode', 'pair')
    if mode == 'model_only':
        expected = {manifest['native_model']['logical_path']}
        file_count = 39 if manifest.get('asset_set') == HOUSE_SWAP_ASSET_SET else FILE_COUNT - 1
    elif mode == 'pair':
        expected = {manifest['native_pair']['model'], manifest['native_pair']['collision']}
        file_count = FILE_COUNT
    else:
        raise ValueError('invalid_station_donor_mount_mode')
    if (manifest['kind'] != 'violet_station_asset_substitution' or len(paths) != file_count
            or len({p.casefold() for p in paths}) != file_count or any(p.endswith('.trscn') for p in paths)
            or {p for p in paths if p.endswith(('.trmdl', '.trcol'))} != expected
            or mode == 'model_only' and not next(iter(expected)).endswith('.trmdl')):
        raise ValueError('invalid_station_donor_mount_manifest')
    write_files(data, checked_payloads(root, manifest['files'], LAYER))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ingredient', type=label, required=True)
    parser.add_argument('--native-control', type=label, required=True)
    parser.add_argument('--native-run', type=label, required=True)
    parser.add_argument('--model-only', action='store_true')
    args = parser.parse_args()
    try:
        stage(args)
    except (OSError, ValueError, KeyError, TypeError) as error:
        code = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,80}', str(error)) else None
        print(json.dumps({'station_donor_stage_failed': type(error).__name__, 'reason': code}), flush=True)
        raise SystemExit(1) from None


if __name__ == '__main__':
    main()
