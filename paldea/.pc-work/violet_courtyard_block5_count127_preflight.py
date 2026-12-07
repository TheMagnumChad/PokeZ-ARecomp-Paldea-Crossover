"""Check the exact courtyard block 5 same-surface 128-to-127 candidate."""

import json
from pathlib import Path
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_academy_courtyard_partition_preflight import (COLLIDER_SHA, IMAGE, OWNER, PATH, PRIVATE, PRIOR_SHA, SPAN,
                                                        UNITS, Archive, _Budget, admitted_arrival, fnv, read_member,
                                                        require, section_grid_fits, snap, source_stamp, source_triangles)
from violet_native_collision_relocation_audit import BUILDING_GEOMETRY_SHA, BUILDING_RECEIPT_SHA, sealed_json
from violet_scene_academy_floor_material_probe import SHAPE_TAG
from violet_scene_academy_hotel_capacity import section_targets
from violet_scene_bedroom_collision_partition import edges
from violet_scene_collision_convert import data_range, normal
from violet_scene_collision_tags import children
from violet_scene_house_collision_stage import dot, grid_edge_point, grid_edge_split
from violet_scene_studio_41_preflight import lane_bounds
from za_native_gate_building_capacity import GATE_BUILDING_SHA, building_counts, load_typed_building
from za_native_gate_building_geometry import verify_geometry
from za_native_scene_delivery import ingredient


PLAN_SHA = '2166626f646d1424b45f1a4d63bfd3cb3967122684861b6be50a7aa13f3ae697'
GRID_SHA = '1b807f3f3300cebc585abd144b77214003c846978fa099dcd426f5d54e6c42c1'
RELOCATION_AUDIT_SHA = 'fdcffabdd8c42c2f088272ae3e59c1d5aa6229a48a5e3423fe379429771154ee'
BLOCK = {'block': 5, 'source_section': 1, 'first_triangle': [117, 0], 'last_triangle': [182, 1], 'primitive_count': 127,
         'vertex_count': 93, 'grid_span_xyz_units': [47384, 13052, 58733], 'reserved_slots_unresolved': 1}


def split_cell_tail(sections, points):
    cell = sections[1][:127]
    tail = cell[-1]
    require((len(cell), [cell[0].face, cell[0].part], [tail.face, tail.part])
            == (127, BLOCK['first_triangle'], BLOCK['last_triangle']), 'courtyard_count127_exact_cell_order_changed')
    keys = {key for row in cell for key in row.keys}
    grid_axes = tuple(zip(*(snap(points[key]) for key in keys)))
    bounds = tuple((min(axis), max(axis)) for axis in grid_axes)
    require(len(keys) == BLOCK['vertex_count'] and [high - low for low, high in bounds] == BLOCK['grid_span_xyz_units']
            and section_grid_fits(bounds), 'courtyard_count127_exact_cell_grid_span_changed')
    nominal = [points[key] for key in tail.keys]
    snapped = [snap(point) for point in nominal]
    split = grid_edge_split(snapped, (0, 1, 2))
    if split is None:
        return {'exact_surface_preserving_final_lattice_split': False, 'reason': 'final_triangle_no_interior_lattice_edge_point'}
    _, start, end, tip, _, divisions = split
    source_mid, midpoint = grid_edge_point(nominal, snapped, split)
    a, b, c = snapped[start], snapped[end], snapped[tip]
    edge = tuple(hi - lo for lo, hi in zip(a, b))
    shift = tuple(point - lo for lo, point in zip(a, midpoint))
    exact = not any(normal(a, b, midpoint)) and 0 < dot(edge, shift) < dot(edge, edge)
    parent = normal(*snapped)
    normals = (normal(a, midpoint, c), normal(midpoint, b, c))
    direction = all(dot(child, parent) > 0 for child in normals)
    area = tuple(map(sum, zip(*normals))) == parent
    error = max(abs(value - step / UNITS) for value, step in zip(source_mid, midpoint))
    unchanged_extent = all(low <= value <= high for (low, high), value in zip(bounds, midpoint))
    edge_key = {tail.keys[start], tail.keys[end]}
    outside = (*sections[0], *sections[1][len(cell):])
    external_edge_uses = sum(any({a, b} == edge_key for a, b in edges(row.keys)) for row in outside)
    midpoint_is_existing = any(snap(points[key]) == midpoint for key in keys)
    return {'exact_surface_preserving_final_lattice_split': exact and direction and area and unchanged_extent and error <= .5 / UNITS + 1e-12,
            'integer_edge_divisions': divisions, 'strictly_interior_on_original_edge': exact,
            'same_nonzero_winding_and_sum_of_normals': direction and area, 'snap_error_within_existing_half_cell': error <= .5 / UNITS + 1e-12,
            'preserves_cell_grid_extents': unchanged_extent, 'typed_split_edge_uses_outside_cell': external_edge_uses,
            'vertex_count_upper_bound_with_added_midpoint': len(keys) + 1,
            'midpoint_matches_an_existing_cell_grid_position': midpoint_is_existing}


