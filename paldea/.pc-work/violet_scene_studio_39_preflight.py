"""Check only the last two exact Studio primitives for a surface-preserving 39-record trial."""

from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_native_collision_relocation_audit import SMALL_ITEMS_SHA, SMALL_GEOMETRY_SHA, sealed_json
from violet_scene_academy_floor_material_probe import SHAPE_TAG
from violet_scene_academy_hotel_capacity import section_targets
from violet_scene_collision_convert import data_range, item, normal, planar_quad
from violet_scene_collision_index import indexes
from violet_scene_collision_tags import DATA, DONOR, staged_collision
from violet_scene_collision_tna import decode_staged
from violet_scene_collision_type_audit import inspect_type
from violet_scene_enrollment_attribution import PRIVATE, require
from violet_scene_house_collision_stage import dot
from violet_scene_legacy_geometry import vertex
from violet_scene_native_geometry import mesh_tree
from violet_scene_station_assets import checked_payloads
from violet_scene_studio_primitive_relocation import (COLLISION, DATA_BYTES, ITEM_ORDINAL, LAYER, NAME, SOURCE_SHA,
                                                     restore_for_check, verify_geometry)
from za_native_scene_delivery import ingredient


RELOCATED_SHA = '6f89b8d05975a1416bd66d663ecaf5feee0cf68f1b24da61cc364e38b9b7ccb4'
RELOCATED_RECEIPT_SHA = 'eab257db29224539681983475d59168b78890374dfde1179f2a7f8d9b80a57ed'
LEGACY_SHA = '6df6e865cd3bbd14363efb66c4da63858734d0062e674c24ef7c80ef7bf7d014'
LEGACY_RECEIPT_SHA = '3e72c247d95b6db287d9eff5f9ed09b31339d5de9292135d87fdc00b6143d89a'
LEGACY_LAYOUT_SHA = '5142ae46cef7a58e5eda01fb6c8fe4399f8556cbedd5d20543ce4f461cd08492'
TAIL = (38, 39)
POST_TAG_PAIR = (37, 38)
TAIL_PREFLIGHT_SHA = '07aefb6e52244a76032ea7ed1930de740d0cf014058c6a0d8d59db716c79c798'


def converter_order(vertices, source_faces):
    require(len(vertices) == len(source_faces) == 24, 'studio_39_original_counts_changed')
    result = []
    remaining = 16
    for parent, face in enumerate(source_faces):
        a, b, c, d = face
        require(max(face) < len(vertices) and len(set(face[:3])) == 3, 'studio_39_legacy_face_indices_changed')
        if remaining and len(set(face)) == 4 and planar_quad(vertices, face):
            result.extend(((parent, 0, (a, b, c, c)), (parent, 1, (a, c, d, d))))
            remaining -= 1
        else:
            result.append((parent, None, face))
    require(not remaining and len(result) == 40, 'studio_39_existing_converter_order_changed')
    return result


def legacy_order(payload, old, layout):
    require(layout['matching_layouts'] == [{'domain_offset': 16, 'domain_vector_lanes': 4, 'codec_offset': 48,
             'offset_first': True, 'widths': [11, 11, 10]}] and layout['sha256'] == old['sha256'] == LEGACY_SHA,
            'studio_39_legacy_codec_proof_changed')
    begin, end = data_range(payload)
    data = memoryview(payload)[begin:end]
    rows = old['resolved_item_records']
    section, sections = item(rows, 'hkcdStaticMeshTree::Section')
    faces, face_count = item(rows, 'hkcdStaticMeshTree::Primitive')
    packed, vertex_count = item(rows, 'unsigned int')
    require(sections == 1 and face_count == vertex_count == 24 and faces - section == 96
            and packed == faces + 4 * face_count and packed + 4 * vertex_count <= len(data), 'studio_39_legacy_span_changed')
    origin, steps = (struct.unpack_from('<3f', data, section + offset) for offset in (48, 60))
    vertices = [vertex(word, (11, 11, 10), origin, steps) for word, in struct.iter_unpack('<I', data[packed:packed + 4 * vertex_count])]
    return converter_order(vertices, tuple(struct.iter_unpack('<4B', data[faces:packed])))


def tail_quad(lineage, points, pair=TAIL):
    parent, part, first = lineage[pair[0]]
    other, other_part, second = lineage[pair[1]]
    if parent != other or (part, other_part) != (0, 1):
        return {'proven_original_ac_pair': False, 'snapped_quad_geometry': None}
    a, b, c, repeat = first
    oa, oc, d, other_repeat = second
    require((a, c, c, d) == (oa, oc, repeat, other_repeat) and len({a, b, c, d}) == 4,
            'studio_39_tail_ac_index_contract_changed')
    a, b, c, d = (points[index] for index in (a, b, c, d))
    reference, opposite = normal(a, b, c), normal(a, c, d)
    agree = dot(reference, opposite) > 0
    return {'proven_original_ac_pair': True, 'source_primitive_ordinal': parent,
            'snapped_quad_geometry': {'distinct_corners': len({a, b, c, d}) == 4,
                'exact_integer_coplanarity': any(reference) and dot(reference, tuple(last - first for first, last in zip(a, d))) == 0,
                'both_ac_halves_nonzero_same_winding': agree,
                'four_corner_turns_strictly_convex': all(dot(reference, turn) > 0 for turn in (normal(b, c, d), normal(c, d, a), normal(d, a, b)))}}


