"""Check exact native shape-key candidates and common marble descriptor witnesses."""

from bisect import bisect_left, bisect_right
from itertools import accumulate
import json
from math import hypot
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_academy_collision_geometry import DATA, DIGEST as DONOR_SHA, receipt, typed_span
from violet_scene_academy_floor_material_probe import MATERIAL, PALETTE, SHAPE_TAG, material_rows
from violet_scene_academy_hotel_capacity import section_targets
from violet_scene_collision_convert import data_range, normal
from violet_scene_collision_index import indexes
from violet_scene_collision_tbdy import describe_candidate
from violet_scene_collision_tna import decode_staged
from violet_scene_collision_type_audit import inspect_type, string_table, type_sections
from za_native_hotel_collision_bounds import DIGEST, SHAPE, UNITS, span, staged


MARBLE = 'attr_dairiseki'
FLOOR_MARBLE = (146, 172, 199, 478, 504, 505)
TERMINATOR = (13310, 65535, 0)


def descriptor_names(palette):
    name_row, = palette['descriptor_name_field_candidates']
    names = name_row['descriptor_names_by_ordinal']
    if len(names) != len(set(names)) or names.count(MARBLE) != 1 or len(palette['palette_descriptor_item_link_offsets']) != 1:
        raise ValueError('marble_palette_descriptor_links_not_unique')
    return names


def source_marble(previous):
    source = previous['source_academy']
    names = descriptor_names(source['palette'])
    run, = source['full_partition_run_field_candidates']
    matches = [row for row in run['selected_floor_values'] if row['observed_u16'] == names.index(MARBLE)]
    if (source['source']['decoded_sha256'] != DONOR_SHA or source['source_unchanged'] is not True
            or names != ['attr_ishidatami', 'attr_ragu', MARBLE, 'dummy'] or run['fully_covered_section_count'] != 16
            or len(run['selected_floor_values']) != 8 or tuple(row['original_primitive'] for row in matches) != FLOOR_MARBLE):
        raise ValueError('marble_legacy_floor_receipt_changed')
    return {'material_name': MARBLE, 'descriptor_ordinal': names.index(MARBLE), 'floor_primitive_witnesses': matches}


def reflected_fields(payload, names):
    raw, parts = type_sections(payload)
    table = {meta['tag']: bytes(raw[start:end]) for meta, start, end in parts}
    fields, _ = string_table(table['FST1'])
    slots = {slot: field for field, indexes in fields.items() for slot in indexes}
    tests = [describe_candidate(table['TBDY'], names, slots, pointer_requires_subtype=predicate) for predicate in (True, False)]
    complete = [trial for trial in tests if trial['decoded'] and trial['covered_named_slots']]
    selected = complete[0] if complete and all(row == complete[0] for row in complete) else None
    relevant = {SHAPE, SHAPE_TAG, PALETTE, MATERIAL}
    return {'whole_body_unique': selected is not None, 'diagnostic_reasons': [row.get('reason') for row in tests],
            'relevant_complete_definitions': [row for row in selected['definitions'] if row['type_name'] in relevant] if selected else [],
            'unbound_field_names': sorted(field for field in fields if re.search(r'shape.?tag|shape.?key|primitive.?key|descriptors', field, re.I))}


