"""Compare the exact house collider's palette candidates with independent SIMD bounds."""
from collections import Counter
from itertools import combinations
import json
from math import dist, hypot, isfinite
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_collision_convert import normal
from violet_scene_house_palette_probe import (
    AXES, DATA, SHAPE_DATA, WIDTHS, cardinality, compare_bounds, encloses,
    inspect_verified_house, read_mapped_palette, receipt, typed_span, unpack_fields,
)


SIMD = 'hkcdSimdTree::Node'


def simd_bounds(nodes, domain):
    counts = Counter()
    boxes = set()
    for start in range(0, len(nodes), 128):
        fields = struct.unpack_from('<24f', nodes, start)
        for lane in range(4):
            box = tuple((fields[axis * 8 + lane], fields[axis * 8 + 4 + lane]) for axis in range(3))
            if any(not isfinite(value) for pair in box for value in pair):
                counts['nonfinite'] += 1
            elif any(lo > hi for lo, hi in box):
                counts['reversed'] += 1
            elif all(lo == hi for lo, hi in box):
                counts['zero_extent'] += 1
            elif any(lo < minimum or hi > maximum for (lo, hi), (minimum, maximum) in zip(box, domain)):
                counts['outside_global_domain'] += 1
            else:
                counts['coherent_within_domain'] += 1
                boxes.add(box)
    return sorted(boxes), dict(counts)


def aabb(points):
    return tuple((min(axis), max(axis)) for axis in zip(*points))


def maximum_pair_count(edges):
    # Give each distinct observed box capacity one, even if several primitives fit it.
    paired = {}

    def augment(primitive, visited):
        for lane in edges[primitive]:
            if lane in visited:
                continue
            visited.add(lane)
            if lane not in paired or augment(paired[lane], visited):
                paired[lane] = primitive
                return True
        return False

    return sum(augment(primitive, set()) for primitive in range(len(edges)))


def box_witnesses(primitives, boxes, tolerances):
    unique_primitives = sorted(set(primitives))
    nearest = []
    edges = []
    contained = 0
    for box in unique_primitives:
        normalized = [max(max(abs(lo - a), abs(hi - b)) / tolerance
                          for (lo, hi), (a, b), tolerance in zip(box, observed, tolerances)) for observed in boxes]
        edges.append([index for index, error in enumerate(normalized) if error <= 1])
        if normalized:
            nearest.append(min(normalized))
        contained += any(all(a - tolerance <= lo and hi <= b + tolerance
                             for (lo, hi), (a, b), tolerance in zip(box, observed, tolerances)) for observed in boxes)
    return {'distinct_primitive_aabbs': len(unique_primitives),
            'distinct_primitive_aabbs_with_exact_lane_match': sum(bool(matching) for matching in edges),
            'independent_one_to_one_aabb_matches': maximum_pair_count(edges),
            'distinct_primitive_aabbs_contained_in_any_lane': contained,
            'worst_nearest_endpoint_tolerance_ratio': max(nearest, default=None)}


def face_witnesses(faces, positional_error):
    counts = Counter()
    for points in faces:
        if len(points) < 3 or len(set(points)) != len(points):
            counts['degenerate_faces'] += 1
            continue
        threshold = 4 * positional_error * max(dist(a, b) for a, b in combinations(points, 2))
        a, b, c = points[:3]
        reference = normal(a, b, c)
        area = hypot(*reference)
        if area <= threshold or (len(points) == 4 and hypot(*normal(a, c, points[3])) <= threshold):
            counts['degenerate_faces'] += 1
            continue
        counts['nondegenerate_faces'] += 1
        if len(points) == 3:
            counts['nondegenerate_triangles'] += 1
            continue
        d = points[3]
        plane_distance = abs(sum(component * (last - first) for component, first, last in zip(reference, a, d))) / area
        if plane_distance > 4 * positional_error:
            continue
        counts['planar_quads'] += 1
        corners = (normal(b, c, d), normal(c, d, a), normal(d, a, b))
        if all(sum(u * v for u, v in zip(reference, corner)) > area * threshold for corner in corners):
            counts['planar_convex_quads'] += 1
    return {key: counts[key] for key in ('nondegenerate_faces', 'degenerate_faces', 'nondegenerate_triangles',
                                         'planar_quads', 'planar_convex_quads')}


def inspect_layout(palette, mapped, domain, boxes, widths, axes):
    fields, masks = unpack_fields(palette, widths)
    steps = tuple((hi - lo) / masks[axis] for (lo, hi), axis in zip(domain, axes))
    tolerance = tuple(2 * step + max(abs(lo), abs(hi)) * 2 ** -23 for step, (lo, hi) in zip(steps, domain))
    vertices = tuple(tuple(lo + step * code for (lo, _), step, code in zip(domain, steps, vertex))
                     for vertex in zip(*(fields[axis] for axis in axes)))
    faces = tuple(tuple(vertices[index] for index in dict.fromkeys(face)) for face in mapped)
    return dict(box_witnesses([aabb(face) for face in faces], boxes, tolerance),
                **face_witnesses(faces, hypot(*tolerance)), widths=widths, packed_fields_in_section_order=axes)