def target_leaves(tree, blob, targets=TAIL):
    internal = set(tree['internal_node_indices'])
    require(len(blob) == 28 * len(tree['bounds_consistent_child_codes']), 'studio_39_tree_row_extent_changed')
    found = {}
    for node, children in enumerate(tree['bounds_consistent_child_codes']):
        if node in internal:
            continue
        row = blob[28 * node:28 * (node + 1)]
        active = [(lane, row[24 + lane]) for lane in range(4)
                  if all(row[8 * axis + lane] <= row[8 * axis + 4 + lane] for axis in range(3))]
        require([face for _, face in active] == children, 'studio_39_leaf_lane_readback_changed')
        for lane, face in active:
            if face in targets:
                require(face not in found, 'studio_39_duplicate_target_leaf')
                found[face] = {'primitive_ordinal': face, 'leaf_node_ordinal': node, 'physical_lane': lane,
                               'active_lanes_in_leaf': len(children)}
    require(set(found) == set(targets), 'studio_39_target_leaf_missing')
    return {'target_leaf_occupancy': list(found.values()), 'retiring_39_keeps_its_leaf_nonempty': found[39]['active_lanes_in_leaf'] > 1}


def flag_tag_metadata(flags, tags):
    require(len(flags) == 10 and not any(flags) and len(tags) == 3 * 8, 'studio_39_native_flag_or_tag_span_changed')
    rows = tuple(struct.iter_unpack('<IHH', tags))
    keys = [key for key, _, _ in rows]
    require(keys == sorted(set(keys)) and rows[-1][1:] == (65535, 0)
            and all(key < 80 and value != 65535 and tail == 0 for key, value, tail in rows[:-1]),
            'studio_39_stock_shape_tag_record_contract_changed')
    return {'two_bit_flag_bytes_at_40': len(flags), 'two_bit_flag_bytes_required_at_39': (39 + 3) // 4,
            'retired_flag_lane_value': flags[-1] >> 6, 'nonterminal_shape_tag_keys': keys[:-1],
            'nonterminal_keys_in_tail_candidate_range': [key for key in keys[:-1] if 76 <= key < 80],
            'final_ffff_record_key': keys[-1], 'shape_tag_interval_or_material_semantics_verified': False}


def inspect_candidate(payload, lineage, stock, pair=TAIL):
    verify_geometry(payload, DATA_BYTES)
    _, meta = inspect_type(payload)
    types, _ = decode_staged(payload, meta, count_includes_null=True, split_high_prefix=True, allow_unambiguous_zero=True)
    io = indexes(payload, types)
    items = dict(enumerate(io['resolved_item_records'], 1))
    begin, end = data_range(payload)
    data = memoryview(payload)[begin:end]
    at = items[9]['data_offset']
    tree_id, face_id, vertex_id, flag_id = section_targets(data, at, items)
    require((tree_id, face_id, vertex_id, flag_id) == (10, ITEM_ORDINAL, 12, 13), 'studio_39_exact_section_links_changed')
    face, vertex, flags = (items[key] for key in (face_id, vertex_id, flag_id))
    faces = tuple(struct.iter_unpack('<4B', data[face['data_offset']:face['data_offset'] + 4 * face['count']]))
    points = tuple(struct.iter_unpack('<3H', data[vertex['data_offset']:vertex['data_offset'] + vertex['count'] - 2]))
    require(tuple(row[2] for row in lineage) == faces, 'studio_39_original_converter_lineage_does_not_match_live_asset')
    tree = mesh_tree(data, items[tree_id], points, faces)
    require(tree['internal_node_indices'] == stock['tree']['internal_node_indices'] and tree['indexed_primitives'] == 40,
            'studio_39_original_tree_control_changed')
    tag, = [row for row in items.values() if row['type_name'] == SHAPE_TAG]
    tree_item = items[tree_id]
    tree_blob = data[tree_item['data_offset']:tree_item['data_offset'] + 28 * tree_item['count']]
    targets = tuple(sorted(set(pair) | {39}))
    return {**tail_quad(lineage, points, pair), **target_leaves(tree, tree_blob, targets), **flag_tag_metadata(
        data[flags['data_offset']:flags['data_offset'] + flags['count']], data[tag['data_offset']:tag['data_offset'] + 8 * tag['count']])}


