"""Stage Mother’s original 42-file render set under its exact donor paths."""

from collections import Counter, defaultdict
from hashlib import file_digest
import json
from pathlib import Path, PurePosixPath
import re
from tempfile import TemporaryDirectory
from time import monotonic

from violet_mother_message_table import IMAGE, TRACE_SHA, accepted_trace, source_stamp
from violet_mother_model_closure import EXPECTED, LOD_PATHS, MATERIAL, RIG, ROOT_DECODED_SHA, ROOT_ENCODED_SHA, ROOT_PROOF_SHA, asset_candidates
from violet_mother_model_paths import LOCATOR_OWNER, verified_json
from violet_mother_model_root import MODEL, MODEL_BYTES, OWNER_RANGE
from violet_scene_academy_hotel_stage import decode_exact, encoded_metadata
from violet_scene_academy_render_closure import exact_encoded_sha
from violet_scene_dependencies import Archive, MAX_BYTES, MiB, _Budget, archive_members, fnv
from violet_scene_stage import asset_path
from violet_scene_station_assets import LAYER
from za_native_scene_delivery import ingredient


NAME = 'violet-mother-render-identity-01'
CLOSURE_SHA = '380cb52e6d3fe981ce2548c2a84fbbe36c6c3ae5cb3c047af0079e8f5c6d3b4c'
FILE_COUNT = 42
LEAF_CAP, DECODED_CAP, PACK_CAP = min(MAX_BYTES, 8 * MiB), 32 * MiB, 40 * MiB
CLOSURE_PACKED_BYTES = 2_178_560
HEX = re.compile(r'[0-9a-f]{64}')
SUFFIX_COUNTS = {'.trmdl': 1, '.trmsh': 3, '.trmtr': 1, '.trskl': 1, '.trmbf': 3, '.bntx': 33}
LOD_BUFFER_SIZES = ((899992, 395055), (228512, 124009), (97576, 49697))


