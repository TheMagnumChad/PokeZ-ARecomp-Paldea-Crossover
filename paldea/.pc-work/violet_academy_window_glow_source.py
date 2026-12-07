"""Inspect the exact original Academy glow object and its immediate render dependencies."""

from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))

from violet_scene_academy_reception_closure import SOURCE_JOB, SOURCE_SHA
from violet_scene_academy_reception_source import (
    EXACT_LOBBY, FOLDER, IMAGE, MODEL_SPAN, OWNER, PACK, SCENE_PATH, SIBLING, TRANSITION,
    admitted, local_path, mesh_parts, reviewed_pair, scene_models, verify_academy_source_index,
)
from violet_scene_academy_render_closure import material_bindings, string_at
from violet_scene_bedroom_mother_actor import direct_strings, nested_reader
from violet_scene_compose import object_graph
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv, literal_paths, model_mesh_refs
from violet_scene_enrollment_attribution import require
from violet_scene_house_basecolor_stage import bntx_info
from violet_scene_stage import source_stamp
from za_native_hotel_saved_pose_compare import released_report


MESH, MATERIAL = (str(PurePosixPath(TRANSITION).with_suffix(s)) for s in ('.trmsh', '.trmtr'))
GLOW = 'a_t01_i01_glow_01'
TEXTURE = GLOW + '_alb.bntx'
TEXTURE_PATHS = (f'{FOLDER}/{TEXTURE}', TEXTURE)
COMPONENTS = ('trinity_AnimationComponent', 'pe_SimpleNode', 'trinity_ScriptComponent')
POSE = ((1., 1., 1.), (0., 0., 0.), (0., 0., 0.))
PACK_CAP = 8 << 20
RESOURCE = re.compile(r'(?:[A-Za-z0-9_-]+/){0,12}[A-Za-z0-9_-]{1,120}\.[A-Za-z0-9]{1,12}')


def authority(report):
    model = report['original_other_models'][TRANSITION]
    mat = model['materials'][MATERIAL]
    require(report['kind'] == 'violet_original_academy_omitted_model_comparison'
            and report['native_read_ordinals'] == [1185, 1187] and report['asset_bytes_emitted'] == 0
            and model['directory_owners'] == [PACK] and model['model']['decoded_size_declared'] == 300
            and set(model['meshes']) == {MESH} and set(model['materials']) == {MATERIAL}
            and (mat['rows'], mat['unparsed_bindings']) == (1, 0)
            and mat['surface_bindings'] == [dict(material_ordinal=0, material=GLOW, binding_ordinal=0,
                                                 role='BaseColorMap', slot=1, literal=TEXTURE)],
            'academy_glow_released_authority_changed')
    return model


def exact_scene_model(actual, expected):
    pose = actual['original_parent_srt']
    require(pose == POSE and dict(actual, original_parent_srt=[list(lane) for lane in pose]) == expected
            and actual['node_path'] == [1, 0]
            and actual['sibling_component_types'] == list(COMPONENTS), 'academy_glow_exact_root_changed')


def rooted_components(body, expected, budget):
    exact_scene_model(scene_models(body, budget)[TRANSITION], expected)
    reader = _Reader(memoryview(body), budget)
    roots = reader.root.vector(4, 5, required=True)
    graph = object_graph(reader, roots)
    found = {}
    for at in graph[roots[1]][5][1:]:
        node = graph[at]
        kind = node[1].decode('ascii')
        nested = nested_reader(reader, node)
        fields = {} if nested is None else {
            str(slot): value for slot, value in direct_strings(nested.root).items() if RESOURCE.fullmatch(value)
        }
        found[kind] = {'payload_bytes': node[3], 'typed_nested_root': nested is not None,
                       'direct_resource_literals': fields}
    require(tuple(found) == COMPONENTS, 'academy_glow_sibling_order_changed')
    return found


def covered_read(archive, owners, reads, path, cap, *, decode=True):
    candidates = owners[fnv(path)]
    if len(candidates) != 1:
        return {'directory_owners': candidates, 'status': 'missing_or_ambiguous_owner'}, None
    owner, = candidates
    span = archive.packs[fnv(owner)]
    read = reads.get(span)
    if read is None or span[1] > PACK_CAP or (owner not in archive.opened and len(archive.opened) >= 4):
        return {'directory_owners': candidates, 'indexed_span': span, 'status': 'no_bounded_whole_stock_read'}, None
    archive.read_pack(owner, maximum_width=PACK_CAP)
    if decode:
        meta, body = admitted(archive, owner, path, cap, read)
    else:
        meta, _ = archive.member(owner, fnv(path), decode=False)
        require(meta is not None and 0 < meta['decoded_size_declared'] <= cap, 'academy_glow_member_header_outside_bound')
        body = None
    return dict(meta, logical_path=path, stock_read_ordinal=read[0], status='whole_owner'), body


