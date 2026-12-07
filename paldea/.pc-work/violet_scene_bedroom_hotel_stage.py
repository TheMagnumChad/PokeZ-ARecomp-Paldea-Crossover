"""Stage the exact completed bedroom renderer at the proven native Hotel model alias."""

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
from tempfile import TemporaryDirectory
from time import monotonic

from violet_scene_academy_hotel_stage import CONTROL, MODEL as HOTEL_MODEL, STOCK_COLLIDER, decode_exact, mount_verified_rows
from violet_scene_bedroom_render_closure import (
    BUFFER_DECODE_CAP, DATA, DECODED_RENDERER_CAP, HEX, IMAGE, MODEL, PACK_MEMORY_CAP, accepted_admission,
    bounded, source_stamp, verify_source_index,
)
from violet_scene_bedroom_shared_textures import SHARED_FOLLOWUP, accepted_base_closure, restore_shared_plan, shared_path
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv, index_romfs
from violet_scene_stage import asset_path
from violet_scene_station_assets import BEDROOM_MODEL_INGREDIENT as NAME, LAYER, native_delivery
from za_native_scene_delivery import ingredient


ASSET_SET = 'violet-bedroom-exact-render'


def alias_paths(admission, base, closure, files):
    edges = [(row['parent'], row['literal'], row['path']) for row in admission['main_descriptor_edges']
             if row['status'] == 'exact_archive_member_metadata']
    edges.extend((row['material_member'], row['literal'], row['logical_path']) for row in base['completed_texture_members'])
    shared_edges = {(row['material_member'], row['literal'], row['logical_path']) for row in closure['shared_texture_members']}
    edges.extend(sorted(shared_edges))
    aliases = {MODEL: HOTEL_MODEL}
    while edges:
        remaining = []
        for parent, literal, logical in edges:
            if logical not in files:
                raise ValueError('bedroom_hotel_dependency_outside_exact_inventory')
            if parent not in aliases:
                remaining.append((parent, literal, logical))
                continue
            if (parent, literal, logical) in shared_edges:
                alias = shared_path(aliases[parent], literal, 'field/model/t1')
            elif '/' in literal:
                if literal != logical:
                    raise ValueError('bedroom_hotel_absolute_literal_resolution_changed')
                alias = asset_path(literal)
            else:
                alias = asset_path(str(PurePosixPath(aliases[parent]).parent / literal))
            if aliases.setdefault(logical, alias) != alias:
                raise ValueError('bedroom_hotel_resource_requires_inconsistent_native_aliases')
        if len(remaining) == len(edges):
            raise ValueError('bedroom_hotel_unreachable_alias_dependency')
        edges = remaining
    if (aliases.keys() != files.keys() or len({value.casefold() for value in aliases.values()}) != len(files)
            or len(set(map(fnv, aliases.values()))) != len(files) or STOCK_COLLIDER in aliases.values()):
        raise ValueError('bedroom_hotel_alias_collides_or_drops_member')
    return aliases


def read_plan():
    raw, _ = bounded(SHARED_FOLLOWUP, 32 * 1024)
    closure = json.loads(raw)
    admission = accepted_admission()
    base = accepted_base_closure()
    files, spans = restore_shared_plan(admission, base, closure)
    return files, spans, alias_paths(admission, base, closure, files), sha256(raw).hexdigest()


def control_pack():
    model, collision, pack = native_delivery(CONTROL, CONTROL, model_only=True)
    if model != HOTEL_MODEL or collision is not None:
        raise ValueError('bedroom_hotel_verified_model_control_changed')
    return pack


def manifest_rows(manifest, files, aliases, plan_sha, pack):
    rows = {row['donor_path']: row for row in manifest['files']}
    total = sum(row['decoded_size_declared'] for row in files.values())
    if (manifest['kind'] != 'violet_station_asset_substitution' or manifest['asset_set'] != ASSET_SET
            or manifest['delivery_mode'] != 'model_only' or manifest['native_control'] != CONTROL
            or manifest['native_run'] != CONTROL or manifest['native_model'] != {'logical_path': HOTEL_MODEL, 'pack': pack}
            or manifest['stock_collision_path'] != STOCK_COLLIDER or manifest['source_closure_sha256'] != plan_sha
            or manifest['sources_unchanged'] is not True or manifest['native_scene_owner_replaced'] is not False
            or len(manifest['files']) != len(files) or rows.keys() != files.keys()
            or manifest['decoded_renderer_bytes'] != total or not 0 < total <= DECODED_RENDERER_CAP):
        raise ValueError('bedroom_hotel_exact_model_mount_manifest_changed')
    for path, row in rows.items():
        source, alias = files[path], aliases[path]
        if (row['logical_path'] != alias or row['relative_file'] != (LAYER / alias).as_posix()
                or row['size'] != source['decoded_size_declared'] or not HEX.fullmatch(row['sha256'])
                or ('decoded_sha256' in source and row['sha256'] != source['decoded_sha256'])):
            raise ValueError('bedroom_hotel_exact_staged_member_metadata_changed')
    return rows.values()


