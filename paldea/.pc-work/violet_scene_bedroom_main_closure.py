"""Admit the exact bedroom main render closure and collider by verified archive metadata."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import PurePosixPath
import re
from time import monotonic

from violet_scene_academy_dependencies import resolve
from violet_scene_academy_render_closure import exact_encoded_sha, material_bindings
from violet_scene_bedroom_owner_probe import DATA, FRAME, FRAME_SHA, IMAGE, ROOM, RUN, bounded, source_stamp
from violet_scene_bedroom_children_probe import PARENT_SHA, target_path
from violet_scene_dependencies import Archive, MAX_BYTES, MiB, _Budget, archive_members, fnv, model_mesh_refs
from violet_scene_house_dependency_probe import collider_report
from violet_scene_room_family import read_member
from violet_scene_stage import extra_witnesses
from violet_scene_station_assets import receipt


CHILD_SHA = '5d6f7a44bd109697504a30944fed10f5a6ab742032bfdc1adf6762a26a7f789c'
FOLDER = f'field_graphic/common_model/{ROOM}'
MODEL = f'{FOLDER}/{ROOM}.trmdl'
COLLISION = f'{FOLDER}/{ROOM}_col.trcol'
OWNER = f'arc/field_graphiccommon_model{ROOM}{ROOM}_24hour.tracm.trpak'
CORE = {MODEL: ('trinity_ModelComponent', 0xc82026edbe866621),
        COLLISION: ('trinity_CollisionComponent', 0x26639be792f3bfd9)}
OWNER_LIMIT = 32 * MiB
TEXTURE_LIMIT = 512
DESCRIPTOR_LIMIT = 12
EDGE_LIMIT = 48
DECODE_TOTAL = 12 * MiB
EXTERNAL_OWNER_LIMIT = 8


def exact_children(previous):
    source = previous['children']['obj']
    if (previous['source_unchanged'] is not True or previous['parent_receipt_sha256'] != PARENT_SHA
            or previous['native_frame'] != FRAME or previous['native_frame_sha256'] != FRAME_SHA
            or source['logical_path'] != target_path('obj')
            or not any(row['ordinal'] == 800 for row in source['native_phase_complete_encoded_member_read']['baseline_reads'])):
        raise ValueError('bedroom_main_child_source_witness_changed')
    bindings = previous['typed_object_asset_bindings']
    for path, (kind, key) in CORE.items():
        exact = [row for row in bindings if row.get('logical_path') == path and row['component'] == kind]
        if (len(exact) != 1 or fnv(path) != key or exact[0]['member_hash'] != f'{key:016x}' or exact[0]['owner'] != OWNER
                or exact[0]['status'] not in ('unique_catalogue_owner_outside_metadata_read_bound', 'exact_typed_member_metadata')):
            raise ValueError('bedroom_main_exact_typed_pair_ownership_changed')
    return source['member'], [row for row in bindings if row.get('logical_path') not in CORE]


def literal_edges(path, asset, budget, suffixes):
    return [('strict_length_prefixed_literal', path, literal, paths)
            for (_, literal), paths in extra_witnesses({path: asset}, (), budget).items() if literal.endswith(suffixes)]


def exact_texture_set(archive, image, size, available, budget):
    roles = defaultdict(Counter)
    typed_failures, strict = [], set()
    material_groups = 0
    materials = {path: asset for path, asset in available.items() if path.endswith('.trmtr')}
    for path, (_, payload) in materials.items():
        try:
            rows, failures, groups = material_bindings(payload, budget)
        except ValueError:
            budget.check()
            typed_failures.append({'material_member': path, 'reason': 'typed_material_root_refused'})
            continue
        typed_failures.extend(dict(failure, material_member=path) for failure in failures)
        material_groups += groups
        for row in rows:
            roles[(path, row['literal'])][row['role']] += 1
        strict.update((path, literal) for (_, literal) in extra_witnesses({path: available[path]}, (), budget)
                      if literal.endswith('.bntx'))
    names = sorted(set(roles) | strict)
    queries = {}
    for path, literal in names[:TEXTURE_LIMIT]:
        folder = PurePosixPath(path).parent
        queries[(path, literal)] = sorted({literal, str(folder / literal)}) if '/' not in literal else [literal]
    paths = {path for options in queries.values() for path in options}
    if len({fnv(path) for path in paths}) != len(paths):
        raise ValueError('bedroom_main_texture_candidate_hash_collision')
    directory = archive_members(image, size, {fnv(path) for path in paths}, budget) if paths else {}
    results, failed_owners, attempted, cached = [], {}, set(), {}
    for (material, literal), options in queries.items():
        row = {'material_member': material, 'literal': literal, 'typed_roles': dict(roles.get((material, literal), {})),
               'strict_literal_witness': (material, literal) in strict}
        results.append(row)
        hits = [(path, directory[fnv(path)]) for path in options if directory[fnv(path)]]
        if len(hits) != 1 or len(hits[0][1]) != 1:
            row.update(status='no_unique_exact_catalogue_owner', catalogue_hits=hits)
            continue
        path, (owner,) = hits[0]
        row.update(logical_path=path, source_pack=owner, member_hash=f'{fnv(path):016x}')
        interval = archive.packs.get(fnv(owner))
        if interval is not None:
            row['indexed_owner_span'] = interval[1]
        if interval is None or (owner not in archive.opened and owner not in attempted and len(attempted) >= EXTERNAL_OWNER_LIMIT):
            row['status'] = 'texture_owner_metadata_scope_bound'
            continue
        if (refusal := failed_owners.get(owner)) is not None:
            row['status'] = refusal
            continue
        if monotonic() >= budget.deadline - .3:
            row['status'] = 'texture_owner_metadata_time_bound'
            continue
        if path not in cached:
            if owner not in archive.opened:
                attempted.add(owner)
            try:
                entry, _ = archive.member(owner, fnv(path), decode=False)
                if not entry or entry['member_hash'] != row['member_hash'] or entry['encoding'] not in ('oodle', 'stored'):
                    row['status'] = 'texture_member_absent_or_encoding_unverified'
                    continue
                cached[path] = dict(entry, encoded_sha256=exact_encoded_sha(archive, owner, path, entry))
            except (KeyError, ValueError) as error:
                failed_owners[owner] = ('texture_owner_archive_byte_bound' if str(error) == 'dependency_pack_read_bound'
                                         else 'texture_owner_metadata_refused')
                row['status'] = failed_owners[owner]
                continue
        row.update(status='exact_texture_encoded_metadata', member=cached[path])
    untied = [{'material_member': parent, 'literal': literal} for parent, literal in sorted(strict - roles.keys())]
    return {'typed_material_group_count': material_groups, 'texture_reference_count': len(names),
            'queries_beyond_bound': len(names) - len(queries), 'texture_members': results, 'unbound_literal_texture_references': untied,
            'unqueried_texture_reference_sample': [{'material_member': path, 'literal': literal}
                                                  for path, literal in names[TEXTURE_LIMIT:TEXTURE_LIMIT + 48]],
            'unresolved_material_binding_shapes': typed_failures,
            'texture_closure_complete': (bool(materials) and len(names) == len(results) and not typed_failures and not untied
                                         and all(row['status'] == 'exact_texture_encoded_metadata' for row in results))}


def audit(archive, image, size, budget):
    directory = archive_members(image, size, {key for _, key in CORE.values()}, budget)
    if any(directory[key] != [OWNER] for _, key in CORE.values()):
        raise ValueError('bedroom_main_live_catalogue_owner_changed')
    interval = archive.packs.get(fnv(OWNER))
    if interval is None:
        raise ValueError('bedroom_main_owner_index_missing')
    scope = {'owner': OWNER, 'indexed_span': interval[1], 'exact_owner_read_cap': OWNER_LIMIT}
    if interval[1] > OWNER_LIMIT:
        return {'main_owner': scope, 'main_render_closure_complete': False, 'core_members': [],
                'unproven_dependencies': ['exact_main_owner_exceeds_scoped_bounded_read']}
    archive.read_pack(OWNER, maximum_width=OWNER_LIMIT)
    available, core, undecoded, opened = {}, [], [], {OWNER}
    remaining = DECODE_TOTAL
    for path, (_, key) in CORE.items():
        entry, payload, error = read_member(archive, OWNER, key, min(remaining, MAX_BYTES))
        if error:
            undecoded.append({'path': path, 'reason': error, 'member': entry})
        else:
            available[path] = entry, payload
            core.append(dict(entry, logical_path=path))
            remaining -= len(payload)
    if MODEL not in available or COLLISION not in available:
        return {'main_owner': scope, 'main_render_closure_complete': False, 'core_members': core, 'unproven_dependencies': undecoded}

    collider = collider_report(available[COLLISION][1])
    try:
        model_count, mesh_refs = model_mesh_refs(available[MODEL][1], MODEL)
    except ValueError:
        budget.check()
        return {'main_owner': scope, 'main_render_closure_complete': False, 'core_members': core,
                'main_collider_metadata': collider, 'unproven_dependencies': [{'path': MODEL, 'reason': 'typed_mesh_reader_refused'}]}
    typed_mesh = [('typed_model_mesh_reference', MODEL, literal, paths) for literal, paths in mesh_refs.items()]
    model_literals = literal_edges(MODEL, available[MODEL], budget, ('.trmtr', '.trmbf'))
    model_edges = [*typed_mesh, *model_literals]
    mesh_and_material = resolve(archive, image, size, model_edges[:EDGE_LIMIT], opened, budget)
    undecoded.extend({'parent': parent, 'literal': literal, 'reason': 'model_reference_query_bound'}
                     for _, parent, literal, _ in model_edges[EDGE_LIMIT:EDGE_LIMIT * 2])
    edges, encoded_buffers = list(mesh_and_material), {}

    def decode_descriptors(rows, suffix):
        nonlocal remaining
        for row in rows:
            if row['status'] != 'exact_archive_member_metadata' or not row['path'].endswith(suffix) or row['path'] in available:
                continue
            path = row['path']
            if len(available) >= DESCRIPTOR_LIMIT:
                undecoded.append({'path': path, 'reason': 'bedroom_descriptor_count_bound'})
                continue
            entry, payload, error = read_member(archive, row['owner'], fnv(path), min(remaining, MAX_BYTES))
            if error:
                undecoded.append({'path': path, 'reason': error, 'member': entry})
                continue
            available[path] = entry, payload
            core.append(dict(entry, logical_path=path))
            remaining -= len(payload)

    decode_descriptors(mesh_and_material, '.trmsh')
    mesh_edges = [edge for path, asset in available.items() if path.endswith('.trmsh')
                  for edge in literal_edges(path, asset, budget, ('.trmbf', '.trmtr'))]
    edges.extend(resolve(archive, image, size, mesh_edges[:EDGE_LIMIT], opened, budget))
    undecoded.extend({'parent': parent, 'literal': literal, 'reason': 'mesh_reference_query_bound'}
                     for _, parent, literal, _ in mesh_edges[EDGE_LIMIT:EDGE_LIMIT * 2])
    decode_descriptors(edges, '.trmtr')
    for row in edges:
        if row['status'] == 'exact_archive_member_metadata' and row['path'].endswith('.trmbf') and row['path'] not in encoded_buffers:
            path, entry = row['path'], row['member']
            encoded_buffers[path] = dict(entry, logical_path=path, encoded_sha256=exact_encoded_sha(archive, row['owner'], path, entry))

    textures = exact_texture_set(archive, image, size, available, budget)
    recognized = {(edge['parent'], edge['literal']) for edge in edges}
    extra = [{'parent': path, 'literal': literal} for path, literal in extra_witnesses(available, (), budget)
             if path != COLLISION and (path, literal) not in recognized and not (path.endswith('.trmtr') and literal.endswith('.bntx'))]
    unresolved = [row for row in edges if row['status'] != 'exact_archive_member_metadata']
    unresolved.extend(undecoded)
    if model_count != len(typed_mesh) or not typed_mesh:
        unresolved.append({'path': MODEL, 'reason': 'typed_mesh_reference_names_incomplete'})
    mesh_paths = [path for path in available if path.endswith('.trmsh')]
    for path in mesh_paths:
        if not any(row['parent'] == path and row.get('path') in encoded_buffers for row in edges):
            unresolved.append({'path': path, 'reason': 'resolved_buffer_from_mesh_not_witnessed'})
    materials = [row for row in core if row['logical_path'].endswith('.trmtr')]
    if not materials:
        unresolved.append({'path': MODEL, 'reason': 'decoded_material_dependency_not_witnessed'})
    missing_textures = [{'parent': row['material_member'], 'literal': row['literal'],
                         'reason': row['status'] if row['typed_roles'] else 'no_typed_material_binding'}
                        for row in textures['texture_members'] if row['status'] != 'exact_texture_encoded_metadata' or not row['typed_roles']]
    complete = (bool(mesh_paths) and bool(materials) and bool(encoded_buffers) and not unresolved and not extra and not missing_textures
                and textures['texture_closure_complete'])
    return {'main_owner': scope, 'core_members': core, 'main_collider_metadata': collider,
            'typed_model_mesh_reference_count': model_count, 'main_descriptor_edges': edges,
            'encoded_mesh_buffers': list(encoded_buffers.values()), 'main_render_closure_complete': complete,
            'unproven_dependencies': [*unresolved, *extra, *missing_textures], 'materials_and_textures': textures,
            'unqueried_descriptor_edge_count': max(0, len(model_edges) - EDGE_LIMIT) + max(0, len(mesh_edges) - EDGE_LIMIT),
            'raw_bounded_pack_bytes_read': archive.total_read}


def main():
    raw, _ = bounded(DATA / 'violet-native-bedroom-children-witness-01.json', 128 * 1024)
    if sha256(raw).hexdigest() != CHILD_SHA:
        raise ValueError('bedroom_main_accepted_child_digest_changed')
    object_member, outside = exact_children(json.loads(raw))
    current = receipt(DATA / 'input-receipt.json')
    native = receipt(RUN / 'receipt.json')
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * MiB)
    if (current['violet_version'] != '4.0.0' or not current['both_inputs_ready'] or not current['source_files_unchanged']
            or sha256(index).hexdigest() != native['bound_sha256']['source_romfs_index']):
        raise ValueError('bedroom_main_mounted_input_changed')
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 26
    with IMAGE.open('rb') as stream:
        result = audit(Archive(IMAGE, stream, budget), IMAGE, stamp[0], budget)
    if source_stamp(IMAGE) != stamp:
        raise ValueError('bedroom_main_source_image_changed')
    result.update(accepted_children_sha256=CHILD_SHA, exact_object_scene_member=object_member,
                  additional_scene_assets_outside_main_scope=outside, source_unchanged=True, staged_payloads=0,
                  native_renderer_or_collider_verified=False)
    with (DATA / 'violet-native-bedroom-main-admission-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'core_members': len(result['core_members']), 'main_owner_indexed_span': result['main_owner']['indexed_span'],
                      'main_render_closure_complete': result['main_render_closure_complete'],
                      'unproven_main_dependencies': len(result['unproven_dependencies']), 'staged_payloads': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, ValueError, TypeError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_bedroom_main_admission_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
