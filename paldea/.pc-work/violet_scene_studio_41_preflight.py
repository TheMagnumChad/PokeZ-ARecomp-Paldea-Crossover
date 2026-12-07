"""Test one exact lattice split of Studio primitive 39 without writing a collider."""

from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_studio_39_preflight import (COLLISION, DATA_BYTES, ITEM_ORDINAL, LEGACY_SHA, LAYER, NAME, PRIVATE,
                                             RELOCATED_RECEIPT_SHA, RELOCATED_SHA, SOURCE_SHA, SHAPE_TAG,
                                             checked_payloads, data_range, decode_staged, flag_tag_metadata, indexes,
                                             ingredient, inspect_type, require, restore_for_check, sealed_json,
                                             section_targets, verify_geometry)
from violet_scene_collision_convert import enclosed_bounds, normal
from violet_scene_house_collision_stage import UNITS, dot, grid_edge_point, grid_edge_split
from violet_scene_bedroom_collision_partition import edges


PAIR_PREFLIGHT_SHA = '7988d35967d0f79802701e85aa1573e528060d11d8330650216f2ec91eff3fae'
PRIMITIVE, LEAF, LANE = 39, 4, 2
INACTIVE = ((255, 0),) * 3


def lane_bounds(row, lane):
    return tuple((row[8 * axis + lane], row[8 * axis + 4 + lane]) for axis in range(3))


def split_witness(points, faces, spare, section, existing_bounds):
    a, b, c, d = faces[PRIMITIVE]
    if c != d or len({a, b, c}) != 3:
        return {'outcome': 'exact_last_primitive_is_not_a_triangle'}
    if spare is None:
        return {'outcome': 'no_unreferenced_typed_vertex_slot'}
    split = grid_edge_split(points, (a, b, c))
    if split is None:
        return {'outcome': 'no_interior_integer_lattice_point_on_any_last_triangle_edge'}
    _, start, end, tip, _, divisions = split
    _, midpoint = grid_edge_point(points, points, split)
    edge = tuple(b - a for a, b in zip(points[start], points[end]))
    shift = tuple(b - a for a, b in zip(points[start], midpoint))
    strictly_on_edge = not any(normal(points[start], points[end], midpoint)) and 0 < dot(edge, shift) < dot(edge, edge)
    new_points = list(points)
    new_points[spare] = midpoint
    children = ((start, spare, tip), (spare, end, tip))
    parent = normal(points[a], points[b], points[c])
    child_normals = [normal(*(new_points[index] for index in tri)) for tri in children]
    orientation = all(dot(child, parent) > 0 for child in child_normals)
    normal_sum = tuple(map(sum, zip(*child_normals))) == parent
    world_origin, steps, grid_origin = section
    grid = [tuple((value + base) / UNITS / step - origin
                  for value, base, step, origin in zip(point, world_origin, steps, grid_origin)) for point in new_points]
    original, first, second = enclosed_bounds(grid, ((a, b, c), *children))
    combined = tuple((min(low, other_low), max(high, other_high)) for (low, high), (other_low, other_high) in zip(first, second))
    exact_bounds = original == combined == existing_bounds
    existing_edge = {start, end}
    shared_edge = sum(any({left, right} == existing_edge for left, right in edges(tuple(dict.fromkeys(face))))
                      for face in faces[:PRIMITIVE])
    fits = strictly_on_edge and orientation and normal_sum and exact_bounds and all(0 <= value <= 65535 for value in midpoint)
    return {'outcome': 'exact_lattice_split_and_bounds' if fits else 'exact_lattice_or_bounds_refused',
            'edge_lattice_divisions': divisions, 'point_strictly_inside_integer_edge': strictly_on_edge,
            'both_children_nondegenerate_with_same_winding': orientation, 'integer_face_normal_sum_exact': normal_sum,
            'two_tight_child_boxes_union_matches_original_leaf_bounds': exact_bounds,
            'point_fits_unsigned_16_bit_vertex_coordinates': all(0 <= value <= 65535 for value in midpoint),
            'other_primitives_with_same_source_index_perimeter': shared_edge}


