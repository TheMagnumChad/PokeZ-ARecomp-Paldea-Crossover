"""Compare exact saved position words against prior door calibration and stock 2F ground faces."""

from argparse import ArgumentParser
from itertools import permutations, product
import json
from math import hypot, isfinite
from struct import unpack

from violet_scene_academy_wall_stage import ENTRY_LIFT, arrival_basis, segment_distance, support_height
from violet_scene_bedroom_collision_partition import edges
from violet_scene_collision_convert import normal
from za_native_hotel_2f_contact_owner import RELOAD, require
from za_native_hotel_2f_collider_member import probe
from za_native_hotel_2f_exit_pose import STOCK_CONTROL_SHA, STOCK_FRAMES, STOCK_RECEIPT_SHA
from za_native_hotel_2f_item_geometry import classify_item_geometry
from za_native_hotel_collision_bounds import TOLERANCE, UNITS
from za_native_hotel_door_exit_stage import OLD
from za_native_hotel_elevator_2f_saved_token import RUN as SEED, SOURCE_2F_MAIN_SHA, TARGET
from za_native_hotel_save_location_token import CONTROLS, headers, launcher_contract, reviewed_control, small_payload
from za_native_hotel_saved_pose_compare import SAVE_SIZE, checked_pair, checked_pose_run, location_key, released_report, sealed_mains
from za_native_station_save_location_token import HOTEL, same_shape


GEOMETRY_JOB = 'paldea-unified-za-hotel-2f-item-geometry-02'
GEOMETRY_SHA = '3b6e6fa134d9bd3a42821d5d93bdbf8bb7ef3fedb6a7121a445214a9b9ff5ea8'
RELOAD_CONTROL_SHA = 'ba1060d69cf6ef97308079d09ed06646525673273587ec8367981f4dac4d4ceb'
RELOAD_RECEIPT_SHA = '19bd75fd262b0b4d95231c1a6f1c2163d41da299e06a2798a41f575122841062'
RELOAD_FRAME_SHA = '19ec2062f8fedeedbfbc4660e1720c227c529546633b9ae7bd01461fc42509f1'
# This is the existing measured minimum interior clearance in the successful Hotel ground-seam fixture.
HORIZONTAL_RESERVE = .294
VERTICAL_RESERVE = ENTRY_LIFT + TOLERANCE


def exact_words(raw, key, expected_token, contract):
    row = headers(raw, contract)[1].get(key)
    require(same_shape(row) and small_payload(raw, key, row._replace(width=len(expected_token)), contract[0]) == expected_token,
            'The exact native Hotel location block or token changed')
    fields = row._replace(offset=row.offset + 32, stream_offset=row.stream_offset + 32, width=12)
    words = unpack('<3f', small_payload(raw, key, fields, contract[0]))
    require(all(isfinite(word) for word in words), 'The exact saved float window is not finite')
    return words


def saved_words():
    anchors = checked_pair()
    _, seed = checked_pose_run(SEED, STOCK_CONTROL_SHA, STOCK_RECEIPT_SHA, STOCK_FRAMES)
    control, saved = checked_pose_run(RELOAD, RELOAD_CONTROL_SHA, RELOAD_RECEIPT_SHA, ((2900, RELOAD_FRAME_SHA),))
    require(control['qa_save_seed'] == SEED and control['input'] == '900:A:10,3050:STICK_LEFT:25',
            'The exact 2F Continue held pose changed')
    contract = launcher_contract()
    initial = [reviewed_control(i, case) for i, case in enumerate(CONTROLS)]
    key = location_key(list(sealed_mains(initial, expected_size=SAVE_SIZE)), contract)
    paths = [*anchors, (seed / 'save/save_0/main', SOURCE_2F_MAIN_SHA), (saved / 'save/save_0/main', SOURCE_2F_MAIN_SHA)]
    first, second, two_floor, reloaded = (exact_words(raw, key, token, contract) for raw, token in zip(
        sealed_mains(paths, expected_size=SAVE_SIZE), (HOTEL, HOTEL, TARGET, TARGET), strict=True))
    require(reloaded == two_floor and abs(hypot(*(b - a for a, b in zip(first, second, strict=True))) - 6) < .001,
            'The 2F held seed or the verified 1F six-unit displacement no longer reproduces')
    return (first, second), two_floor


