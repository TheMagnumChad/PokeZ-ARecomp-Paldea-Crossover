"""Compare the ITEM and reference metadata of two exact native stock colliders."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_academy_floor_material_probe import MATERIAL, PALETTE, SHAPE_TAG
from violet_scene_academy_hotel_capacity import ARRAYS, section_targets
from violet_scene_academy_marble_key_probe import reflected_fields
from violet_scene_collision_index import indexes
from violet_scene_collision_tags import DATA, NATIVE, children, chunk, inspect_tagged, staged_collision
from violet_scene_collision_tna import decode_staged
from violet_scene_collision_type_audit import inspect_type
from violet_scene_enrollment_attribution import PRIVATE, bounded, require
from za_native_gate_building_capacity import (GATE_BUILDING_BYTES, GATE_BUILDING_SHA, GATE_TEMPLATE_SHA,
                                              PRIMITIVE, SECTION, TREE, building_counts, load_typed_building)
from za_native_gate_building_geometry import verify_geometry, world_grid_records
from za_native_hotel_collision_bounds import SHAPE, SIMD
from za_native_scene_delivery import ingredient


SMALL_RECEIPT_SHA = '1638bacf0e072afafb2b563a66bbc3cec319aeabc315af09ba7e5d656f7f4ec6'
BUILDING_RECEIPT_SHA = '0dd243f5a39648865b8ca5ab9ca1a60e7836153350a0e162bcaa13acc5cc8564'
SMALL_ITEMS_SHA = '479eeebe8d07b28c1625ae8ba20d2d0bd24c54d4e4ed65d376712a12e8d20579'
SMALL_GEOMETRY_SHA = 'b6df6325c48fa9cd1b7d44a717d64768476c4269947fed492c4db31998ce9c1c'
CAPACITY_SHA = '93a8b57abdb7a2c22b6523fec367f55638e1805b19cd9da75fc6f3a827c1ac2a'
BUILDING_GEOMETRY_SHA = 'e468bc957003c89e1aa7f51e2b465316820356c2fd701a581a58f4e32ae5da25'
WIDTHS = {SECTION: 48, TREE: 28, PRIMITIVE: 4, SIMD: 128, SHAPE_TAG: 8, 'hkUint8': 1, 'char': 1}


def sealed_json(path, digest):
    data, _ = bounded(path, 128 * 1024)
    require(sha256(data).hexdigest() == digest, 'native_relocation_pinned_receipt_changed')
    return json.loads(data)


def inventory(rows, data_length, item_at):
    by_offset = defaultdict(list)
    for ordinal, row in enumerate(rows, 1):
        by_offset[row['data_offset']].append(ordinal)
    starts = sorted(by_offset)
    ends = dict(zip(starts, starts[1:] + [data_length]))
    items = {}
    for ordinal, row in enumerate(rows, 1):
        offset = row['data_offset']
        width = WIDTHS.get(row['type_name'])
        known_end = offset + width * row['count'] if width is not None else None
        require(known_end is None or known_end <= data_length, 'native_relocation_known_typed_span_outside_data')
        items[ordinal] = {**row, 'ordinal': ordinal, 'item_record_file_offset': item_at + 12 * ordinal,
                          'verified_element_bytes': width, 'verified_data_end': known_end,
                          'next_distinct_item_start_or_data_end': ends[offset],
                          'verified_span_overlaps_next_start': known_end is not None and known_end > ends[offset]}
    return items, [ordinals for ordinals in by_offset.values() if len(ordinals) > 1]


def patch_references(payload, data_start, item_groups, items):
    references = []
    for info, pos, stop in item_groups:
        if info['tag'] != 'PTCH':
            continue
        # indexes() already validated each group extent, site and stored ordinal.
        while pos < stop:
            slot, count = struct.unpack_from('<II', payload, pos)
            pos += 8
            for _ in range(count):
                site, = struct.unpack_from('<I', payload, pos)
                target, = struct.unpack_from('<I', payload, data_start + site)
                sources = [ordinal for ordinal, item in items.items() if item['verified_data_end'] is not None
                           and item['data_offset'] <= site <= item['verified_data_end'] - 4]
                references.append({'group_type_slot': slot, 'patch_record_file_offset': pos, 'source_data_offset': site,
                                   'source_item_ordinals_with_verified_span': sources, 'target_item_ordinal': target,
                                   'target_type_name': items[target]['type_name'] if target else None})
                pos += 4
    return references


def section_metadata(data, items, faces):
    section, = [row for row in items.values() if row['type_name'] == SECTION]
    section_at = section['data_offset']
    arrays = section_targets(data, section_at, items)
    links = [{'from_item': section['ordinal'], 'section_byte_offset': offset * 4, 'array': role,
              'target_item_ordinal': item, 'target_type_name': items[item]['type_name']}
             for offset, ((role, _), item) in enumerate(zip(ARRAYS, arrays, strict=True))]
    flags = items[arrays[3]]
    packed = data[flags['data_offset']:flags['verified_data_end']]
    require(len(packed) * 4 == len(faces), 'native_relocation_exact_2bit_shape_flag_span_changed')
    kinds, flag_counts = [], defaultdict(Counter)
    for ordinal, face in enumerate(faces):
        kind = 'quad' if len(set(face)) == 4 else 'triangle' if len(set(face[:3])) == 3 and face[2] == face[3] else 'other'
        flag_counts[kind][(packed[ordinal // 4] >> (2 * (ordinal % 4))) & 3] += 1
        kinds.append(kind)
    tag, = [row for row in items.values() if row['type_name'] == SHAPE_TAG]
    rows = tuple(struct.iter_unpack('<IHH', data[tag['data_offset']:tag['verified_data_end']]))
    keys = tuple(row[0] for row in rows)
    ordered = keys == tuple(sorted(set(keys)))
    terminator = rows[-1][1:] == (65535, 0)
    tagged = []
    for key, value, tail in rows[:-1]:
        ordinal, part = divmod(key, 2)
        tagged.append({'key': key, 'u16_at_4': value, 'u16_at_6': tail, 'candidate_primitive_ordinal': ordinal,
                       'candidate_part_bit': part, 'record_kind_at_candidate_ordinal': kinds[ordinal] if ordinal < len(kinds) else None})
    return {'verified_section_array_links': links, '2bit_flag_values_by_primitive_kind': flag_counts,
            'shape_tag_table_item_ordinal': tag['ordinal'], 'shape_tag_keys_sorted_unique': ordered,
            'shape_tag_final_u16_pair_is_ffff_zero': terminator, 'nonterminal_key_candidate_projections': tagged,
            'shape_tag_interval_direction_and_material_binding_verified': False}


def audit(payload, digest, scoped_counts):
    tags = inspect_tagged(payload)
    require(sha256(payload).hexdigest() == digest and tags['tag_tree_validated'] and tags['sdk_tokens'] == ['20220200'],
            'native_relocation_exact_native_tag_container_changed')
    root, stop = chunk(payload, 0, len(payload))
    top = children(payload, 8, stop)
    top_by_name = {info['tag']: (start, end) for info, start, end in top}
    require(len(top_by_name) == len(top), 'native_relocation_duplicate_top_chunk')
    data_at, data_stop = top_by_name['DATA']
    data = memoryview(payload)[data_at:data_stop]
    idx_chunks = children(payload, *top_by_name['INDX'])
    _, type_metadata = inspect_type(payload)
    types, _ = decode_staged(payload, type_metadata, count_includes_null=True, split_high_prefix=True, allow_unambiguous_zero=True)
    decoded = indexes(payload, types)
    rows = decoded['resolved_item_records']
    counts = building_counts(payload, rows)
    require(counts == scoped_counts, 'native_relocation_verified_native_counts_changed')
    native = verify_geometry(payload, rows, counts)
    require(native['verified'] and native['original_complete_leaf_coverage'] == counts['primitive_records'],
            'native_relocation_exact_stock_topology_changed')
    items, aliases = inventory(rows, len(data), idx_chunks[0][1])
    patches = patch_references(payload, data_at, idx_chunks, items)
    require(len(patches) == decoded['checked_file_relative_patch_locations'], 'native_relocation_patch_reference_inventory_changed')
    _, faces = world_grid_records(payload, rows, counts)
    selected = section_metadata(data, items, faces)
    reflection = reflected_fields(payload, types)
    anchors = (SHAPE, SECTION, SIMD, SHAPE_TAG, PALETTE, MATERIAL, 'hkRootLevelContainer', 'hkRootLevelContainer::NamedVariant')
    verified = {name: [row['ordinal'] for row in items.values() if row['type_name'] == name] for name in anchors}
    require(all(len(verified[name]) == 1 for name in (SHAPE, SECTION, SIMD, SHAPE_TAG, PALETTE)),
            'native_relocation_required_typed_items_changed')
    # Reflection alone does not verify the serialized field widths or reference encoding.
    missing = ['root_to_named_variant_and_shape_reference_offsets', 'mesh_to_section_simd_shape_tag_and_palette_reference_offsets',
               'palette_to_material_descriptor_reference_offsets', 'complete_embedded_count_and_alignment_contract',
               'shape_tag_interval_direction_material_selection_and_reserved_slot_requirements']
    return {'sha256': digest, 'root': root, 'data_file_offset': data_at, 'data_bytes': len(data),
            'top_chunks': [dict(info, payload_file_offset=start) for info, start, _ in top],
            'index_chunks': [dict(info, payload_file_offset=start) for info, start, _ in idx_chunks],
            'type_subchunks': {name: {key: row[key] for key in ('size', 'payload_sha256')} for name, row in type_metadata.items()},
            'typed_item_records': list(items.values()), 'same_data_start_ordinal_groups': aliases,
            'ptch_references': patches, 'typed_mesh_section_simd_and_material_item_ordinals': verified,
            'section_witnesses': selected, 'stock_geometry_counts': counts,
            'bvh_leaf_coverage': native['original_complete_leaf_coverage'], 'bvh_internal_node_count': len(native['internal_node_indices']),
            'bvh_parent_bounds_verified': native['parent_boxes_covering_child'],
            'whole_reflected_type_body_verified': reflection['whole_body_unique'],
            'reflected_type_body_refusals': reflection['diagnostic_reasons'], 'missing_relocation_prerequisites': missing}


def main():
    sealed_json(ingredient(NATIVE) / 'receipt.json', SMALL_RECEIPT_SHA)
    sealed_json(ingredient('exterior-gate-pair-identity-01') / 'receipt.json', BUILDING_RECEIPT_SHA)
    old_items = sealed_json(DATA / 'violet-collision-item-types-01.json', SMALL_ITEMS_SHA)['za_native']
    small_geometry = sealed_json(DATA / 'violet-native-collision-quantization-01.json', SMALL_GEOMETRY_SHA)
    runs = PRIVATE / 'runs'
    capacity = sealed_json(runs / 'paldea-unified-za-gate-building-capacity-01/child.log', CAPACITY_SHA)
    large_geometry = sealed_json(runs / 'paldea-unified-za-gate-building-geometry-01/child.log', BUILDING_GEOMETRY_SHA)
    require(old_items['sha256'] == small_geometry['sha256'] == GATE_TEMPLATE_SHA
            and capacity['gate_building_sha256'] == large_geometry['sha256'] == GATE_BUILDING_SHA
            and large_geometry['verified'] is True and large_geometry['geometry_counts'] == capacity['gate_building'],
            'native_relocation_exact_geometry_controls_changed')
    _, small_row, small = staged_collision(NATIVE)
    large, previous_rows = load_typed_building()
    require(small_row['sha256'] == GATE_TEMPLATE_SHA and len(small) == 4632 and len(large) == GATE_BUILDING_BYTES,
            'native_relocation_pinned_two_stock_extents_changed')
    sides = {'gate_40': audit(small, GATE_TEMPLATE_SHA, capacity['archived_gate_template']),
             'gate_building_128': audit(large, GATE_BUILDING_SHA, capacity['gate_building'])}
    a, b = sides.values()
    for side, earlier in ((a, old_items['resolved_item_records']), (b, previous_rows)):
        require([{key: row[key] for key in prior} for row, prior in zip(side['typed_item_records'], earlier, strict=True)] == earlier,
                'native_relocation_typed_item_readback_changed')
    require(a['bvh_parent_bounds_verified'] == small_geometry['tree']['parent_boxes_covering_child']
            and b['bvh_parent_bounds_verified'] == large_geometry['parent_boxes_covering_child'],
            'native_relocation_stock_bvh_control_changed')
    section_links = a['section_witnesses']['verified_section_array_links']
    require([{'section_offset': row['section_byte_offset'], 'item': row['target_item_ordinal'], 'type_name': row['target_type_name']}
             for row in section_links] == small_geometry['section_item_candidates'], 'native_relocation_prior_section_item_links_changed')
    signature = lambda side: [(row['type_slot'], row['type_name'], row['flag_byte']) for row in side['typed_item_records']]
    print(json.dumps({'stock_templates': sides, 'ordered_item_type_and_flag_bytes_equal': signature(a) == signature(b),
                      'all_type_subchunk_metadata_equal': a['type_subchunks'] == b['type_subchunks'],
                      'variable_size_relocation_contract_complete': False, 'variable_size_payload_written': False,
                      'runtime_acceptance_verified': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'native_collision_relocation_audit_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
