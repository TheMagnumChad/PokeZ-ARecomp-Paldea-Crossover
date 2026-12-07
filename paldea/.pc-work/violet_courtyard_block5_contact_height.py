"""Clip competing faces in the two sealed courtyard sweep footprints."""

from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_courtyard_block5_contact_preflight import (CANDIDATE_SHA, PRIVATE, RECEIPT_SHA, SWEEP_SHA, UNITS,
                                                       ratio, read_exact_contact_inputs, require, sealed_json, sweep_witness)
from violet_scene_bedroom_collision_partition import edges


FOOTPRINT_SHA = '9f79d5c32a8acb701e21b724ba0725a33d3ada1352269f9dac4de0b6a7bf862f'


def clip_axis(polygon, axis, boundary, greater):
    if not polygon:
        return []
    result = []
    for left, right in edges(polygon):
        source_inside = left[axis] >= boundary if greater else left[axis] <= boundary
        target_inside = right[axis] >= boundary if greater else right[axis] <= boundary
        if source_inside:
            result.append(left)
        if source_inside != target_inside:
            fraction = (boundary - left[axis]) / (right[axis] - left[axis])
            result.append(tuple(a + (b - a) * fraction for a, b in zip(left, right, strict=True)))
    return result


def clipped_height_range(triangle, bounds, support_y):
    xlo, xhi, zlo, zhi = bounds
    polygon = [tuple(Fraction(value) for value in point) for point in triangle]
    for axis, boundary, greater in ((0, xlo, True), (0, xhi, False), (2, zlo, True), (2, zhi, False)):
        polygon = clip_axis(polygon, axis, Fraction(boundary), greater)
    if not polygon:
        return None
    heights = [point[1] - support_y for point in polygon]
    return min(heights), max(heights)


def classify_footprint(points, faces, ordinal, center, clear_sq, overlaps, reach, margin):
    x, support_y, z = center
    width = reach + margin
    bounds = x - width, x + width, z - margin, z + margin
    entries, highest_below, closest_above = [], [], []
    for competitor in overlaps:
        triangle = [points[index] for index in faces[competitor][:3]]
        heights = clipped_height_range(triangle, bounds, support_y)
        require(heights is not None, 'courtyard_contact_height_sat_and_exact_clip_disagreed')
        low, high = heights
        if high < 0:
            classification = 'strictly_below'
            highest_below.append(high)
        elif low > 0:
            classification = 'strictly_above'
            closest_above.append(low)
        elif low < 0 < high:
            classification = 'crosses_support_height'
        else:
            classification = 'touches_support_height'
        entries.append({'native_competing_primitive_ordinal': competitor, 'relative_height_class': classification,
                        'signed_y_grid_range_relative_to_support': [ratio(low), ratio(high)]})
    return {'support_native_primitive_ordinal': ordinal, 'support_center_world_grid_xyz': center,
            'sweep_position_world_grid_x_ratios': [ratio(x - reach), ratio(x + reach)],
            'xz_clip_rectangle_grid_ratios': [ratio(value) for value in bounds],
            'squared_lateral_clearance_grid_ratio': ratio(clear_sq), 'competing_faces': entries,
            'relative_height_class_counts': dict(Counter(row['relative_height_class'] for row in entries)),
            'closest_strictly_below_clearance_grid_ratio': ratio(-max(highest_below)) if highest_below else None,
            'closest_strictly_above_clearance_grid_ratio': ratio(min(closest_above)) if closest_above else None,
            'all_competing_faces_strictly_below_support': bool(entries) and len(highest_below) == len(entries)}


def main():
    prior = sealed_json(PRIVATE / 'runs/paldea-violet-courtyard-block5-contact-preflight-01/child.log', FOOTPRINT_SHA)
    require(prior['collider_sha256'] == CANDIDATE_SHA and prior['collider_receipt_sha256'] == RECEIPT_SHA
            and prior['prior_sweep_geometry_sha256'] == SWEEP_SHA and prior['contact'] is None
            and prior['outcome'] == 'no_isolated_upward_centered_sweep_witness'
            and prior['counts'] == {'exact_upward_level_triangles': 6, 'strict_interior_centered_sweeps': 2,
                                    'sweeps_with_competing_face_projection': 2}, 'courtyard_contact_height_prior_named_scope_changed')
    points, faces, reach, margin = read_exact_contact_inputs()
    candidates = []

    def collect(ordinal, center, clear_sq, overlaps):
        require(len(candidates) < 2 and overlaps, 'courtyard_contact_height_exact_two_footprints_changed')
        candidates.append(classify_footprint(points, faces, ordinal, center, clear_sq, overlaps, reach, margin))

    result = sweep_witness(points, faces, reach, margin, observe=collect)
    require(len(candidates) == 2 and result == {key: prior[key] for key in result},
            'courtyard_contact_height_old_footprint_replay_changed')
    print(json.dumps({'collider_sha256': CANDIDATE_SHA, 'prior_footprint_receipt_sha256': FOOTPRINT_SHA,
                      'prior_sweep_geometry_sha256': SWEEP_SHA, 'grid_units_per_world_unit': UNITS,
                      'exact_candidates': candidates, 'candidates_with_only_below_support_competitors':
                      [row['support_native_primitive_ordinal'] for row in candidates if row['all_competing_faces_strictly_below_support']],
                      'native_contact_verified': False, 'payload_output_bytes': 0}, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'courtyard_contact_height_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
