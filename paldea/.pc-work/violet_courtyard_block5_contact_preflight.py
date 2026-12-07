"""Find one exact level contact footprint in the sealed 127-primitive block."""

from collections import Counter
from fractions import Fraction
from itertools import combinations, product
import json
from math import ceil, floor
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_courtyard_block5_count127_preflight import PRIVATE, RELOCATION_AUDIT_SHA, UNITS, ingredient, require, sealed_json
from violet_courtyard_block5_count127_stage import readback
from violet_courtyard_block5_native import RECEIPT_SHA, SPLIT_PAIR, prepared
from violet_scene_bedroom_collision_partition import edges
from violet_scene_collision_convert import normal
from violet_scene_station_assets import ACADEMY_WALK_PAIR


CANDIDATE_SHA = 'df3149c1967a6fe2841bbafc907c2ce79358b8293b2ad834903564190d4df2a3'
SWEEP_SHA = '9e39c0f701f4940b3712c0f2ba6819e84ce224a929b8fa2ffc7f081c1ffe2670'


def clearance_basis(sweep):
    arrival = sweep['arrival']
    start, finish = arrival['source_contact_xyz'], arrival['paired_destination_xyz']
    require(start == [-.588, 0.0, -2.0166015625] and finish == [.588, 0.0, -2.0166015625]
            and arrival['source_horizontal_travel_xz'] == [1.0, 0.0] and arrival['two_original_source_face_ordinals'] == [200, 477]
            and arrival['horizontal_clearance_to_original_perimeter'] == arrival['destination_perimeter_clearance'] == .588,
            'courtyard_contact_prior_calibrated_sweep_changed')
    return Fraction(str(finish[0])) * UNITS, Fraction(str(arrival['destination_perimeter_clearance'])) * UNITS


def eroded_center(lines, half_width, half_depth):
    # Shift each inward half-plane by the support of the rectangular sweep footprint.
    shifted = [(a, b, c + abs(a) * half_width + abs(b) * half_depth) for a, b, c in lines]
    corners = []
    for (a, b, c), (d, e, f) in combinations(shifted, 2):
        determinant = a * e - b * d
        require(determinant != 0, 'courtyard_contact_nondegenerate_triangle_has_parallel_edges')
        corners.append(((c * e - b * f) / determinant, (a * f - c * d) / determinant))
    if any(a * x + b * z < c for x, z in corners for a, b, c in shifted):
        return None
    x, z = (sum(values) / 3 for values in zip(*corners))
    nearby = set(product((floor(x), ceil(x)), (floor(z), ceil(z))))
    position = sorted(nearby, key=lambda p: ((p[0] - x)**2 + (p[1] - z)**2, p))
    return next(((x, z) for x, z in position if all(a * x + b * z > c for a, b, c in shifted)), None)


def intersects_footprint(poly, cx, cz, hx, hz):
    # Exact separating axes also handle projected lines from vertical triangles.
    axes = [(1, 0), (0, 1)] + [(q[1] - p[1], p[0] - q[0]) for p, q in edges(poly) if p != q]
    for a, b in axes:
        projection = [a * x + b * z for x, z in poly]
        center, radius = a * cx + b * cz, abs(a) * hx + abs(b) * hz
        if max(projection) < center - radius or min(projection) > center + radius:
            return False
    return True


def ratio(value):
    return [value.numerator, value.denominator]


