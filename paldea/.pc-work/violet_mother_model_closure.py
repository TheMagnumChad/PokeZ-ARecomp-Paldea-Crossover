"""Read the five exact Mother descriptors and seal their direct render links."""

import json
from pathlib import PurePosixPath
from posixpath import join, normpath
import re
from time import monotonic

from story_avatar_binding_probe import child_rows, skeleton_names
from story_avatar_footwear_closure import owner_edges
from violet_mother_message_companion import candidate_reads
from violet_mother_message_table import DATA, IMAGE, TRACE_SHA, accepted_trace, source_stamp
from violet_mother_model_paths import FOLDER, LOCATOR_OWNER, MODEL_LABEL, verified_json
from violet_mother_model_root import MODEL, MODEL_KEY, OWNER_RANGE, PROOF_SHA
from violet_scene_academy_render_closure import exact_encoded_sha, material_bindings, string_at
from violet_scene_bedroom_material_recheck import EMPTY, inspect_binding
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_house_material_stage import read_text_field
from violet_scene_room_family import read_member
from violet_scene_stage import asset_path
from za_native_station_asset_identity import member_coverage


ROOT_PROOF_SHA = '4842db19f88a695b8c639353e16a5f464cf7a19313c682e73713759d8c3779b5'
ROOT_DECODED_SHA = 'dc1156bdf6b3d59e92216240ec469f9d2b8b9f12b0e19ed39cfa910c9fc57f45'
ROOT_ENCODED_SHA = 'c8cc9c8023a7d3457c50c6d774ea77ca65fe3eb2dc80bd2b8126b3592b1fb55e'
LOD_PATHS = tuple(f'{FOLDER}/{MODEL_LABEL}{suffix}.trmsh' for suffix in ('', '_lod1', '_lod2'))
MATERIAL, RIG = f'{FOLDER}/{MODEL_LABEL}.trmtr', f'{FOLDER}/{MODEL_LABEL}.trskl'
EXPECTED = dict(zip((*LOD_PATHS, MATERIAL, RIG), (29456, 8624, 6096, 19904, 28520)))
ROLE = {'.trmsh': 'mesh', '.trmtr': 'material', '.trskl': 'skeleton'}
PATH_TOKEN = re.compile(r'(?:\.\./){0,8}(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:bntx|trmbf)')
CATALOGUE_ROOTS = ('chara/', 'field_graphic/', 'pokemon/', 'system_resource/', 'texture/')
TEXTURE_CAP = 48


def accepted_root():
    proof = verified_json('violet-native-mother-model-root-01.json', ROOT_PROOF_SHA)
    root = proof['archive_member']
    if (proof['kind'] != 'violet_mother_model_root_preflight' or proof['source_unchanged'] is not True
            or proof['accepted_model_path_proof_sha256'] != PROOF_SHA or proof['native_kitchen_trace_sha256'] != TRACE_SHA
            or proof['logical_path'] != MODEL or proof['decoded_members'] != 1 or proof['dependency_payloads_decoded'] != 0
            or proof['descriptor_shape']['mesh_reference_count'] != 3
            or (root['pack'], root['member_hash'], root['decoded_sha256'], proof['encoded_member_sha256'])
            != (LOCATOR_OWNER, f'{MODEL_KEY:016x}', ROOT_DECODED_SHA, ROOT_ENCODED_SHA)):
        raise ValueError('mother_closure_exact_root_proof_changed')
    dependencies = proof['direct_descriptor_dependencies']
    if len(dependencies) != 5 or {row['logical_path_candidate'] for row in dependencies} != EXPECTED.keys():
        raise ValueError('mother_closure_exact_descriptor_set_changed')
    pinned = {}
    for row in dependencies:
        path = row['logical_path_candidate']
        role = ROLE[PurePosixPath(path).suffix]
        entry = row['same_root_owner_member_metadata']
        expected_scope = 'mesh_vector' if role == 'mesh' else 'length_prefixed_descriptor_string'
        if (row['role_from_suffix'] != role or row['literal'] != PurePosixPath(path).name
                or row['source_pointer_scope'] != expected_scope or row['exact_unique_catalogue_owner'] is not True
                or row['catalogue_owners'] != [LOCATOR_OWNER]
                or (entry['pack'], entry['member_hash'], entry['decoded_size_declared']) != (LOCATOR_OWNER, f'{fnv(path):016x}', EXPECTED[path])
                or row['member_hash'] != entry['member_hash'] or entry['encoding'] not in ('stored', 'oodle')):
            raise ValueError('mother_closure_exact_lod_material_or_rig_evidence_changed')
        pinned[path] = entry
    return proof, pinned


def asset_candidates(literal, *, folder=FOLDER):
    if not PATH_TOKEN.fullmatch(literal):
        raise ValueError('mother_closure_reference_literal_not_safe')
    if literal.startswith(CATALOGUE_ROOTS):
        return [asset_path(literal)]
    path = normpath(join(folder, literal))
    if not path.startswith(CATALOGUE_ROOTS):
        raise ValueError('mother_closure_reference_escapes_known_archive_root')
    if literal.startswith('../') or literal.endswith('.trmbf'):
        return [asset_path(path)]
    return sorted({asset_path(literal), asset_path(path)})


