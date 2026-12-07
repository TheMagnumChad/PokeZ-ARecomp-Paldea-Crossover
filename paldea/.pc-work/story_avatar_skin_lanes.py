"""Report exact first-LOD footwear lane distributions and slot10 alignment."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from math import hypot, isfinite
import struct
from time import monotonic

from story_avatar_binding_probe import child_rows
from story_avatar_skin_probe import BUFFER_CAP, audit, declared_layout, ordered_skeleton
from violet_scene_dependencies import _Budget
from violet_scene_house_mesh_bounds_probe import normal, read_pairs, stream_layout
from za_native_field_members import receipt
from za_native_trace_packs import INPUT


ATTRIBUTES = {1: (51, 0, 12), 7: (22, 36, 4), 8: (39, 40, 8)}
SLOT10 = {'za': (65, 71, 66, 72, 64, 70), 'violet': (69, 64, 65, 70, 63, 68)}
STRIDE = 48


def shape(mesh, prior, title, budget):
    stride, attrs, row = declared_layout(mesh, budget)
    selected = {a['attribute_id']: (a['format_id'], a['offset'], a['span_to_next_attribute'])
                for a in attrs if a['attribute_id'] in ATTRIBUTES and a['attribute_instance'] == 0}
    if stride != STRIDE or attrs != prior['declared_attributes'] or selected != ATTRIBUTES:
        raise ValueError('Exact first footwear attribute layout changed')
    tables = child_rows(row, 10)
    if len(tables) != 6:
        raise ValueError('Expected six exact slot10 tables')
    rows = []
    for i, table in enumerate(tables):
        words = {}
        for slot, vt in enumerate(table.slots):
            if vt and vt + 4 <= table.byte_size and not any(vt < other < vt + 4 for other in table.slots):
                words[str(slot)] = table.scalar(slot, 'I')
        if words.get('0') != SLOT10[title][i]:
            raise ValueError('Exact slot10 scalar changed')
        rows.append({'ordinal': i, 'inline_size': table.byte_size, 'vtable_field_offsets': list(table.slots),
                     'nonoverlapping_u32_words': words})
    return rows


def cartesian(points):
    if not points:
        return None
    axes = tuple(zip(*points))
    return {'samples': len(points), 'mean': [round(sum(a) / len(a), 6) for a in axes],
            'bounds': [[round(min(a), 6), round(max(a), 6)] for a in axes]}


def sums(rows, scale, tolerance):
    result = {}
    for n in (2, 3, 4):
        values = [sum(row[:n]) for row in rows if all(isfinite(v) for v in row[:n])]
        rounding = 6 if scale == 1 else 0
        sample = Counter(round(v, rounding) for v in values).most_common(16)
        result[str(n)] = {'nonfinite_rows': len(rows) - len(values), 'most_frequent_sums': sample,
                          'sum_range': [min(values), max(values)] if values else None,
                          'within_tolerance_of_unit': sum(abs(v - scale) <= tolerance for v in values)}
    return result


def implicit_fourth(rows, scale, tolerance):
    zero = within = matches = 0
    for row in rows:
        if not all(isfinite(v) and 0 <= v <= scale for v in row):
            continue
        implied = scale - sum(row[:3])
        if -tolerance <= implied <= scale + tolerance:
            within += 1
            zero += row[3] == 0 and implied > tolerance
            matches += abs(row[3] - implied) <= tolerance
    return {'finite_nonnegative_three_lane_remainder': within,
            'stored_fourth_zero_with_positive_remainder': zero, 'stored_fourth_matches_remainder': matches}


def alignments(indices_by_vertex, words, local_positions, names, scalars):
    active = Counter(joint for joints, weights in zip(indices_by_vertex, words)
                     for joint, weight in zip(joints, weights) if weight)
    maps = []
    for offset in (0, 1):
        ordered = [names[scalar + offset] for scalar in scalars]
        by_side = defaultdict(list)
        for i, name in enumerate(ordered):
            if name.startswith(('left_', 'right_')):
                by_side[name.split('_', 1)[0]].extend(local_positions.get(i, ()))
        sides = {side: cartesian(points) for side, points in sorted(by_side.items()) if points}
        axis_difference = None
        if len(sides) == 2:
            axis_difference = [round(a - b, 6) for a, b in zip(sides['left']['mean'], sides['right']['mean'])]
        maps.append({'skeleton_ordinal_delta': offset, 'mapping': [
            {'mesh_local_ordinal': i, 'slot10_scalar': scalar, 'ordered_skeleton_ordinal': scalar + offset,
             'joint_name': name, 'nonzero_u16_weight_lanes': active[i],
             'active_position_witness': cartesian(local_positions.get(i, ()))}
            for i, (name, scalar) in enumerate(zip(ordered, scalars))],
            'left_right_position_summary': sides, 'mean_left_minus_right_xyz': axis_difference})
    return {'slot10_mappings': maps, 'active_u8_outside_six_local_rows': sum(n for i,n in active.items() if i >= 6),
            'active_u8_equal_to_slot10_scalar': sum(active[value] for value in scalars)}


def lanes(index_buffer, vertices, names, scalars):
    positions = sorted(set(index_buffer))
    indices = [struct.unpack_from('<4B', vertices, i * STRIDE + 36) for i in positions]
    words = [struct.unpack_from('<4H', vertices, i * STRIDE + 40) for i in positions]
    halves = [struct.unpack_from('<4e', vertices, i * STRIDE + 40) for i in positions]
    points = {i: struct.unpack_from('<3f', vertices, i * STRIDE) for i in positions}
    valid_xyz = all(isfinite(v) and abs(v) < 500 for p in points.values() for v in p)
    local = defaultdict(list)
    nondegenerate = None
    if valid_xyz:
        nondegenerate = sum(hypot(*normal(*(points[j] for j in index_buffer[i:i + 3]))) > 1e-10
                            for i in range(0, len(index_buffer), 3))
        if nondegenerate:
            for i, indices_row, weights in zip(positions, indices, words):
                for index in {j for j, w in zip(indices_row, weights) if w and j < len(scalars)}:
                    local[index].append(points[i])
    return {'examined_vertices': len(positions),
            'u8_index_histograms_by_lane': [dict(Counter(column)) for column in zip(*indices)],
            'u8_index_tuple_sample_counts': Counter(indices).most_common(16),
            'u16_zero_lanes_by_lane': [column.count(0) for column in zip(*words)],
            'half_nonfinite_lanes_by_lane': [sum(not isfinite(v) for v in column) for column in zip(*halves)],
            'half_zero_lanes_by_lane': [column.count(0) for column in zip(*halves)],
            'u16_sum_hypotheses': {str(unit): sums(words, unit, 2) for unit in (65535, 32767, 255)},
            'half_sum_hypothesis': sums(halves, 1, .002),
            'u16_implicit_fourth_hypotheses': {str(unit): implicit_fourth(words, unit, 2)
                                             for unit in (65535, 32767, 255)},
            'half_implicit_fourth_hypothesis': implicit_fourth(halves, 1, .002),
            'position_hypothesis': {'format': 'three little-endian floats at offset 0', 'finite_bounded': valid_xyz,
                                    'nondegenerate_indexed_triangles': nondegenerate,
                                    'geometry': cartesian(list(points.values())) if valid_xyz else None},
            **alignments(indices, words, local, names, scalars)}


def diagnose(mesh, buffer, literal, names, budget, *, title, prior):
    slot10 = shape(mesh, prior, title, budget)
    (_, parts, streams), = read_pairs(mesh, buffer, budget, expected=1, buffer_name=literal.encode('ascii'),
                                     stream_limit=BUFFER_CAP)
    layout = stream_layout(parts, streams, 0, 2)
    if layout is None:
        raise ValueError('Exact first footwear index stream changed')
    indices, vertices, stride, _ = layout
    old_index, = prior['index_layouts']
    if (stride, len(indices), max(indices) + 1) != (STRIDE, old_index['index_count'], old_index['vertex_count']):
        raise ValueError('Exact first footwear stream extents changed')
    return {'status': 'exact_layout_diagnostic', 'slot10_tables': slot10,
            **lanes(indices, vertices, names, SLOT10[title])}


def main():
    ArgumentParser(description=__doc__).parse_args()
    prior = receipt(INPUT / 'story-avatar-skin-proof-01.json')
    binding = receipt(INPUT / 'story-avatar-binding-proof-01.json')
    if prior['source_unchanged'] is not True or binding['source_unchanged'] is not True:
        raise ValueError('Expected completed exact footwear proofs')
    budget = _Budget()
    budget.deadline = monotonic() + 15
    results = {}
    for title, path, count in (('za', 'za/romfs.bin', 78), ('violet', 'violet/extracted/v400/romfs/romfs.bin', 74)):
        baseline = binding['titles'][title]
        source = prior['titles'][title]
        names = ordered_skeleton(baseline['skeleton'], count)
        if names[0] != 'chara_root' or source['status'] != 'declared_layout_verified':
            raise ValueError('Expected exact root-prefixed skeleton and verified prior layouts')
        observed = audit(INPUT / path, title, names, baseline, budget,
                         measure=lambda *args: diagnose(*args, title=title, prior=source))
        if any(observed[k] != source[k] for k in ('mesh', 'buffer')):
            raise ValueError('Exact footwear mesh or buffer identity changed')
        results[title] = observed
    mappings = [[{row['joint_name'] for row in alignment['mapping']} for alignment in item['slot10_mappings']]
                for item in results.values()]
    shared_by_delta = {i: sorted(mappings[0][i] & mappings[1][i]) for i in (0, 1)}
    report = {'titles': results, 'common_anatomical_names_by_ordinal_delta': shared_by_delta,
              'format_enum': {'asset_enum_confirmed': False, 'cached_nvn_table_is_separate': True},
              'runtime_binding_or_mesh_rewrite_verified': False, 'source_unchanged': True}
    with (INPUT / 'story-avatar-skin-lane-proof-01.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'shared_joint_names_by_delta': shared_by_delta,
                      'examined_vertices': {title: row['examined_vertices'] for title, row in results.items()},
                      'active_indices_outside_local_rows': {title: row['active_u8_outside_six_local_rows']
                                                            for title, row in results.items()}}), flush=True)


if __name__ == '__main__':
    main()
