"""Check descriptor-declared footwear attributes and bounded skin index/weight witnesses."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import PurePosixPath
import re
import struct
from time import monotonic

from story_avatar_binding_probe import SV_MESH, ZA_MESH, child_rows, direct_name, read_descriptor
from story_avatar_model_probe import PACK_CAP, SV_FOOT, ZA_FOOT
from story_avatar_shared_trace import RUNS
from violet_scene_dependencies import Archive, MiB, _Budget, _Reader, archive_members, fnv
from violet_scene_house_material_stage import read_text_field
from violet_scene_house_mesh_bounds_probe import read_pairs, stream_layout
from violet_scene_house_mesh_position_probe import attribute_profile, small_words
from violet_scene_render_compare import inspect_envelope
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_station_asset_identity import archive_reads, member_coverage
from za_native_trace_packs import INPUT


LOWER_BODY = re.compile(r'(?:left|right)_(?:leg_0[12](?:_sub)?|foot|toe|ankle)|chara_root|hips|leg_width|foot_base')
FOOT = re.compile(r'(?:left|right)_(?:foot|toe|ankle)')
INDEX_WORDS = ('B', 'H', 'I')
WEIGHT_WORDS = (('B', 255, 2), ('H', 65535, 2), ('e', 1, .002), ('f', 1, .00002))
BUFFER_CAP = MiB


def ordered_skeleton(row, count):
    candidates = [w['ordered_names'] for w in row['ordered_name_vector_witnesses']
                  if (w['root_vector_slot'], w['element_name_slot']) == (1, 0)]
    if len(candidates) != 1 or len(candidates[0]) != count or len(set(candidates[0])) != count:
        raise ValueError('Expected prior exact ordered base joints')
    names = candidates[0]
    if not {'left_foot', 'left_toe', 'right_foot', 'right_toe'}.issubset(names):
        raise ValueError('Expected both proved feet in base joint order')
    return names


def declared_row_layout(row):
    group, = child_rows(row, 3)
    stream, = child_rows(group, 1)
    stride = stream.scalar(0, 'I')
    if not 8 <= stride <= 128 or stride % 4:
        raise ValueError('Unsupported declared footwear stride')
    profile = attribute_profile(row)
    tables = profile['candidate_attribute_table_vectors']['0']
    attrs = []
    for table in tables:
        fields = table['small_u32_words']
        if fields.get('0') != 0 or '1' not in fields or '3' not in fields:
            raise ValueError('Unsupported footwear attribute declaration')
        if 4 in table['present_slots'] and '4' not in fields:
            raise ValueError('Footwear attribute offset out of bounds')
        attrs.append({'stream': fields['0'], 'attribute_id': fields['1'], 'attribute_instance': fields.get('2', 0),
                      'format_id': fields['3'], 'offset': fields.get('4', 0)})
    attrs.sort(key=lambda a: a['offset'])
    offsets = [a['offset'] for a in attrs]
    if not offsets or offsets[0] != 0 or len(set(offsets)) != len(offsets) or offsets[-1] >= stride:
        raise ValueError('Expected ordered distinct in-stride footwear attributes')
    for attr, end in zip(attrs, (*offsets[1:], stride)):
        attr['span_to_next_attribute'] = end - attr['offset']
    return stride, attrs


def declared_layout(mesh, budget):
    root = _Reader(memoryview(mesh), budget).root
    row, = child_rows(root, 1)
    stride, attrs = declared_row_layout(row)
    budget.check()
    return stride, attrs, row


def role_witness(names):
    return len(names) >= 2 and all(LOWER_BODY.fullmatch(name) for name in names) and any(
        FOOT.fullmatch(name) for name in names)


def palettes(mesh_row, names):
    rows = child_rows(mesh_row, 10)
    shapes = [{'small_u32_words': small_words(row), 'direct_name_fields': {
        str(slot): text for slot in range(len(row.slots)) if (text := direct_name(row, slot))}}
        for row in rows[:64]]
    candidates = []
    if 2 <= len(rows) <= 64:
        for slot in range(min(len(row.slots) for row in rows)):
            values = [row['small_u32_words'].get(str(slot)) for row in shapes]
            if any(value is None or value >= len(names) for value in values) or len(set(values)) != len(values):
                continue
            ordered = [names[value] for value in values]
            if role_witness(set(ordered)):
                candidates.append({'mode': 'mesh_local_palette', 'mesh_vector_slot': 10, 'entry_scalar_slot': slot,
                                   'skeleton_indices': values, 'names': ordered})
    return {'mesh_vector_slot': 10, 'entry_count': len(rows), 'entry_scalar_and_name_shapes': shapes}, candidates


def attribute_values(attr, code, positions, data, stride):
    unpack = struct.Struct(f'<4{code}')
    if unpack.size > attr['span_to_next_attribute']:
        return None
    return [unpack.unpack_from(data, i * stride + attr['offset']) for i in positions]


def weight_candidates(attrs, positions, data, stride):
    for attr in attrs:
        for code, unit, tolerance in WEIGHT_WORDS:
            values = attribute_values(attr, code, positions, data, stride)
            if not values or any(any(not 0 <= v <= unit for v in row) or abs(sum(row) - unit) > tolerance
                                 for row in values):
                continue
            mixed = sum(sum(v > 0 for v in row) > 1 for row in values)
            if mixed and len(set(values)) > 1:
                yield attr, code, unit, values, mixed


def find_pairs(attrs, indices, data, stride, names, palette_rows):
    positions = sorted(set(indices))
    results = []
    if len(positions) < 12:
        return results
    maps = [{'mode': 'skeleton_indices', 'names': names}, *palette_rows]
    for weight, weight_code, unit, weights, mixed in weight_candidates(attrs, positions, data, stride):
        for joint in attrs:
            if joint == weight:
                continue
            for joint_code in INDEX_WORDS:
                values = attribute_values(joint, joint_code, positions, data, stride)
                if values is None:
                    continue
                active = Counter(j for row, w in zip(values, weights) for j, q in zip(row, w) if q > 0)
                for mapping in maps:
                    ordered = mapping['names']
                    if not active or max(active) >= len(ordered) or not role_witness({ordered[i] for i in active}):
                        continue
                    mapped = [{'encoded_joint': i, 'name': ordered[i], 'active_lanes': count}
                              for i, count in sorted(active.items())]
                    results.append({'joint': joint, 'joint_component_encoding': joint_code, 'weight': weight,
                                    'weight_component_encoding': weight_code, 'weight_normalization_unit': unit,
                                    'examined_vertices': len(positions), 'blended_vertices': mixed,
                                    'joint_map': {k: v for k, v in mapping.items() if k != 'names'},
                                    'active_mapped_joints': mapped})
    return results


def examine(mesh, buffer, literal, names, budget):
    mesh_shape, _ = inspect_envelope(mesh, budget)
    buffer_shape, _ = inspect_envelope(buffer, budget)
    result = {'mesh_root': mesh_shape.get('root'), 'buffer_root': buffer_shape.get('root'),
              'mesh_table_vectors': mesh_shape.get('candidate_table_vector_count_histograms'),
              'buffer_table_vectors': buffer_shape.get('candidate_table_vector_count_histograms')}
    try:
        stride, attrs, row = declared_layout(mesh, budget)
        sparse, mappings = palettes(row, names)
        result.update(declared_stride=stride, declared_attributes=attrs, slot10_shape=sparse,
                      slot10_name_plausible_mappings=mappings)
        (_, parts, streams), = read_pairs(mesh, buffer, budget, expected=1, buffer_name=literal.encode('ascii'),
                                         stream_limit=BUFFER_CAP)
    except (ValueError, KeyError):
        budget.check()
        return dict(result, status='house_descriptor_or_buffer_envelope_not_reproduced', candidates=[])
    layouts = [(slot, width, layout) for slot in range(2) for width in (2, 4)
               if (layout := stream_layout(parts, streams, slot, width)) and layout[2] == stride]
    result['index_layouts'] = [{'index_stream_slot': slot, 'index_word_bytes': width,
                                'index_count': len(layout[0]), 'vertex_count': max(layout[0]) + 1}
                               for slot, width, layout in layouts]
    if len(layouts) != 1:
        return dict(result, status='no_unique_index_stream_agrees_with_declared_stride', candidates=[])
    _, _, (indices, vertices, _, _) = layouts[0]
    matches = find_pairs(attrs, indices, vertices, stride, names, mappings)
    return dict(result, status='declared_layout_verified', candidates=matches)


def audit(image, title, names, prior, budget, *, measure=examine):
    native = title == 'za'
    path, owner = (ZA_MESH, ZA_FOOT[1]) if native else (SV_MESH, SV_FOOT[1])
    old = prior['first_footwear_lod']
    if (old['logical_path'], old['archive_member']['pack'], old['archive_member']['member_hash']) != (
            path, owner, f'{fnv(path):016x}'):
        raise ValueError('Prior first footwear mesh identity changed')
    if native and not all(old['native_encoded_member_coverage'].get(run) for run in RUNS):
        raise ValueError('Prior mesh lacks positive native member coverage')
    literal, = old['buffer_path_literals']
    if literal != PurePosixPath(path).with_suffix('.trmbf').name:
        raise ValueError('Expected exact sibling buffer literal')
    sibling = str(PurePosixPath(path).with_name(literal))
    exact = {fnv(n): n for n in (path, sibling, literal)}
    if len(exact) != 3:
        raise ValueError('Footwear directory lookup hash collision')
    stamp = source_stamp(image)
    owners = archive_members(image, stamp[0], exact, budget)
    if owners[fnv(path)] != [owner] or len(owners[fnv(sibling)]) != 1 or owners[fnv(literal)]:
        raise ValueError('Expected exact first footwear mesh and one uniquely owned sibling buffer')
    buffer_owner = owners[fnv(sibling)][0]
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        traces = {run: archive_reads(run, archive.end - archive.start) for run in RUNS} if native else {}
        coverage = {}
        for logical, pack in ((path, owner), (sibling, buffer_owner)):
            if not 0 < archive.packs[fnv(pack)][1] <= PACK_CAP:
                raise ValueError('Footwear pack exceeds byte limit')
            coverage[logical] = {run: member_coverage(archive, pack, logical, trace)
                                 for run, trace in traces.items()}
        if native and not all(witness for row in coverage.values() for witness in row.values()):
            raise ValueError('ZA footwear mesh and buffer require full encoded coverage in both native traces')
        mesh_meta, mesh = read_descriptor(archive, path, owner, traces)
        if (mesh_meta['archive_member'] != old['archive_member']
                or mesh_meta['native_encoded_member_coverage'] != old['native_encoded_member_coverage']
                or read_text_field(_Reader(memoryview(mesh), budget).root, 2)[2] != literal.encode('ascii')):
            raise ValueError('First footwear descriptor digest or buffer literal changed')
        entry, buffer, error = read_member(archive, buffer_owner, fnv(sibling), BUFFER_CAP)
        if error or any(c['encoded_size'] != entry['encoded_bytes'] for c in coverage[sibling].values()):
            raise ValueError(f'Exact footwear buffer could not be decoded: {error}')
        witness = measure(mesh, buffer, literal, names, budget)
        if set(archive.opened) != {owner, buffer_owner}:
            raise ValueError('Unrelated footwear pack opened')
    if source_stamp(image) != stamp:
        raise ValueError('Footwear source changed during probe')
    return {'mesh': mesh_meta, 'buffer': {'logical_path': sibling, 'archive_member': entry,
                                         'native_encoded_member_coverage': coverage[sibling] or None}, **witness}


def signature(row):
    attributes = tuple((row[key]['attribute_id'], row[key]['attribute_instance'], row[key]['format_id'],
                        row[f'{key}_component_encoding']) for key in ('joint', 'weight'))
    mapping = row['joint_map']
    return attributes, mapping['mode'], mapping.get('mesh_vector_slot'), mapping.get('entry_scalar_slot')


def main():
    ArgumentParser(description=__doc__).parse_args()
    inputs = receipt(INPUT / 'input-receipt.json')
    if not all(inputs.get(key) is True for key in ('both_inputs_ready', 'source_files_unchanged', 'offline')):
        raise ValueError('Expected current offline inputs')
    prior = receipt(INPUT / 'story-avatar-binding-proof-01.json')
    if prior['source_unchanged'] is not True:
        raise ValueError('Expected completed prior footwear binding proof')
    budget = _Budget()
    budget.deadline = monotonic() + 15
    results = {}
    for title, relative, count in (('za', 'za/romfs.bin', 78),
                                   ('violet', 'violet/extracted/v400/romfs/romfs.bin', 74)):
        row = prior['titles'][title]
        names = ordered_skeleton(row['skeleton'], count)
        results[title] = audit(INPUT / relative, title, names, row, budget)
    candidates = [[(signature(row), row) for row in witness['candidates']] for witness in results.values()]
    common = [(za, sv) for a, za in candidates[0] for b, sv in candidates[1] if a == b and len(
        {n['name'] for n in za['active_mapped_joints']} & {n['name'] for n in sv['active_mapped_joints']}) >= 2]
    report = {'titles': results, 'cross_title_pairs': common, 'unique_numeric_candidate_in_both_titles': len(common) == 1,
              'typed_skin_schema_or_runtime_equipping_verified': False, 'source_unchanged': True}
    with (INPUT / 'story-avatar-skin-proof-01.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'layout_status': {title: row['status'] for title, row in results.items()},
                      'candidate_counts': {title: len(row['candidates']) for title, row in results.items()},
                      'cross_title_candidate_pairs': len(common)}), flush=True)


if __name__ == '__main__':
    main()