def mesh_links(payload, budget):
    root = _Reader(memoryview(payload), budget).root
    buffer = read_text_field(root, 2)[2].decode('ascii')
    if not buffer.endswith('.trmbf') or not PATH_TOKEN.fullmatch(buffer):
        raise ValueError('mother_closure_expected_typed_mesh_buffer_sibling')
    entries = child_rows(root, 1)
    if not 0 < len(entries) <= 32:
        raise ValueError('mother_closure_mesh_entry_count_bound')
    names = set()
    rows = 0
    unresolved = []
    for ordinal, mesh in enumerate(entries):
        parts = child_rows(mesh, 4)
        if not 0 < len(parts) <= 32:
            unresolved.append({'mesh_ordinal': ordinal, 'reason': 'material_part_vector_refused'})
            continue
        for part in parts:
            try:
                name = read_text_field(part, 3)[2].decode('ascii')
                if not re.fullmatch(r'[A-Za-z0-9_. -]{1,160}', name):
                    raise ValueError('mother_closure_mesh_material_part_name_refused')
            except (ValueError, UnicodeDecodeError):
                budget.check()
                unresolved.append({'mesh_ordinal': ordinal, 'reason': 'material_part_name_refused'})
                continue
            names.add(name)
        rows += len(parts)
    return {'mesh_entry_count': len(entries), 'mesh_material_part_rows': rows, 'material_part_names': sorted(names),
            'unresolved_mesh_material_parts': unresolved, 'buffer_literal': buffer, 'buffer_source_slot': 2}


def material_links(payload, budget):
    bindings, refusals, count = material_bindings(payload, budget)
    reader = _Reader(memoryview(payload), budget)
    rows = tuple(reader.table(at) for at in reader.root.vector(1, 32, required=True))
    if len(rows) != count or not rows:
        raise ValueError('mother_closure_material_entry_count_bound')
    names = [string_at(row, 0).decode('ascii') for row in rows]
    if len(set(names)) != len(names) or any(not re.fullmatch(r'[A-Za-z0-9_. -]{1,160}', name) for name in names):
        raise ValueError('mother_closure_material_names_refused')
    unresolved = []
    recovered = 0
    for refusal in refusals:
        if refusal['reason'] != 'texture_binding_refused':
            unresolved.append(refusal)
            continue
        material, binding = refusal['material_ordinal'], refusal['binding_ordinal']
        table = reader.table(rows[material].vector(2, 32, required=True)[binding])
        checked = inspect_binding(table)
        fields = checked.get('resource_fields', ())
        named = [field for field in fields if field['slot'] in (1, 2) and field['state'] == 'bntx_string'
                 and PATH_TOKEN.fullmatch(field['literal'])]
        slot1_valid = any(field['slot'] == 1 and field['state'] in EMPTY for field in fields) or any(field['slot'] == 1 for field in named)
        # Optional scalar slots remain opaque. A conflicting named resource still blocks closure.
        extra = any('literal' in field and field not in named for field in fields)
        if not named or not slot1_valid or not checked.get('role_field_valid') or extra:
            unresolved.append(refusal)
            continue
        role = checked['role_field'].get('literal')
        for field in named:
            witness = {'material_ordinal': material, 'material': names[material], 'binding_ordinal': binding,
                       'role': role, 'slot': field['slot'], 'literal': field['literal']}
            if witness not in bindings:
                bindings.append(witness)
        recovered += 1
    if len(bindings) > 256 or len({row['literal'] for row in bindings}) > TEXTURE_CAP:
        raise ValueError('mother_closure_typed_texture_reference_bound')
    return {'material_names': names, 'typed_texture_bindings': bindings, 'remaining_binding_refusals': unresolved,
            'recovered_relative_or_optional_path_binding_rows': recovered}


def rig_summary(payload, budget):
    observed = skeleton_names(payload, budget)
    return {'present_root_slots': observed['present_root_slots'], 'name_vector_witnesses': [
        {'vector_slot': row['root_vector_slot'], 'element_name_slot': row['element_name_slot'],
         'ordered_name_count': len(row['ordered_names']), 'ordered_names_sha256': row['ordered_names_sha256']}
        for row in observed['ordered_name_vector_witnesses']], 'native_rig_or_motion_binding_verified': False}