def mount_bedroom(root, data):
    if root != ingredient(NAME):
        raise ValueError('bedroom_hotel_scoped_mount_wrong_ingredient')
    raw, _ = bounded(root / 'receipt.json', 320 * 1024)
    manifest = json.loads(raw)
    files, _, aliases, digest = read_plan()
    rows = manifest_rows(manifest, files, aliases, digest, control_pack())
    mount_verified_rows(root, data, rows)


def stage():
    target = ingredient(NAME)
    if target.exists():
        raise ValueError('bedroom_hotel_ingredient_already_exists')
    files, spans, aliases, digest = read_plan()
    verify_source_index()
    pack = control_pack()
    host = DATA / 'za/romfs.bin'
    before, host_before = source_stamp(IMAGE), source_stamp(host)
    budget = _Budget()
    budget.deadline = monotonic() + 64
    catalogue = archive_members(IMAGE, before[0], {fnv(path) for path in files}, budget)
    if any(catalogue[fnv(path)] != [member['pack']] for path, member in files.items()):
        raise ValueError('bedroom_hotel_source_catalogue_ownership_changed')
    host_catalogue = archive_members(host, host_before[0], {fnv(path) for path in {*aliases.values(), STOCK_COLLIDER}}, budget)
    loose = {row['path'].casefold() for row in index_romfs(host)}
    if (host_catalogue[fnv(HOTEL_MODEL)] != [pack] or len(host_catalogue[fnv(STOCK_COLLIDER)]) != 1
            or any(host_catalogue[fnv(path)] or path.casefold() in loose for path in set(aliases.values()) - {HOTEL_MODEL})):
        raise ValueError('bedroom_hotel_native_owner_or_dependency_alias_collision')
    grouped = defaultdict(list)
    for path, row in files.items():
        grouped[row['pack']].append(path)
    with TemporaryDirectory(dir=target.parent, prefix=f'.{NAME}-') as scratch:
        temporary = Path(scratch)
        if temporary.parent != target.parent or temporary.resolve(strict=True) != temporary:
            raise ValueError('bedroom_hotel_private_temporary_directory_changed')
        staged = []
        with IMAGE.open('rb') as stream:
            archive = Archive(IMAGE, stream, budget)
            if any(archive.packs[fnv(owner)][1] != width for owner, width in spans.items()):
                raise ValueError('bedroom_hotel_archive_span_changed')
            for owner, paths in sorted(grouped.items()):
                archive.read_pack(owner, maximum_width=PACK_MEMORY_CAP)
                for path in paths:
                    budget.check()
                    payload, decoded_sha = decode_exact(archive, files[path], verified_buffer_limit=BUFFER_DECODE_CAP)
                    relative = LAYER / aliases[path]
                    destination = temporary / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with destination.open('xb') as output:
                        output.write(payload)
                    staged.append({'logical_path': aliases[path], 'relative_file': relative.as_posix(), 'donor_path': path,
                                   'sha256': decoded_sha, 'size': len(payload)})
                    del payload
                archive.opened.clear()
                archive.total_read = 0
        if source_stamp(IMAGE) != before or source_stamp(host) != host_before:
            raise ValueError('bedroom_hotel_source_changed_during_stage')
        manifest = {'kind': 'violet_station_asset_substitution', 'asset_set': ASSET_SET, 'delivery_mode': 'model_only',
                    'native_control': CONTROL, 'native_run': CONTROL, 'native_model': {'logical_path': HOTEL_MODEL, 'pack': pack},
                    'stock_collision_path': STOCK_COLLIDER, 'stock_collision_owner': host_catalogue[fnv(STOCK_COLLIDER)][0],
                    'source_closure_sha256': digest, 'files': staged, 'sources_unchanged': True,
                    'decoded_renderer_bytes': sum(row['size'] for row in staged),
                    'native_scene_owner_replaced': False, 'visible_geometry_verified': False}
        manifest_rows(manifest, files, aliases, digest, pack)
        with (temporary / 'receipt.json').open('x', encoding='utf-8') as out:
            json.dump(manifest, out, separators=(',', ':'))
            out.write('\n')
        temporary.rename(target)
    print(json.dumps({'ingredient': NAME, 'renderer_files': len(staged), 'source_closure_sha256': digest,
                      'decoded_renderer_bytes': sum(row['size'] for row in staged), 'model_only': True}), flush=True)


if __name__ == '__main__':
    try:
        stage()
    except (OSError, KeyError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_bedroom_hotel_stage_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