def rank_layouts(layouts, face_count, quad_count):
    def rank(row):
        return (row['independent_one_to_one_aabb_matches'], row['nondegenerate_faces'],
                row['planar_convex_quads'], row['planar_quads'])

    rows = sorted(layouts, key=rank, reverse=True)
    best = [row for row in rows if rank(row) == rank(rows[0])]
    full = [row for row in rows if row['independent_one_to_one_aabb_matches'] == row['distinct_primitive_aabbs']
            and row['nondegenerate_faces'] == face_count and row['planar_convex_quads'] == quad_count]
    status = 'ambiguous_highest_rank'
    if len(full) > 1:
        status = 'ambiguous_multiple_fully_corroborated_layouts'
    elif len(full) == 1:
        status = 'one_layout_matches_all_distinct_primitive_aabbs_with_valid_faces'
    elif not rows[0]['independent_one_to_one_aabb_matches']:
        status = 'no_exact_primitive_aabb_corroboration'
    elif len(best) == 1:
        status = 'unique_top_rank_with_partial_evidence'
    return {'selection_status': status, 'layouts_in_rank_order': rows, 'highest_rank_layout_count': len(best),
            'fully_corroborated_layout_count': len(full),
            'unique_fully_corroborated_layout': full[0] if len(full) == 1 else None}


def inspect_simd(data, items, geometry, prior):
    section, _, index_map, mapped, palette = read_mapped_palette(data, items, geometry)
    shape_data, shape_count = typed_span(data, items, SHAPE_DATA)
    nodes, node_count = typed_span(data, items, SIMD, 128)
    node, = [row for row in items if row['type_name'] == SIMD]
    if shape_count != 1 or len(shape_data) != 128 or node_count != 8 or node['data_offset'] != 944:
        raise ValueError('house_simd_known_typed_spans_changed')
    low, high = struct.unpack_from('<3f', shape_data, 16), struct.unpack_from('<3f', shape_data, 32)
    section_low, section_high = struct.unpack_from('<3f', section, 16), struct.unpack_from('<3f', section, 32)
    if not encloses(low, high, section_low, section_high):
        raise ValueError('house_simd_verified_global_domain_changed')
    faces = cardinality(mapped)
    referenced = sorted({index for face in mapped for index in face})
    if (not all(i == mapped_index for i, mapped_index in enumerate(index_map))
            or faces != prior['remapped_index_cardinality'] or referenced != prior['unique_referenced_palette_indexes']):
        raise ValueError('house_simd_prior_palette_evidence_changed')

    candidates = set()
    for candidate in prior['matching_layout_sample']:
        widths, axes = tuple(candidate['widths']), tuple(candidate['packed_fields_in_section_order'])
        if ((candidate['mode'], candidate['item'], candidate['origin_offset'], candidate['scale_offset']) !=
                ('normalized_global_bounds', SHAPE_DATA, 16, 32) or widths not in WIDTHS or axes not in AXES
                or candidate['maximum_tolerance_ratio'] != 0):
            raise ValueError('house_simd_prior_equal_bounds_candidates_changed')
        candidates.add((widths, axes))
    if len(candidates) != prior['matching_aabb_layout_count'] or len(candidates) != 12:
        raise ValueError('house_simd_expected_twelve_unique_candidates')
    spans = tuple(hi - lo for lo, hi in zip(low, high))
    witness = {'mode': 'normalized_global_bounds', 'item': SHAPE_DATA, 'origin_offset': 16, 'scale_offset': 32}
    verification = compare_bounds(tuple(palette[index] for index in referenced), ((witness, low, spans),),
                                  section_low, section_high)
    verified = {(row['widths'], row['packed_fields_in_section_order']) for row in verification['matching_layout_sample']
                if row['maximum_tolerance_ratio'] == 0}
    if verified != candidates:
        raise ValueError('house_simd_equal_bounds_candidates_failed_reverification')
    domain = tuple(zip(low, high))
    boxes, counts = simd_bounds(nodes, domain)
    layouts = [inspect_layout(palette, mapped, domain, boxes, widths, axes) for widths, axes in sorted(candidates)]
    return dict(rank_layouts(layouts, len(mapped), faces['quadrilateral_index_records']),
                simd_node_count=node_count, simd_data_offset=node['data_offset'], simd_node_stride=128,
                simd_lanes_checked=node_count * 4, simd_rejection_and_acceptance_counts=counts,
                distinct_coherent_simd_aabbs=len(boxes), typed_face_cardinality=faces,
                vertex_positions_verified=False, native_collision_or_conversion_verified=False)


def main():
    prior = receipt(DATA / 'violet-house-a02-palette-proof-01.json')
    if not prior['source_unchanged'] or not prior['index_map_identity']:
        raise ValueError('house_simd_prior_palette_receipt_refused')
    result = inspect_verified_house(lambda data, items, geometry: inspect_simd(data, items, geometry, prior),
                                   required_sha=prior['collider_sha256'])
    if (result['collision_path'], result['member_hash'], result['owner']) != (
            prior['collision_path'], prior['member_hash'], prior['owner']):
        raise ValueError('house_simd_exact_archive_provenance_changed')
    with (DATA / 'violet-house-a02-simd-proof-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write('\n')
    keys = ('selection_status', 'highest_rank_layout_count', 'fully_corroborated_layout_count',
            'distinct_coherent_simd_aabbs', 'vertex_positions_verified')
    print(json.dumps({key: result[key] for key in keys}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
        code = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,80}', str(error)) else None
        print(json.dumps({'house_simd_probe_failed': type(error).__name__, 'reason': code}), flush=True)
        raise SystemExit(1) from None