def dependency_edges(archive, size, reads, lods, material, budget):
    buffers = {row['buffer_literal'] for row in lods}
    textures = {row['literal'] for row in material['typed_texture_bindings']}
    links = owner_edges(IMAGE, size, {literal: asset_candidates(literal) for literal in buffers | textures}, budget)
    for path, row in links.items():
        row['declared_resource_role'] = 'vertex_buffer' if path in buffers else 'texture'
        owner = row.get('owner_pack')
        if not owner:
            continue
        interval = archive.packs.get(fnv(owner))
        if interval is None or not 0 < interval[1]:
            row['status'] = 'unique_directory_owner_without_indexed_pack'
            continue
        row['indexed_owner_range'] = interval
        if owner != LOCATOR_OWNER:
            continue
        logical = row['logical_path']
        entry, _ = archive.member(LOCATOR_OWNER, fnv(logical), decode=False)
        if not entry or entry['pack'] != LOCATOR_OWNER or entry['member_hash'] != row['member_hash']:
            raise ValueError('mother_closure_same_owner_resource_metadata_missing')
        row.update(member=entry, encoded_sha256=exact_encoded_sha(archive, LOCATOR_OWNER, logical, entry),
                   native_complete_encoded_coverage=member_coverage(archive, LOCATOR_OWNER, logical, reads))
    return links


def main():
    root, pinned = accepted_root()
    trace = accepted_trace()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 17
    keys = {fnv(path) for path in (MODEL, *pinned)}
    if len(keys) != 6 or any(owners != [LOCATOR_OWNER] for owners in archive_members(IMAGE, before[0], keys, budget).values()):
        raise ValueError('mother_closure_current_model_descriptor_owners_changed')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(LOCATOR_OWNER)) != OWNER_RANGE:
            raise ValueError('mother_closure_verified_owner_span_changed')
        reads, crossing = candidate_reads(archive.end - archive.start, OWNER_RANGE, trace)
        if (crossing or member_coverage(archive, LOCATOR_OWNER, MODEL, reads) != root['native_encoded_coverage']
                or exact_encoded_sha(archive, LOCATOR_OWNER, MODEL, root['archive_member']) != ROOT_ENCODED_SHA):
            raise ValueError('mother_closure_verified_root_native_range_or_hash_changed')
        decoded = {}
        for path, expected in pinned.items():
            entry, payload, reason = read_member(archive, LOCATOR_OWNER, fnv(path), EXPECTED[path])
            if reason or len(payload) != EXPECTED[path] or any(entry[key] != value for key, value in expected.items()):
                raise ValueError('mother_closure_exact_same_owner_descriptor_decode_refused')
            decoded[path] = ({'logical_path': path, **entry, 'encoded_sha256': exact_encoded_sha(archive, LOCATOR_OWNER, path, entry),
                              'native_complete_encoded_coverage': member_coverage(archive, LOCATOR_OWNER, path, reads)}, payload)
        lods = [dict(decoded[path][0], lod=index, **mesh_links(decoded[path][1], budget)) for index, path in enumerate(LOD_PATHS)]
        material = dict(decoded[MATERIAL][0], **material_links(decoded[MATERIAL][1], budget))
        rig = dict(decoded[RIG][0], **rig_summary(decoded[RIG][1], budget))
        links = dependency_edges(archive, before[0], reads, lods, material, budget)
        if set(archive.opened) != {LOCATOR_OWNER} or archive.total_read != OWNER_RANGE[1]:
            raise ValueError('mother_closure_extra_owner_pack_read_refused')
    if source_stamp(IMAGE) != before:
        raise ValueError('mother_closure_violet_source_changed')
    for row in lods:
        row['buffer_directory_link'] = links[row['buffer_literal']]
        row['mesh_part_names_missing_from_material'] = sorted(set(row['material_part_names']) - set(material['material_names']))
    material['texture_directory_links'] = [row for _, row in sorted(links.items()) if row['declared_resource_role'] == 'texture']
    complete = (not material['remaining_binding_refusals'] and all(row['status'] == 'unique_directory_owner' for row in links.values())
                and all(not (row['mesh_part_names_missing_from_material'] or row['unresolved_mesh_material_parts']) for row in lods))
    result = {'kind': 'violet_mother_model_dependency_closure', 'accepted_root_proof_sha256': ROOT_PROOF_SHA,
              'native_kitchen_trace_sha256': TRACE_SHA, 'root': {'logical_path': MODEL, **root['archive_member'], 'encoded_sha256': ROOT_ENCODED_SHA},
              'lod_meshes': lods, 'material': material, 'skeleton': rig, 'direct_catalogue_closure_complete': complete,
              'source_unchanged': True, 'decoded_descriptors': len(decoded), 'owner_packs_opened': 1,
              'vertex_buffer_texture_or_motion_payloads_decoded': 0, 'staged_files': 0,
              'native_render_rig_or_motion_binding_verified': False}
    with (DATA / 'violet-native-mother-model-closure-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'decoded_descriptors': len(decoded), 'lods': len(lods), 'buffer_paths': len({row['buffer_literal'] for row in lods}),
                      'typed_texture_paths': len(material['texture_directory_links']), 'remaining_binding_refusals': len(material['remaining_binding_refusals']),
                      'direct_catalogue_closure_complete': complete, 'staged_files': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'mother_model_dependency_closure_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