def exact_native_sections(data, items, allocation):
    rows = []
    for ordinal, section in enumerate(allocation['sections']):
        if section['ordinal'] != ordinal or section['vertex_layout_corroborated_count'] != 1:
            raise ValueError('marble_stock_native_section_not_fully_verified')
        at = section['section_data_offset']
        ids = section_targets(data, at, items)
        arrays = section['typed_arrays']
        if ids != tuple(arrays[name]['item'] for name in ('tree', 'primitives', 'vertices', 'flag_bytes')):
            raise ValueError('marble_stock_native_section_targets_changed')
        primitive, vertex = arrays['primitives'], arrays['vertices']
        if any(any(row[field] != items[row['item']][field] for field in ('type_slot', 'data_offset', 'count', 'next_offset'))
               for row in (primitive, vertex)):
            raise ValueError('marble_stock_native_array_extent_changed')
        faces = tuple(struct.iter_unpack('<4B', span(data, primitive, 4, 256)))
        blob = span(data, vertex, 1, 6 * 256 + 4)
        layout = next(row for row in section['vertex_layout_candidates'] if row.get('independent_simd_lane_matches'))
        prefix, count = layout['prefix_bytes'], layout['vertex_capacity']
        origin = struct.unpack_from('<3i', data, at + 16)
        points = [tuple((xyz + base) / UNITS for xyz, base in zip(point, origin))
                  for point in struct.iter_unpack('<3H', blob[prefix:prefix + count * 6])]
        rows.append((faces, points))
    return rows


def key_decoders(capacities):
    starts = (0, *accumulate(capacities))
    local_bits = (max(capacities) - 1).bit_length()
    section_bits = (len(capacities) - 1).bit_length()
    for part_bits in (0, 1):
        for code_base in (0, 1):
            def linear(key, parts=part_bits, base=code_base):
                flat = (key >> parts) - base
                section = bisect_right(starts, flat) - 1
                return section, flat - starts[section], (key & 1) if parts else None

            yield f'linear_base{code_base}_part{part_bits}', linear
            for section_high in (True, False):
                width = local_bits if section_high else section_bits

                def packed(key, high=section_high, bits=width, parts=part_bits, base=code_base):
                    code = key >> parts
                    upper, lower = code >> bits, code & ((1 << bits) - 1)
                    section, face = (upper, lower) if high else (lower, upper)
                    return section - base, face, (key & 1) if parts else None

                side = 'high' if section_high else 'low'
                yield f'section_{side}_base{code_base}_part{part_bits}', packed


def upward(faces, points, primitive, part):
    a, b, c, d = faces[primitive]
    triangles = [(a, c, d)] if part == 1 else [(a, b, c)]
    if part is None and len({a, b, c, d}) == 4:
        triangles.append((a, c, d))
    directions = [normal(*(points[index] for index in triangle)) for triangle in triangles]
    return all(direction[1] > 0 and direction[1] >= .99 * hypot(*direction) for direction in directions)


def interpret_keys(records, section_faces, marble_ordinal):
    keys = [row[0] for row in records]
    if (len(records) != 96 or records[-1] != TERMINATOR or keys != sorted(set(keys))
            or any(not 0 <= tag < 7 or reserved for _, tag, reserved in records[:-1])):
        raise ValueError('marble_native_shape_tag_record_witness_changed')
    stock = records[:-1]
    capacities = [len(faces) for faces, _ in section_faces]
    candidates, rejected = [], []
    for name, decode in key_decoders(capacities):
        mapped = []
        for key, tag, _ in stock:
            section, primitive, part = decode(key)
            failure = None
            if not 0 <= section < len(capacities) or not 0 <= primitive < capacities[section]:
                failure = 'section_or_local_primitive_outside_verified_allocation'
            elif part and len(set(section_faces[section][0][primitive])) != 4:
                failure = 'second_quad_part_points_at_triangle'
            if failure:
                rejected.append({'packing': name, 'matched_prefix_rows': len(mapped), 'first_failed_key': key,
                                 'candidate_section': section, 'candidate_primitive': primitive, 'reason': failure})
                break
            mapped.append((key, tag, section, primitive, part))
        else:
            marble_rows = []
            for index, (key, tag, section, primitive, part) in enumerate(mapped):
                if tag != marble_ordinal:
                    continue
                predecessor = stock[index - 1][1] if index else None
                successor = records[index + 1][1]
                faces, points = section_faces[section]
                marble_rows.append({'table_key': key, 'section': section, 'local_primitive': primitive, 'quad_part_candidate': part,
                                    'upward_near_horizontal_candidate': upward(faces, points, primitive, part),
                                    'neighboring_tags_include_same_material': tag in (predecessor, successor),
                                    'both_neighboring_tags_same_material': tag == predecessor == successor})
            candidates.append({'packing': name, 'in_range_primitive_rows': len(mapped),
                               'sections_reached_by_keys': len({row[2] for row in mapped}),
                               'marble_value_key_anchors': marble_rows})
    return candidates, rejected