def stage_inventory(proof):
    lods, material, skeleton = proof['lod_meshes'], proof['material'], proof['skeleton']
    root = proof['root']
    if (proof['kind'] != 'violet_mother_model_dependency_closure' or proof['source_unchanged'] is not True
            or proof['accepted_root_proof_sha256'] != ROOT_PROOF_SHA or proof['native_kitchen_trace_sha256'] != TRACE_SHA
            or proof['direct_catalogue_closure_complete'] is not True or proof['decoded_descriptors'] != 5
            or proof['staged_files'] != 0 or proof['vertex_buffer_texture_or_motion_payloads_decoded'] != 0
            or [row['logical_path'] for row in lods] != list(LOD_PATHS) or [row['lod'] for row in lods] != [0, 1, 2]
            or material['logical_path'] != MATERIAL or material['remaining_binding_refusals'] or skeleton['logical_path'] != RIG
            or (root['logical_path'], root['decoded_size_declared'], root['encoded_sha256'], root['decoded_sha256'])
            != (MODEL, MODEL_BYTES, ROOT_ENCODED_SHA, ROOT_DECODED_SHA)):
        raise ValueError('mother_render_stage_exact_closure_receipt_refused')
    if any(row['buffer_source_slot'] != 2 or row['mesh_part_names_missing_from_material']
           or row['unresolved_mesh_material_parts'] or row['buffer_directory_link']['literal'] != row['buffer_literal'] for row in lods):
        raise ValueError('mother_render_stage_exact_lod_link_refused')
    textures = material['texture_directory_links']
    if len(textures) != 33 or {row['literal'] for row in textures} != {row['literal'] for row in material['typed_texture_bindings']}:
        raise ValueError('mother_render_stage_exact_typed_texture_set_refused')
    buffers = [lod['buffer_directory_link'] for lod in lods]
    if any(row['owner_pack'] != LOCATOR_OWNER or (row['member']['decoded_size_declared'], row['member']['encoded_bytes']) != sizes
           for row, sizes in zip(buffers, LOD_BUFFER_SIZES)):
        raise ValueError('mother_render_stage_verified_buffer_sizes_changed')
    internal_textures = [row['member']['decoded_size_declared'] for row in textures if row['owner_pack'] == LOCATOR_OWNER]
    external_tex_owners = {row['owner_pack'] for row in textures if row['owner_pack'] != LOCATOR_OWNER}
    if (len(internal_textures) != 14 or sum(internal_textures) != 6_579_744 or max(internal_textures) != 1_405_040
            or len(external_tex_owners) != 19):
        raise ValueError('mother_render_stage_verified_texture_inventory_bounds_changed')

    inventory = {}
    spans = {LOCATOR_OWNER: OWNER_RANGE}
    for source in (root, *lods, material, skeleton):
        path = asset_path(source['logical_path'])
        if (path in inventory or source['pack'] != LOCATOR_OWNER or source['member_hash'] != f'{fnv(path):016x}'
                or source['decoded_size_declared'] != (MODEL_BYTES if path == MODEL else EXPECTED[path])
                or not HEX.fullmatch(source['encoded_sha256']) or not HEX.fullmatch(source['decoded_sha256'])):
            raise ValueError('mother_render_stage_exact_descriptor_identity_changed')
        inventory[path] = {'owner': LOCATOR_OWNER, 'member': encoded_metadata(source),
                           'encoded_sha256': source['encoded_sha256'], 'decoded_sha256': source['decoded_sha256']}
    for row in [*buffers, *textures]:
        path = asset_path(row['logical_path'])
        owner = row['owner_pack']
        interval = tuple(row['indexed_owner_range'])
        suffix = '.bntx' if row['declared_resource_role'] == 'texture' else '.trmbf'
        if (row['status'] != 'unique_directory_owner' or path in inventory or path not in asset_candidates(row['literal'])
                or not path.endswith(suffix) or row['member_hash'] != f'{fnv(path):016x}'
                or len(interval) != 2 or not 0 < interval[1] <= PACK_CAP or spans.setdefault(owner, interval) != interval):
            raise ValueError('mother_render_stage_exact_direct_resource_identity_changed')
        pinned = {'owner': owner}
        if owner == LOCATOR_OWNER or 'member' in row:
            member = row['member']
            if member['pack'] != owner or member['member_hash'] != row['member_hash'] or not HEX.fullmatch(row['encoded_sha256']):
                raise ValueError('mother_render_stage_exact_resource_metadata_changed')
            pinned.update(member=member, encoded_sha256=row['encoded_sha256'])
        inventory[path] = pinned
    if (len(inventory) != FILE_COUNT or len({path.casefold() for path in inventory}) != FILE_COUNT
            or len({fnv(path) for path in inventory}) != FILE_COUNT
            or Counter(PurePosixPath(path).suffix for path in inventory) != SUFFIX_COUNTS
            or len(spans) != 20 or sum(width for _, width in spans.values()) != CLOSURE_PACKED_BYTES
            or max(width for _, width in spans.values()) != OWNER_RANGE[1]):
        raise ValueError('mother_render_stage_inventory_count_path_or_pack_bound')
    return inventory, spans