def sweep_witness(points, faces, reach, clearance, *, observe=None):
    require(all(len(set(face[:3])) == 3 and face[2] == face[3] and max(face) < len(points) for face in faces),
            'courtyard_contact_block_is_not_the_exact_canonical_triangle_set')
    triangles = [tuple(points[index] for index in face[:3]) for face in faces]
    projected = [tuple((x, z) for x, _, z in tri) for tri in triangles]
    half_width = reach + clearance
    counts, fit = Counter(), []
    for ordinal, (triangle, poly) in enumerate(zip(triangles, projected, strict=True)):
        if len({point[1] for point in triangle}) != 1 or normal(*triangle)[1] <= 0:
            continue
        counts['exact_upward_level_triangles'] += 1
        lines = [(dz, -dx, dz * a[0] - dx * a[1]) for a, b in edges(poly) for dx, dz in [(b[0] - a[0], b[1] - a[1])]]
        center = eroded_center(lines, half_width, clearance)
        if center is None:
            continue
        counts['strict_interior_centered_sweeps'] += 1
        x, z = center
        clear_sq = min((a * x + b * z - c - abs(a) * reach)**2 / (a*a + b*b) for a, b, c in lines)
        require(clear_sq > clearance**2, 'courtyard_contact_exact_sweep_clearance_failed')
        overlaps = [index for index, polygon in enumerate(projected) if index != ordinal and
                    intersects_footprint(polygon, x, z, half_width, clearance)]
        if observe is not None:
            observe(ordinal, (x, triangle[0][1], z), clear_sq, overlaps)
        if overlaps:
            counts['sweeps_with_competing_face_projection'] += 1
            continue
        fit.append((clear_sq, -ordinal, x, triangle[0][1], z))
    if not fit:
        return {'outcome': 'no_isolated_upward_centered_sweep_witness', 'counts': dict(counts), 'contact': None}
    clear_sq, inverse, x, y, z = max(fit)
    return {'outcome': 'exact_upward_isolated_sweep_witness', 'counts': dict(counts, isolated_witnesses=len(fit)),
            'contact': {'native_primitive_ordinal': -inverse, 'analytic_center_world_grid_xyz': [x, y, z],
                        'sweep_position_world_grid_x_ratios': [ratio(x - reach), ratio(x + reach)],
                        'minimum_sweep_margin_to_any_triangle_edge_line_grid_squared_ratio': ratio(clear_sq),
                        'other_faces_intersecting_swept_prism': 0}}


def read_exact_contact_inputs():
    sweep = sealed_json(ingredient(ACADEMY_WALK_PAIR) / 'receipt.json', SWEEP_SHA)
    reach, margin = clearance_basis(sweep)
    manifest = sealed_json(ingredient(SPLIT_PAIR) / 'receipt.json', RECEIPT_SHA)
    metadata = sealed_json(PRIVATE / 'runs/paldea-unified-native-collision-relocation-audit-01/child.log', RELOCATION_AUDIT_SHA)
    gate = metadata['stock_templates']['gate_building_128']
    require(manifest['native_template_sha256'] == gate['sha256'] and manifest['geometry']['candidate_127']['verified_leaf_coverage'] == 127,
            'courtyard_contact_exact_candidate_template_or_leaf_proof_changed')
    row, payload = prepared('courtyard-b5-127')
    require((row['sha256'], row['size'], row['primitive_count']) == (CANDIDATE_SHA, 6588, 127), 'courtyard_contact_exact_127_collider_changed')
    keys = ('type_slot', 'type_name', 'data_offset', 'count', 'flag_byte')
    original_rows = [{key: row[key] for key in keys} for row in gate['typed_item_records']]
    _, _, _, points, _, faces, actual = readback(payload, original_rows, 127)
    require(json.loads(json.dumps(actual)) == {key: manifest['geometry']['candidate_127'][key] for key in actual}
            and len(faces) == 127 and len({index for face in faces for index in face[:3]}) == 93,
            'courtyard_contact_authenticated_geometry_readback_changed')
    return points, faces, reach, margin


def main():
    points, faces, reach, margin = read_exact_contact_inputs()
    report = sweep_witness(points, faces, reach, margin)
    report.update(collider_sha256=CANDIDATE_SHA, collider_receipt_sha256=RECEIPT_SHA, prior_sweep_geometry_sha256=SWEEP_SHA,
                  designed_sweep_length_m=1.176, horizontal_perimeter_reserve_m=.588, grid_units_per_world_unit=UNITS,
                  center_search_scope='nearest strictly interior grid point to each eroded triangle centroid',
                  overlap_scope='closed XZ sweep footprint across the entire sealed block height',
                  native_contact_or_courtyard_registration_verified=False, payload_output_bytes=0)
    print(json.dumps(report, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'courtyard_contact_preflight_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