def gate_tail_lane(data, tree, internals):
    matches = []
    start, count = tree['data_offset'], tree['count']
    require(start + 28 * count <= len(data), 'courtyard_count127_gate_tree_outside_data')
    for node in range(count):
        if node in internals:
            continue
        row = data[start + 28 * node:start + 28 * (node + 1)]
        active = [lane for lane in range(4) if all(low <= high for low, high in lane_bounds(row, lane))]
        matches.extend((node, lane, len(active)) for lane in active if row[24 + lane] == 127)
    require(len(matches) == 1, 'courtyard_count127_gate_tail_leaf_not_unique')
    node, lane, occupancy = matches[0]
    return {'stock_tail_leaf_node': node, 'stock_tail_physical_lane': lane, 'stock_tail_leaf_occupancy': occupancy,
            'remaining_lanes_after_retirement': occupancy - 1, 'retiring_127_keeps_leaf_nonempty': occupancy > 1}


def gate_arrays(items, data):
    tree, primitives, vertices, flags = (items[key] for key in (10, 11, 12, 13))
    require([(row['data_offset'], row['count']) for row in (tree, primitives, vertices, flags)]
            == [(608, 51), (2036, 128), (2548, 1076), (3624, 32)]
            and vertices['data_offset'] + vertices['count'] == flags['data_offset'] and len(data) == 3712,
            'courtyard_count127_exact_gate_array_offsets_changed')
    tag, = [row for row in items.values() if row['type_name'] == SHAPE_TAG]
    require((tag['data_offset'], tag['count']) == (160, 2), 'courtyard_count127_exact_gate_tag_span_changed')
    start = tag['data_offset']
    default, terminal = struct.iter_unpack('<IHH', data[start:start + 16])
    require(default == (0, 0, 0) and terminal[1:] == (65535, 0) and terminal[0] > 0, 'courtyard_count127_gate_tag_record_changed')
    part_key_high = (255, 253)
    primitive_end = primitives['data_offset'] + 4 * 127
    flag_bytes = [(count + 3) // 4 for count in (128, 127)]
    return {'flags_need_bytes_for_128_and_127': flag_bytes, 'flag_item_count_stays_32': flag_bytes == [32, 32],
            'primitive_tail_bytes_to_zero_in_place': vertices['data_offset'] - primitive_end,
            'only_variable_item_count_is_primitive_11': True, 'array_relocation_or_chunk_resize_required': False,
            'stock_default_shape_key': default[0], 'stock_terminal_shape_key': terminal[0],
            'part_key_upper_candidates_128_and_127': part_key_high,
            'both_numeric_part_key_ranges_below_original_terminator': max(part_key_high) < terminal[0],
            'original_courtyard_material_semantics_verified': False}


def exact_gate_layout(prior, verified):
    sealed_json(ingredient('exterior-gate-pair-identity-01') / 'receipt.json', BUILDING_RECEIPT_SHA)
    payload, rows = load_typed_building()
    counts = building_counts(payload, rows)
    stock = verify_geometry(payload, rows, counts)
    require(stock['verified'] and json.loads(json.dumps(stock)) == {key: verified[key] for key in stock}
            and verified['sha256'] == prior['sha256'] == GATE_BUILDING_SHA and counts['primitive_records'] == 128
            and prior['ptch_references'] == prior['same_data_start_ordinal_groups'] == [],
            'courtyard_count127_exact_gate_geometry_receipts_changed')
    for row, prior_row in zip(rows, prior['typed_item_records'], strict=True):
        require(row == {key: prior_row[key] for key in row}, 'courtyard_count127_exact_gate_item_receipt_changed')
    (_, start, stop), = [chunk for chunk in children(payload, 8, len(payload)) if chunk[0]['tag'] == 'INDX']
    require([info['tag'] for info, _, _ in children(payload, start, stop)] == ['ITEM'], 'courtyard_count127_gate_not_item_only')
    begin, end = data_range(payload)
    data = memoryview(payload)[begin:end]
    items = dict(enumerate(rows, 1))
    require(section_targets(data, items[9]['data_offset'], items) == (10, 11, 12, 13)
            and len(stock['internal_node_indices']) == 15, 'courtyard_count127_verified_gate_tree_or_links_changed')
    return data, items, set(stock['internal_node_indices'])


def exact_gate(prior, verified):
    data, items, internals = exact_gate_layout(prior, verified)
    return {**gate_arrays(items, data), **gate_tail_lane(data, items[10], internals)}


def exact_courtyard_triangles(grid, source):
    admitted_arrival()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 16
    entry = source['exact_member']
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN, 'courtyard_count127_exact_collider_owner_extent_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        actual, payload, refusal = read_member(archive, OWNER, fnv(PATH), entry['decoded_size_declared'])
        require(refusal is None and actual == entry and archive.total_read == SPAN[1], 'courtyard_count127_exact_collider_changed')
    sections, points = source_triangles(payload, budget, {row['section']: row for row in grid['sections']})
    return sections, points, stamp


def main():
    runs = PRIVATE / 'runs'
    plan = sealed_json(runs / 'paldea-violet-academy-courtyard-partition-preflight-01/child.log', PLAN_SHA)
    grid = sealed_json(runs / 'paldea-violet-academy-courtyard-grid-preflight-01/child.log', GRID_SHA)
    source = sealed_json(runs / 'paldea-violet-academy-courtyard-collision-01/child.log', PRIOR_SHA)
    gate = sealed_json(runs / 'paldea-unified-native-collision-relocation-audit-01/child.log', RELOCATION_AUDIT_SHA)['stock_templates']['gate_building_128']
    verified = sealed_json(runs / 'paldea-unified-za-gate-building-geometry-01/child.log', BUILDING_GEOMETRY_SHA)
    require(plan['cells'][5] == BLOCK and plan['collider_sha256'] == grid['collider_sha256'] == COLLIDER_SHA
            and plan['grid_preflight_sha256'] == GRID_SHA and plan['all_source_triangle_identities_covered']
            and plan['cuts_between_ac_halves'] == 0 and grid['all_triangle_results'] == {'positive_normal_dot': 469}
            and source['exact_member']['decoded_sha256'] == COLLIDER_SHA and UNITS == 512,
            'courtyard_count127_exact_cell_or_source_receipt_changed')
    sections, points, stamp = exact_courtyard_triangles(grid, source)
    cell = split_cell_tail(sections, points)
    native = exact_gate(gate, verified)
    require(source_stamp(IMAGE) == stamp, 'courtyard_count127_original_romfs_changed')
    print(json.dumps({'partition_receipt_sha256': PLAN_SHA, 'collider_sha256': COLLIDER_SHA, 'gate_sha256': GATE_BUILDING_SHA,
                      'cell': BLOCK, 'tail_split': cell, 'gate_storage': native,
                      'preflight_supports_one_same_surface_count_trial': cell['exact_surface_preserving_final_lattice_split']
                      and native['retiring_127_keeps_leaf_nonempty'] and native['both_numeric_part_key_ranges_below_original_terminator'],
                      'new_payload_output_bytes': 0, 'runtime_acceptance_verified': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'courtyard_block5_count127_preflight_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