def preflight(archive, inventory, spans):
    if any(archive.packs.get(fnv(owner)) != interval for owner, interval in spans.items()):
        raise ValueError('mother_render_stage_source_owner_ranges_changed')
    grouped = defaultdict(list)
    for path, source in sorted(inventory.items()):
        grouped[source['owner']].append(path)
    ready = {}
    for owner, paths in sorted(grouped.items()):
        archive.read_pack(owner, maximum_width=PACK_CAP)
        for path in paths:
            pinned = inventory[path]
            entry, _ = archive.member(owner, fnv(path), decode=False)
            if (not entry or entry['pack'] != owner or entry['member_hash'] != f'{fnv(path):016x}'
                    or not 0 < entry['encoded_bytes'] <= spans[owner][1]
                    or not 0 < entry['decoded_size_declared'] <= LEAF_CAP or entry['encoding'] not in ('stored', 'oodle')
                    or ('member' in pinned and entry != pinned['member'])):
                raise ValueError('mother_render_stage_exact_source_metadata_or_member_size_refused')
            encoded_sha = exact_encoded_sha(archive, owner, path, entry)
            if pinned.get('encoded_sha256', encoded_sha) != encoded_sha:
                raise ValueError('mother_render_stage_encoded_source_identity_changed')
            ready[path] = dict(entry, logical_path=path, encoded_sha256=encoded_sha)
            if 'decoded_sha256' in pinned:
                ready[path]['decoded_sha256'] = pinned['decoded_sha256']
    total = sum(row['decoded_size_declared'] for row in ready.values())
    if not 0 < total <= DECODED_CAP or len(ready) != FILE_COUNT or archive.total_read != sum(width for _, width in spans.values()):
        raise ValueError('mother_render_stage_exact_decoded_volume_or_pack_read_bound')
    return ready, total


def write_verified(temporary, archive, ready, budget):
    files = []
    for path, source in ready.items():
        budget.check()
        payload, digest = decode_exact(archive, source)
        relative = LAYER / path
        destination = temporary / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as output:
            output.write(payload)
        if destination.resolve(strict=True) != destination or destination.stat().st_size != source['decoded_size_declared']:
            raise ValueError('mother_render_stage_private_output_path_or_size_changed')
        with destination.open('rb') as readback:
            if file_digest(readback, 'sha256').hexdigest() != digest:
                raise ValueError('mother_render_stage_private_output_digest_changed')
        files.append({'logical_path': path, 'relative_file': relative.as_posix(), 'size': len(payload), 'sha256': digest,
                      'source_pack': source['pack'], 'source_member_hash': source['member_hash'],
                      'source_encoded_sha256': source['encoded_sha256'], 'complete_readback': True})
        del payload
    return files


def stage():
    target = ingredient(NAME)
    if target.exists():
        raise ValueError('mother_render_stage_private_ingredient_already_exists')
    inventory, spans = stage_inventory(verified_json('violet-native-mother-model-closure-01.json', CLOSURE_SHA))
    accepted_trace()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 38
    catalogue = archive_members(IMAGE, before[0], set(map(fnv, inventory)), budget)
    if any(catalogue[fnv(path)] != [source['owner']] for path, source in inventory.items()):
        raise ValueError('mother_render_stage_source_catalogue_ownership_changed')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        ready, total = preflight(archive, inventory, spans)
        target.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=target.parent, prefix=f'.{NAME}-') as scratch:
            temporary = Path(scratch)
            if temporary.parent != target.parent or temporary.resolve(strict=True) != temporary:
                raise ValueError('mother_render_stage_private_temporary_directory_changed')
            files = write_verified(temporary, archive, ready, budget)
            if source_stamp(IMAGE) != before or len(files) != FILE_COUNT or sum(row['size'] for row in files) != total:
                raise ValueError('mother_render_stage_source_or_readback_inventory_changed')
            manifest = {'kind': 'violet_mother_render_identity', 'ingredient': NAME, 'original_root_path': MODEL,
                        'accepted_closure_receipt_sha256': CLOSURE_SHA, 'accepted_root_proof_sha256': ROOT_PROOF_SHA,
                        'native_kitchen_trace_sha256': TRACE_SHA, 'original_owner_index_ranges': spans,
                        'files': files, 'decoded_renderer_bytes': total, 'sources_unchanged': True,
                        'original_paths_and_bytes_preserved': True, 'native_actor_registration_verified': False}
            with (temporary / 'receipt.json').open('x', encoding='utf-8') as out:
                json.dump(manifest, out, separators=(',', ':'))
                out.write('\n')
            temporary.rename(target)
    print(json.dumps({'ingredient': NAME, 'staged_files': len(files), 'decoded_renderer_bytes': total,
                      'exact_source_owners': len(spans), 'complete_readbacks': len(files)}), flush=True)


if __name__ == '__main__':
    try:
        stage()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'mother_render_identity_stage_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