def post_tag_compaction(report, prior):
    leaves = {row['primitive_ordinal']: row for row in report['target_leaf_occupancy']}
    require(prior['proven_original_ac_pair'] is False
            and (prior['exact_relocated_sha256'], prior['exact_original_sha256']) == (RELOCATED_SHA, LEGACY_SHA)
            and prior['nonterminal_shape_tag_keys'] == report['nonterminal_shape_tag_keys'] == [0, 74]
            and prior['final_ffff_record_key'] == report['final_ffff_record_key'] == 1022
            and prior['retired_flag_lane_value'] == report['retired_flag_lane_value'] == 0
            and prior['target_leaf_occupancy'] == [leaves[38], leaves[39]], 'studio_39_exact_tail_diagnostic_changed')
    origin_37, retired_38, moved_39 = (leaves[index] for index in (37, 38, 39))
    remaining = retired_38['active_lanes_in_leaf'] - 1
    candidates = report['nonterminal_shape_tag_keys']
    compaction = {37: 37, 38: 37, 39: 38}
    boundaries = [key // 2 for key in candidates]
    new_boundaries = [compaction.get(ordinal, ordinal) for ordinal in boundaries]
    same_band = all(candidates[-1] <= 2 * ordinal and 2 * ordinal + 1 < report['final_ffff_record_key']
                    for ordinal in (*compaction, *compaction.values()))
    vertex_geometry = report['snapped_quad_geometry']
    geometric_fit = report['proven_original_ac_pair'] and vertex_geometry is not None and all(vertex_geometry.values())
    report.update(candidate_original_primitive_pair=POST_TAG_PAIR,
                  candidate_compacted_original_to_destination=list(compaction.items()),
                  tag_boundary_ordinal_candidates_unchanged=new_boundaries == boundaries,
                  tail_part_key_ranges_stay_in_same_numeric_band=same_band,
                  retiring_original_38_keeps_its_leaf_nonempty=remaining > 0,
                  resulting_active_lanes_in_retired_leaf=remaining,
                  candidate_keeps_original_grid_surface_and_nonempty_leaves=geometric_fit and remaining > 0)
    if geometric_fit and remaining > 0 and new_boundaries == boundaries and same_band:
        report['required_geometry_edits_if_admitted'] = {
            'item_11_record_count': 39, 'merged_quad_ordinal': 37, 'following_primitive_compacts_39_to_38': True,
            'update_quad_leaf_and_ancestor_bounds': origin_37, 'retire_original_38_leaf_lane': retired_38,
            'reindex_original_39_leaf_lane_to_38': moved_39,
            'vertex_grid_section_and_simd_extents_expected_unchanged': True,
            'shape_tag_and_palette_changes_proven_unnecessary': False}
    return report


def main():
    require(sys.argv[1:] in ([], ['--post-74-pair']), 'studio_39_scope_argument_changed')
    alternate = bool(sys.argv[1:])
    root = ingredient(NAME)
    manifest = sealed_json(root / 'receipt.json', RELOCATED_RECEIPT_SHA)
    row, = [entry for entry in manifest['files'] if entry['logical_path'] == COLLISION]
    claim = manifest['primitive_relocation']
    require((row['sha256'], row['size'], claim['output_sha256'], claim['source_sha256'], claim['output_offset'])
            == (RELOCATED_SHA, 4792, RELOCATED_SHA, SOURCE_SHA, DATA_BYTES), 'studio_39_exact_live_relocation_claim_changed')
    (_, asset), = checked_payloads(root, [row], LAYER)
    require(sha256(restore_for_check(asset)).hexdigest() == SOURCE_SHA, 'studio_39_relocated_identity_readback_changed')
    sealed_json(ingredient(DONOR) / 'receipt.json', LEGACY_RECEIPT_SHA)
    _, original, legacy = staged_collision(DONOR)
    require((original['logical_path'], original['sha256'], original['size']) == (COLLISION, LEGACY_SHA, 5920),
            'studio_39_exact_legacy_source_changed')
    old = sealed_json(DATA / 'violet-collision-item-types-01.json', SMALL_ITEMS_SHA)['violet']
    layout = sealed_json(DATA / 'violet-collision-legacy-section-scan-01.json', LEGACY_LAYOUT_SHA)
    stock = sealed_json(DATA / 'violet-native-collision-quantization-01.json', SMALL_GEOMETRY_SHA)
    report = inspect_candidate(asset, legacy_order(legacy, old, layout), stock, POST_TAG_PAIR if alternate else TAIL)
    if alternate:
        prior = sealed_json(PRIVATE / 'runs/paldea-unified-violet-studio-39-preflight-01/child.log', TAIL_PREFLIGHT_SHA)
        report = post_tag_compaction(report, prior)
    print(json.dumps(dict(report, exact_relocated_sha256=RELOCATED_SHA, exact_original_sha256=LEGACY_SHA,
                          writer_or_runtime_claim=False, payload_output_bytes=0), allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'studio_39_preflight_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
