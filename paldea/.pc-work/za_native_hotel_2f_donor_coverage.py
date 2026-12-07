"""Check one donor support target for both retained stock 2F seed-pose candidates."""

from argparse import ArgumentParser
from fractions import Fraction
import json
from math import floor, hypot

from violet_courtyard_block5_contact_preflight import CANDIDATE_SHA, intersects_footprint, read_exact_contact_inputs
from violet_courtyard_block5_sweep_stage import SOURCE_CENTER, UNITS, check_actual_sweep
from za_native_hotel_2f_seed_alignment import GEOMETRY_SHA, OLD, VERTICAL_RESERVE, arrival_basis, calibration_candidates, require, saved_words
from za_native_hotel_saved_pose_compare import released_report


ALIGNMENT_JOB = 'paldea-unified-za-hotel-2f-seed-alignment-01'
ALIGNMENT_SHA = '288f089a27e93a87170ec58bc958d8143a2177a1d67517b9ba5e9fe6a2f52d8c'
SUPPORT = 37


def shared_grid_target(positions):
    first, second = positions
    require((first[0], first[2]) == (second[0], second[2]) and first[1] != second[1]
            and max(abs(first[1]), abs(second[1])) <= VERTICAL_RESERVE,
            'The two released positions do not share one bounded support footprint')
    exact_x, exact_z = (Fraction(first[axis]) * UNITS for axis in (0, 2))
    feet = [Fraction(point[1]) * UNITS for point in positions]
    # Include the two-grid-cell reserve used by the independently checked native bounds.
    support_y = floor(min(feet)) - 2
    exact = exact_x, Fraction(support_y), exact_z
    offset = tuple(round(axis) - source for axis, source in zip(exact, SOURCE_CENTER, strict=True))
    return exact, offset, [(y - support_y) / UNITS for y in feet]


def unshifted_disjoint(points, faces, center, reach, reserve):
    x, _, z = center
    return not any(intersects_footprint([(points[index][0], points[index][2]) for index in face[:3]],
                                        x, z, reach + reserve, reserve) for face in faces)


def placement():
    prior = released_report(ALIGNMENT_JOB, ALIGNMENT_SHA)
    require(prior['geometry_receipt_sha256'] == GEOMETRY_SHA and prior['same_native_2f_seed_and_continue_words'] is True
            and prior['direct_order_sign_candidates_matching_1f'] == prior['direct_candidates_supported_by_exact_upward_2f_polygon']
            == prior['distinct_supported_pose_candidates'] == 2 and prior['diagnostic_candidate'] is None,
            'Expected both sealed 2F filtered position candidates')
    one_floor, seed = saved_words()
    dx, dz = arrival_basis()
    lobby = ((dx - OLD[0], 0., dz - OLD[2]), (dx - OLD[0], 0., dz - OLD[2] - 6))
    candidates = [row['candidate_2f_feet_xyz'] for row in calibration_candidates(one_floor, lobby, seed)]
    require(len(candidates) == len(set(candidates)) == 2, 'The exact candidate count or distinction changed')
    exact, offset, drops = shared_grid_target(candidates)
    points, faces, reach, reserve = read_exact_contact_inputs()
    source_center = tuple(axis - delta for axis, delta in zip(exact, offset, strict=True))
    proof = check_actual_sweep(points, faces, source_center, reach, reserve)
    require(unshifted_disjoint(points, faces, exact, reach, reserve),
            'The original-coordinate donor is not an isolated no-support comparator')
    first, second = candidates
    return offset, {'alignment_receipt_sha256': ALIGNMENT_SHA, 'collider_sha256': CANDIDATE_SHA, 'support_primitive': SUPPORT,
                    'candidate_distance': hypot(*(b - a for a, b in zip(first, second, strict=True))),
                    'horizontal_candidate_distance': 0.0, 'minimum_vertical_drop': float(min(drops)),
                    'maximum_vertical_drop': float(max(drops)), 'translated_face_covers_both_with_clearance': True,
                    'sealed_horizontal_reserve': float(reserve / UNITS), 'only_below_support_competitors': True,
                    'competing_face_height_classes': proof['relative_height_class_counts'],
                    'unshifted_whole_block_disjoint_from_both_footprints': True,
                    'native_actor_pose_or_contact_verified': False, 'bytes_staged': 0}


def self_test():
    center, _, drops = shared_grid_target(((3.125, -.03125, 4.0), (3.125, .03125, 4.0)))
    assert center == (1600, -18, 2048) and min(drops) == Fraction(2, UNITS)
    distant = [(0, 0, 0), (16, 0, 0), (0, 0, 16)]
    assert unshifted_disjoint(distant, [(0, 1, 2, 2)], center, 100, 200)
    close = [(1600, 0, 2048), (1601, 0, 2048), (1600, 0, 2049)]
    assert not unshifted_disjoint(close, [(0, 1, 2, 2)], center, 100, 200)
    print('Shared vertical clearance and whole-donor negative projection checks passed', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        _, report = placement()
        print(json.dumps(report, allow_nan=False), flush=True)