def calibration_candidates(words, expected, two_floor):
    candidates = []
    for order in permutations(range(3)):
        for signs in product((-1, 1), repeat=3):
            def point(values):
                return tuple(values[index] * sign for index, sign in zip(order, signs, strict=True))

            errors = [tuple(a - b for a, b in zip(point(src), target, strict=True))
                      for src, target in zip(words, expected, strict=True)]
            if any(hypot(error[0], error[2]) > HORIZONTAL_RESERVE or abs(error[1]) > VERTICAL_RESERVE for error in errors):
                continue
            candidates.append({'save_word_offsets_for_xyz': [32 + 4 * lane for lane in order], 'signs_xyz': signs,
                               'max_1f_horizontal_fit_error': max(hypot(e[0], e[2]) for e in errors),
                               'candidate_2f_feet_xyz': point(two_floor)})
    return candidates


def support_hits(meshes, position):
    x, y, z = position
    if abs(y) > VERTICAL_RESERVE:
        return []
    found = []
    for section, (points, faces) in enumerate(meshes):
        grid = [tuple(int(value * UNITS) for value in point) for point in points]
        for ordinal, face in enumerate(faces):
            indices = face[:3] if len(set(face)) == 3 and face[2] == face[3] else face
            if len(set(indices)) != len(indices):
                continue
            polygon = tuple(grid[index] for index in indices)
            if any(p[1] != 0 for p in polygon):
                continue
            triangles = (polygon,) if len(polygon) == 3 else (polygon[:3], (polygon[0], polygon[2], polygon[3]))
            if any(normal(*triangle)[1] <= 0 for triangle in triangles) or support_height(triangles, (x, z)) is None:
                continue
            clearance = min(segment_distance((x, z), a, b) for a, b in edges(polygon))
            if clearance >= HORIZONTAL_RESERVE:
                found.append({'section': section, 'primitive': ordinal, 'floor_y': 0.0, 'perimeter_clearance': clearance})
    return found


def main():
    expected = released_report(GEOMETRY_JOB, GEOMETRY_SHA)['geometry']
    floor, = (plane for plane in expected['axis_neutral_plane_candidates'] if (plane['axis_index'], plane['height_grid']) == (1, 0))
    require(expected['status'] == 'verified_2f_item_geometry_and_topology' and expected['stored_units_per_unit'] == UNITS
            and (floor['primitives'], floor['positive_winding']) == (9, 7), 'The exact independently bounded 2F ground family changed')
    one_floor, two_floor = saved_words()
    dx, dz = arrival_basis()
    first_floor_pose = ((dx - OLD[0], 0., dz - OLD[2]), (dx - OLD[0], 0., dz - OLD[2] - 6))
    candidates = calibration_candidates(one_floor, first_floor_pose, two_floor)
    supported = []
    if candidates:
        selected = []
        result = probe(inspect_geometry=lambda payload, budget: classify_item_geometry(
            payload, budget, allow_inactive_zero=True, observe_meshes=selected.append))
        require(json.loads(json.dumps(result['geometry'], allow_nan=False)) == expected and len(selected) == 1,
                'The exact 2F geometry evidence did not reproduce')
        for row in candidates:
            hits = support_hits(selected[0], row['candidate_2f_feet_xyz'])
            if hits:
                supported.append(dict(row, floor_hits=hits))
    points = {row['candidate_2f_feet_xyz'] for row in supported}
    report = {'geometry_receipt_sha256': GEOMETRY_SHA, 'same_native_2f_seed_and_continue_words': True,
              'admitted_1f_door_motion_world_units': 6, 'direct_order_sign_candidates_matching_1f': len(candidates),
              'direct_candidates_supported_by_exact_upward_2f_polygon': len(supported),
              'distinct_supported_pose_candidates': len(points), 'diagnostic_candidate': supported[0] if len(points) == 1 else None,
              'candidate_frame_cross_area_invariance_verified': False, 'native_actor_pose_or_contact_verified': False,
              'source_writes': 0, 'raw_save_data_emitted': False}
    print(json.dumps(report, allow_nan=False), flush=True)


def self_test():
    words = ((1., 0., 7.), (1., 0., 1.))
    candidate = calibration_candidates(words, words, (-.5, 0., .5))
    assert len(candidate) == 2 and len({row['candidate_2f_feet_xyz'] for row in candidate}) == 1
    assert calibration_candidates(words, ((4., 0., 7.), (4., 0., 1.)), (-.5, 0., .5)) == []
    mesh = [([(-1., 0., 0.), (-1., 0., 1.), (0., 0., 1.), (0., 0., 0.)], [(0, 1, 2, 3)])]
    assert support_hits(mesh, (-.5, 0., .5))[0]['perimeter_clearance'] == .5
    assert support_hits(mesh, (-.99, 0., .5)) == [] and support_hits(mesh, (-.5, 2., .5)) == []
    print('Direct saved-axis candidates, exact upward footprint and perimeter-clearance controls passed', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    self_test() if parser.parse_args().self_test else main()