def common_marble_floor_anchors(results):
    candidates = [{(row['table_key'], row['section'], row['local_primitive'], row['quad_part_candidate'])
                   for row in result['marble_value_key_anchors']
                   if row['upward_near_horizontal_candidate'] and row['both_neighboring_tags_same_material']}
                  for result in results]
    common = set.intersection(*candidates) if candidates else set()
    return [{'table_key': key, 'section': section, 'local_primitive': primitive, 'quad_part_candidate': part}
            for key, section, primitive, part in sorted(common)]


def main():
    previous = receipt(DATA / 'violet-academy-floor-material-witness-01.json')
    donor = source_marble(previous)
    allocation = receipt(DATA / 'za-hotel-collision-item-packing-02.json')
    if (allocation['sha256'] != DIGEST or allocation['usable_section_allocations'] != 25 or allocation['primitive_capacity_total'] != 1903
            or allocation['section_arrays_referenced_multiple_times'] or not allocation['top_level_simd']['node_level_role_candidate']['all_section_leaf_bounds_match']):
        raise ValueError('marble_stock_native_allocation_receipt_changed')
    payload = staged()
    _, section_metadata = inspect_type(payload)
    names, _ = decode_staged(payload, section_metadata, count_includes_null=True,
                              split_high_prefix=True, allow_unambiguous_zero=True)
    typed = indexes(payload, names)
    if typed['patch_groups']:
        raise ValueError('marble_native_item_only_layout_changed')
    begin, end = data_range(payload)
    data = memoryview(payload)[begin:end]
    raw_items = typed['resolved_item_records']
    offsets = sorted({row['data_offset'] for row in raw_items} | {len(data)})
    ends = dict(zip(offsets, offsets[1:]))
    items = {index: dict(row, next_offset=ends[row['data_offset']]) for index, row in enumerate(raw_items, 1)}
    palette = material_rows(data, raw_items, 7)
    stock = previous['stock_hotel']
    if stock['sha256'] != DIGEST or stock['palette'] != palette:
        raise ValueError('marble_native_palette_witness_changed')
    marble_ordinal = descriptor_names(palette).index(MARBLE)
    tags, count = typed_span(data, raw_items, SHAPE_TAG, 8)
    if count != 96:
        raise ValueError('marble_native_shape_tag_count_changed')
    records = tuple(struct.iter_unpack('<IHH', tags))
    found, rejected = interpret_keys(records, exact_native_sections(data, items, allocation), marble_ordinal)
    reflected = reflected_fields(payload, names)
    result = {'source_marble': donor, 'native_sha256': DIGEST, 'native_marble_descriptor_ordinal': marble_ordinal,
              'matching_descriptor_name': MARBLE, 'terminal_record_excluded_from_primitive_mapping': TERMINATOR,
              'native_key_decoders_matching_all_geometry_references': found, 'first_failure_by_rejected_key_decoder': rejected,
              'nonterminal_key_range': [records[0][0], records[-2][0]], 'reflection': reflected,
              'common_marble_upward_anchors_with_both_adjacent_table_values_equal': common_marble_floor_anchors(found),
              'tag_interval_direction_verified': False, 'runtime_material_behavior_verified': False}
    with (DATA / 'violet-academy-marble-key-witness-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({'source_marble_primitives': len(donor['floor_primitive_witnesses']),
                      'strict_native_key_layout_candidates': len(found), 'complete_type_body': reflected['whole_body_unique'],
                      'runtime_material_behavior_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_academy_marble_key_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
