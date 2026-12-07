"""Compare four mixed Academy sections against SIMD bounds and survey the shared-only floor."""

import json
from math import hypot
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_academy_collision_geometry import (
    DATA, SHAPE_DATA, SHARED_WIDTHS, geometry, positional_tolerance, read_exact_geometry, receipt, typed_span,
)
from violet_scene_collision_convert import normal
from violet_scene_house_simd_probe import SIMD, aabb, box_witnesses, simd_bounds


ANCHORS = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (0, -4), (0, -8), (0, -16))


def primitive_boxes(faces, vertices):
    return [aabb(tuple(vertices[index] for index in dict.fromkeys(face))) for face in faces]


def compare_mixed(part, faces, local, shared, boxes, tolerance):
    section_bounds = part['stored_section_bounds_xyz']
    nearby = [lane for lane in boxes if all(low - margin <= a <= b <= high + margin
              for (a, b), (low, high), margin in zip(lane, section_bounds, tolerance))]
    first = primitive_boxes(faces, local + shared)
    last = primitive_boxes(faces, shared + local)
    changed = [(a, b) for a, b in zip(first, last) if a != b]
    result = {'section': part['ordinal'], 'nearby_distinct_simd_boxes': len(nearby),
              'primitives_with_mapping_dependent_bounds': len(changed)}
    for ordinal, (mode, all_boxes) in enumerate((('packed_first', first), ('shared_first', last))):
        result[mode] = {'all_primitive_bounds': box_witnesses(all_boxes, nearby, tolerance),
                        'mapping_dependent_bounds': box_witnesses([row[ordinal] for row in changed], nearby, tolerance)}
    return result


def projected_contains(points, target, margin):
    x, z = target
    # Positive Y winding projects clockwise in XZ.
    for a, b in zip(points, (*points[1:], points[0])):
        dx, dz = b[0] - a[0], b[2] - a[2]
        if dx * (z - a[2]) - dz * (x - a[0]) > margin * hypot(dx, dz):
            return False
    return True


def floor_faces(faces, vertices, primitive_start, tolerance):
    horizontal_margin = hypot(tolerance[0], tolerance[2])
    y_margin = tolerance[1]
    candidates, anchors = [], [{'local_xz': loc, 'nominal_primitive_ordinals': [],
                                'within_quantization_primitive_ordinals': []} for loc in ANCHORS]
    for index, (a, b, c, d) in enumerate(faces, primitive_start):
        if len({a, b, c}) != 3 or (d != c and d in (a, b)):
            continue
        points = tuple(vertices[i] for i in ((a, b, c) if d == c else (a, b, c, d)))
        if any(abs(point[1]) > y_margin for point in points):
            continue
        triangles = (points[:3],) if d == c else (points[:3], (points[0], points[2], points[3]))
        normals = tuple(normal(*triangle) for triangle in triangles)
        if any(vector[1] <= 0 or vector[1] < .99 * hypot(*vector) for vector in normals):
            continue
        candidates.append((index, points, sum(vector[1] for vector in normals) / 2, len(triangles)))
        for row in anchors:
            for label, margin in (('nominal_primitive_ordinals', 0), ('within_quantization_primitive_ordinals', horizontal_margin)):
                if any(projected_contains(triangle, row['local_xz'], margin) for triangle in triangles):
                    row[label].append(index)
    return {'upward_floor_primitive_count': len(candidates), 'upward_floor_projected_triangles': sum(row[3] for row in candidates),
            'upward_floor_primitive_ordinals': [row[0] for row in candidates],
            'upward_floor_projected_area_xz_sum': sum(row[2] for row in candidates),
            'floor_bounds_xyz': aabb([point for row in candidates for point in row[1]]) if candidates else None,
            'anchors': anchors}


def compare(data, items, layout, budget, prior):
    shape, _ = typed_span(data, items, SHAPE_DATA, 128)
    low, high = (struct.unpack_from('<3f', shape, offset) for offset in (16, 32))
    domain = tuple(zip(low, high))
    if [list(pair) for pair in domain] != prior['global_shape_data_bounds_xyz']:
        raise ValueError('academy_simd_prior_shape_domain_changed')
    steps = tuple((hi - lo) / ((1 << width) - 1) for (lo, hi), width in zip(domain, SHARED_WIDTHS))
    tolerance = positional_tolerance(domain, steps)
    expanded = tuple((lo - margin, hi + margin) for (lo, hi), margin in zip(domain, tolerance))
    lanes, count = typed_span(data, items, SIMD, 128)
    if count != 481:
        raise ValueError('academy_simd_typed_node_count_changed')
    boxes, lane_counts = simd_bounds(lanes, expanded)
    mixed, floor = [], []

    def observe(part, faces, local, shared, local_tolerance, shared_tolerance):
        budget.check()
        if local:
            mixed.append(compare_mixed(part, faces, local, shared, boxes,
                                       tuple(max(a, b) for a, b in zip(local_tolerance, shared_tolerance))))
        else:
            floor.append(dict(floor_faces(faces, shared, part['starts'][2], shared_tolerance), section=part['ordinal']))

    readback = geometry(data, items, layout, budget, observe=observe)
    if (readback['variants'] != prior['variants'] or json.loads(json.dumps(readback['sections'])) != prior['sections']
            or len(mixed) != 4 or len(floor) != 12):
        raise ValueError('academy_simd_prior_geometry_changed')
    matches = 'independent_one_to_one_aabb_matches'
    modes = ('packed_first', 'shared_first')
    directions = set()
    for row in mixed:
        first, last = (row[mode]['mapping_dependent_bounds'][matches] for mode in modes)
        preference = None
        if first != last:
            preference = 'packed_first' if first > last else 'shared_first'
            directions.add(preference)
        row['partial_match_preference'] = preference
    return {'simd_node_count': count, 'simd_lane_counts': lane_counts, 'distinct_coherent_simd_boxes': len(boxes),
            'mixed_section_evidence': mixed, 'simd_partial_preference': sorted(directions), 'index_order_proven': False,
            'shared_only_floor_y': 0, 'floor_y_quantization_tolerance': tolerance[1],
            'shared_only_floor_sections': floor, 'native_contact_verified': False}


def main():
    prior = receipt(DATA / 'violet-academy-lobby-collision-geometry-01.json')
    result = read_exact_geometry(lambda data, items, layout, budget: compare(data, items, layout, budget, prior))
    if result['source'] != prior['source'] or not prior['source_unchanged']:
        raise ValueError('academy_simd_previous_source_changed')
    with (DATA / 'violet-academy-lobby-collision-simd-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write('\n')
    origin_sections = [row['section'] for row in result['shared_only_floor_sections']
                       if row['anchors'][0]['within_quantization_primitive_ordinals']]
    print(json.dumps({'mixed_sections': len(result['mixed_section_evidence']),
                      'coherent_simd_boxes': result['distinct_coherent_simd_boxes'],
                      'simd_partial_preference': result['simd_partial_preference'],
                      'sections_with_floor_near_origin': origin_sections, 'native_contact_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, ValueError, TypeError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'academy_simd_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