def inspect_candidate(payload, prior):
    verify_geometry(payload, DATA_BYTES)
    _, meta = inspect_type(payload)
    types, _ = decode_staged(payload, meta, count_includes_null=True, split_high_prefix=True, allow_unambiguous_zero=True)
    index = indexes(payload, types)
    items = dict(enumerate(index['resolved_item_records'], 1))
    begin, end = data_range(payload)
    data = memoryview(payload)[begin:end]
    section = items[9]['data_offset']
    require(section_targets(data, section, items) == (10, ITEM_ORDINAL, 12, 13), 'studio_41_exact_section_links_changed')
    tree, faces, vertices, flags = (items[key] for key in (10, ITEM_ORDINAL, 12, 13))
    face_at, vertex_at, flag_at = (row['data_offset'] for row in (faces, vertices, flags))
    records = tuple(struct.iter_unpack('<4B', data[face_at:face_at + 4 * faces['count']]))
    points = tuple(struct.iter_unpack('<3H', data[vertex_at:vertex_at + vertices['count'] - 2]))
    require(len(records) == 40 and len(points) == 68 and face_at + 4 * len(records) == len(data) == 1904,
            'studio_41_exact_primitive_and_vertex_allocations_changed')
    vertex_ids = {item for face in records for item in face}
    require(0 < len(vertex_ids) <= 24 and max(vertex_ids) < 24 and all(points[i] == points[i % 24] for i in range(24, 68)),
            'studio_41_exact_repeated_vertex_padding_changed')
    unused = [index for index in range(24, 68) if index not in vertex_ids]
    zeros = [index for index in unused if not any(points[index])]
    spare = (zeros or unused or [None])[0]
    leaf_at = tree['data_offset'] + 28 * LEAF
    leaf = data[leaf_at:leaf_at + 28]
    inactive = lane_bounds(leaf, LANE) == INACTIVE
    part = [row for row in prior['target_leaf_occupancy'] if row['primitive_ordinal'] == PRIMITIVE]
    require(part == [{'primitive_ordinal': 39, 'leaf_node_ordinal': 4, 'physical_lane': 1, 'active_lanes_in_leaf': 2}]
            and [leaf[24], leaf[25]] == [38, 39] and inactive and lane_bounds(leaf, 3) == INACTIVE
            and leaf[24 + LANE] == 1, 'studio_41_exact_existing_leaf_and_inactive_third_lane_changed')
    tag, = [row for row in items.values() if row['type_name'] == SHAPE_TAG]
    metadata = flag_tag_metadata(data[flag_at:flag_at + flags['count']], data[tag['data_offset']:tag['data_offset'] + 8 * tag['count']])
    require(metadata['nonterminal_shape_tag_keys'] == prior['nonterminal_shape_tag_keys'] == [0, 74]
            and metadata['final_ffff_record_key'] == prior['final_ffff_record_key'] == 1022,
            'studio_41_exact_shape_tag_boundaries_changed')
    next_start = min(row['data_offset'] for row in items.values() if row['data_offset'] > flag_at)
    flags_available = next_start - flag_at
    require(flags_available == flags['count'] == 10, 'studio_41_exact_flag_item_span_changed')
    geometry = tuple(struct.unpack_from(fmt, data, section + offset) for fmt, offset in (('<3i', 16), ('<3f', 28), ('<3h', 40)))
    return {'source_primitive_ordinal': PRIMITIVE, 'split_geometry': split_witness(points, records, spare, geometry, lane_bounds(leaf, 1)),
            'allocated_vertex_slots': len(points), 'unreferenced_repeated_vertex_slots': len(unused),
            'unreferenced_zero_vertex_slots': len(zeros), 'selected_unreferenced_vertex_slot': spare,
            'selected_vertex_initially_zero': spare in zeros,
            'leaf_node_ordinal': LEAF, 'candidate_new_leaf_lane': LANE, 'lane_has_exact_inactive_bounds': inactive,
            'inactive_lane_has_nonzero_original_child_code': bool(leaf[24 + LANE]),
            'primitive_allocation_bytes_at_40_and_41': [160, 164], 'existing_primitive_array_ends_at_data_tail': True,
            'flag_allocation_bytes_at_40_and_41': [flags_available, (41 + 3) // 4], 'independent_flag_relocation_required': True,
            'candidate_added_numeric_shape_keys': [80, 81], 'keys_above_last_nonterminal_and_below_terminator': 74 < 80 <= 81 < 1022,
            'shape_tag_interval_or_material_semantics_verified': False}


def main():
    prior = sealed_json(PRIVATE / 'runs/paldea-unified-violet-studio-39-post-tag-pair-01/child.log', PAIR_PREFLIGHT_SHA)
    require(prior['exact_relocated_sha256'] == RELOCATED_SHA and prior['exact_original_sha256'] == LEGACY_SHA
            and prior['proven_original_ac_pair'] is False, 'studio_41_exact_prior_pair_refusal_changed')
    root = ingredient(NAME)
    manifest = sealed_json(root / 'receipt.json', RELOCATED_RECEIPT_SHA)
    row, = [item for item in manifest['files'] if item['logical_path'] == COLLISION]
    require((row['sha256'], row['size']) == (RELOCATED_SHA, 4792), 'studio_41_exact_relocated_asset_changed')
    (_, asset), = checked_payloads(root, [row], LAYER)
    require(sha256(restore_for_check(asset)).hexdigest() == SOURCE_SHA, 'studio_41_relocated_identity_readback_changed')
    report = inspect_candidate(asset, prior)
    print(json.dumps(dict(report, exact_relocated_sha256=RELOCATED_SHA, writer_or_runtime_claim=False, payload_output_bytes=0),
                     allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'studio_41_preflight_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