def material_projection(body, expected_digest, budget):
    require(sha256(body).hexdigest() == expected_digest, 'academy_glow_exact_material_digest_changed')
    reader = _Reader(memoryview(body), budget)
    material, = reader.root.vector(1, 1, required=True)
    require(string_at(reader.table(material), 0) == GLOW.encode('ascii'), 'academy_glow_exact_material_row_changed')
    bindings, failures, row_count = material_bindings(body, budget)
    require(row_count == 1 and len(bindings) <= 64 and all(row['material'] == GLOW for row in bindings),
            'academy_glow_typed_material_scope_changed')
    base = [row for row in bindings if row['role'] == 'BaseColorMap']
    primary = [row for row in base if row['slot'] == 1]
    exact_primary = len(primary) == 1 and primary[0]['binding_ordinal'] == 0 and primary[0]['literal'] == TEXTURE
    unique_texture = exact_primary and all(row['literal'] == TEXTURE for row in base)
    return {'material': GLOW, 'typed_texture_bindings': bindings, 'unparsed_bindings': failures,
            'exact_original_primary_base_color': exact_primary, 'base_color_resolution_unambiguous': unique_texture,
            'material_texture_inventory_complete': not failures}


def main():
    report = released_report(SOURCE_JOB, SOURCE_SHA)
    pinned = authority(report)
    _, _, held, entered, (_, _, visible) = reviewed_pair()
    reads = {}
    for ordinal, (_, start, width, millis) in enumerate(entered, 1):
        if millis <= visible:
            reads.setdefault((start, width), (ordinal, start, width, millis))
    require(reads.get(EXACT_LOBBY[1:3]) == EXACT_LOBBY and reads.get(MODEL_SPAN, (None,))[0] == 1187
            and not any(at < base + size and base < at + width for _, at, width, _ in held
                        for base, size in (EXACT_LOBBY[1:3], MODEL_SPAN)), 'academy_glow_stock_arrival_pair_changed')
    verify_academy_source_index()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 17
    exact_paths = (*TEXTURE_PATHS, MESH)
    keys = {fnv(path) for path in exact_paths}
    require(len(keys) == len(exact_paths), 'academy_glow_exact_key_collision')
    owners = archive_members(IMAGE, stamp[0], keys, budget)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs[fnv(PACK)] == MODEL_SPAN and archive.packs[fnv(OWNER)] == EXACT_LOBBY[1:3],
                'academy_glow_known_pack_span_changed')
        siblings = {}
        for scene in (SCENE_PATH, SIBLING):
            meta, body = admitted(archive, OWNER, scene, 3856, EXACT_LOBBY)
            prior = report['scenes'][scene]
            require(meta == prior['member'], 'academy_glow_original_scene_seal_changed')
            siblings[scene] = rooted_components(body, prior['models'][TRANSITION], budget)
        model_read = reads[MODEL_SPAN]
        meta, body = admitted(archive, PACK, TRANSITION, 300, model_read)
        count, refs = model_mesh_refs(body, TRANSITION)
        require(meta == pinned['model'] and count == 1 and
                {local_path(ref, '.trmsh') for ref in refs} == {MESH}, 'academy_glow_model_or_mesh_link_changed')
        other = sorted(path for path in literal_paths(body, budget) if not path.endswith(('.trmsh', '.trmtr')))
        require(len(other) <= 3, 'academy_glow_model_additional_resource_bound')
        material, body = admitted(archive, PACK, MATERIAL, 16 << 10, model_read)
        projection = material_projection(body, pinned['materials'][MATERIAL]['digest'], budget)
        matching_paths = [path for path in TEXTURE_PATHS if owners[fnv(path)]]
        texture = {path: {'directory_owners': owners[fnv(path)], 'status': 'not_opened_ambiguous_logical_path'}
                   for path in matching_paths}
        if len(matching_paths) == 1 and projection['base_color_resolution_unambiguous']:
            path, = matching_paths
            record, payload = covered_read(archive, owners, reads, path, 4 << 20)
            texture[path] = dict(record, bntx=bntx_info(payload) if payload else None)
        elif len(matching_paths) == 1:
            texture[matching_paths[0]]['status'] = 'not_opened_unproved_base_color_binding'
        mesh, body = covered_read(archive, owners, reads, MESH, 64 << 10)
        parts, buffer = [], None
        if body is not None:
            try:
                buffer_path, parts = mesh_parts(body, budget)
            except ValueError:
                budget.check()
                mesh['part_projection'] = 'withheld_existing_parser_shape'
            else:
                require(0 < len(parts) <= 24 and all(part['material'] == GLOW for part in parts),
                        'academy_glow_mesh_parts_outside_exact_material')
                directory = archive_members(IMAGE, stamp[0], {fnv(buffer_path)}, budget)
                buffer, _ = covered_read(archive, directory, reads, buffer_path, 4 << 20, decode=False)
        require(archive.total_read <= 24 << 20, 'academy_glow_aggregate_pack_bound')
    require(source_stamp(IMAGE) == stamp, 'academy_glow_original_source_changed')
    return dict(kind='violet_academy_exact_window_glow_source', prior_source_sha256=SOURCE_SHA,
                model=meta, other_model_resource_literals=other, material=dict(material, **projection), parts=parts,
                mesh=mesh, buffer=buffer, texture=texture, scene_siblings=siblings,
                scene_siblings_agree=siblings[SCENE_PATH] == siblings[SIBLING],
                original_pose_preserved=True, visibly_aligned_glow_verified=False,
                runtime_animation_verified=False, asset_bytes_written=0)


if __name__ == '__main__':
    require(not sys.argv[1:], 'academy_glow_no_arguments_expected')
    print(json.dumps(main(), allow_nan=False), flush=True)
