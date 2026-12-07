"""Compare the exact _950 nested SceneObject transforms with the cached point pair."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
from itertools import permutations
import json
from math import dist, hypot
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_za_hotel_host_clock import PRIVATE
from za_compass_stock_spawner_950_scene import (
    Archive, CONTROL_NAME, EXTENT, IMAGE, KEY, MEMBER, OWNER, ROOT_COUNT, SCENE_OBJECT, TARGET_NAME,
    TARGET_XYZ_SHA, TEMPLATE, XYZ, _Budget, _Reader, bounded_bytes, control_helpers, fnv, read_member,
    released, require, source_stamp, target_details, vector,
)
from za_compass_stock_spawner_frame import cached


SCENE_JOB, SCENE_SHA = 'paldea-za-compass-stock-spawner-950-scene-01', '24f6d4c40fa860b3b31fe70b86c7da9de81c55883c9c064594f1109fe90008d7'
FRAME_JOB, FRAME_SHA = 'paldea-za-compass-stock-spawner-frame-short-02', '7d6cbb168b9f613b58aab35d2ebc179ee0d81fbef6bc4907e037ff75c5901b66'
JUMP_JOB, JUMP_SHA = 'paldea-za-compass-stock-gare-row58-preflight-01', '0e74a4bdac4b9eca70b9afe04f09e636e1a64e35cfa64d595f783755c8d3dde3'
SPHERE_JOB, SPHERE_SHA = 'paldea-za-poco-stock-spawner-sphere-01', '80e2cdead3d31af02b8d45230d099b2b6c6b804a78f621cd5d8a93341e550b46'
LANDING, LANDING_SHA = 'stock-gare-row58-01', '36d8ac1e963cdd4044f899dd3639f5e9d0950e371fd0935c19d7f47a8d83c4dc'
SEED = 'a088375e94710a5e810a7d509ddde745c0a50c200805e657f98cd4d7dca730ab'
ORDINAL = 52
POINT_NAMES = tuple(f'{TARGET_NAME}_pt{index:03d}' for index in (1, 2))
ZERO, ONE = (0.,) * 3, (1.,) * 3
DECIMAL_CELL_HALF = Fraction(1, 2000)
RECEIPT_CELL_HALF = .0000005


def authority():
    scene = released(SCENE_JOB, SCENE_SHA)
    frame = released(FRAME_JOB, FRAME_SHA)
    jump = released(JUMP_JOB, JUMP_SHA)
    sphere = released(SPHERE_JOB, SPHERE_SHA)
    home = PRIVATE / 'unified-za-qa' / LANDING
    raw = bounded_bytes(home / 'receipt.json', 16 << 10)
    release = json.loads(bounded_bytes(PRIVATE / 'runs' / ('paldea-unified-za-' + LANDING) / 'profile.json', 16 << 10))
    arrival = json.loads(raw)['stock_gare_row58_diagnostic']
    nearby = frame['nearest_t1_jump_to_target']
    details = scene['target_template']
    peers = {tuple(row['child_path']): row for row in details['typed_descendant_records']}
    control = {row['parent_scene_object']: row['payload_sha256'] for row in sphere['original_instance_components']
               if row['child_ordinal'] == 0}
    require(scene['exact_member_sha256'] == MEMBER['decoded_sha256'] and scene['rooted_node_visits'] == 6234
            and scene['exact_target_typed_name_witnesses'] == [{'root_ordinal': ORDINAL, 'is_scene_root': True, 'type': TEMPLATE}]
            and scene['unique_exact_target_root_template'] is True
            and details['embedded_translation_matches_exact_transform_xyz_bits'] is True
            and tuple(peers[(2, index)]['typed_local_record']['name'] for index in (1, 2)) == POINT_NAMES
            and control == {'OuterPlayerTrigger': peers[(1, 0)]['payload_sha256'], 'SpawnRange': peers[(2, 0)]['payload_sha256']},
            'The exact original scoped root, nested point or shared stock component witness changed')
    require(frame['exact_transforms_round_to_cached_origin'][TARGET_NAME] is True
            and frame['two_exact_original_transform_sha256'][TARGET_NAME] == TARGET_XYZ_SHA
            and (nearby['row'], nearby['name']) == (58, 't1_dng_t3_entrance1')
            and frame['nearest_t1_jump_position_sha256'] == jump['donor_xyz_sha256']
            and jump['both_t1_references_reused'] is True and jump['only_gare_pose_bytes_replaced'] is True
            and sha256(raw).hexdigest() == LANDING_SHA and release['label'] == 'paldea-unified-za-' + LANDING
            and release['status'] == 'passed' and release['lease_released'] is release['all_children_exited'] is True
            and arrival['passed'] is arrival['saved_area_t1'] is arrival['source_signed_main_unchanged'] is True
            and arrival['signed_private_main_sha256'] == SEED
            and arrival['private_jump_delivery']['mounted_sha256'] == jump['sha256']
            and (arrival['stock_target_horizontal_error'], arrival['stock_target_vertical_error']) == (0.0, .013181),
            'The exact signed t1 route and original reflected donor position witness changed')
    distances = (nearby['horizontal_units'], nearby['vertical_units'], arrival['stock_target_horizontal_error'],
                 arrival['stock_target_vertical_error'])
    return details, distances


def vectors(table, expected, scope):
    actual = scope['scene_object'](table)
    require(actual == expected and actual['srt_present'] and actual['attach_joint_name'] == '', 'The exact named SceneObject SRT changed')
    pose = table.child(1, required=True)
    values = []
    for slot, name in enumerate(('scale', 'rotation', 'translation')):
        field = pose.field(slot, XYZ.size, required=True)
        data = pose.reader.data[field:field + XYZ.size]
        require(sha256(data).hexdigest() == expected['stored_srt'][name]['sha256'], 'The exact typed SRT lane bits changed')
        values.append(XYZ.unpack(data))
    return values


def graph_vectors(payload, budget, expected, scope):
    reader = _Reader(memoryview(payload), budget)
    roots = reader.root.vector(4, ROOT_COUNT, required=True)
    require(len(roots) == len(set(roots)) == ROOT_COUNT, 'The original scene root vector changed')
    require(json.loads(json.dumps(target_details(reader, roots[ORDINAL], scope))) == expected,
            'The exact original _950 graph or component branches changed')
    root, body = scope['record'](reader, roots[ORDINAL], TEMPLATE)
    template = _Reader(body, budget).root
    width, start = vector(template, 5, 1, 4_096)
    origin = vectors(_Reader(body[start:start + width], budget).root, expected['embedded_scene_object'], scope)
    require(origin[:2] == [ONE, ZERO] and sha256(XYZ.pack(*origin[2])).hexdigest() == TARGET_XYZ_SHA,
            'The exact root identity basis or position changed')
    direct = root.vector(2, 3, required=True)
    range_node, range_body = scope['record'](reader, direct[2], SCENE_OBJECT)
    rows = {tuple(item['child_path']): item for item in expected['typed_descendant_records']}
    range_expected = rows[(2,)]['typed_local_record']
    require(range_expected['name'] == 'SpawnRange', 'The original typed SpawnRange lane changed')
    local_range = vectors(_Reader(range_body, budget).root, range_expected, scope)
    points = []
    for index, address in enumerate(range_node.vector(2, 3, required=True)[1:], 1):
        _, point_body = scope['record'](reader, address, SCENE_OBJECT)
        descriptor = rows[(2, index)]['typed_local_record']
        point = vectors(_Reader(point_body, budget).root, descriptor, scope)
        require(descriptor['name'] == POINT_NAMES[index - 1] and point[:2] == [ONE, ZERO], 'An exact nested point local basis changed')
        points.append(point[2])
    descriptors = [range_expected, *(rows[(2, index)]['typed_local_record'] for index in (1, 2))]
    require(len(points) == 2 and local_range[1] == ZERO and all(value > 0 for value in local_range[0])
            and all(item['attach_transform_stored'] is True and item['keep_world_srt_stored'] is None
                    and item['attach_joint_name'] == '' for item in descriptors), 'The one admitted axis-aligned attachment branch changed')
    return origin[2], local_range[0], local_range[2], points


def compose(origin, scale, shift, points):
    root, local_scale, local_shift = (tuple(map(Fraction, values)) for values in (origin, scale, shift))
    candidates = {}
    for mode, use_scale, use_range in (('parent_scale_then_translation', True, True),
                                       ('parent_translation_only', False, True), ('direct_root_translation_only', False, False)):
        candidates[mode] = [tuple(base + (delta if use_range else 0) + (factor if use_scale else 1) * offset
                                  for base, factor, delta, offset in zip(root, local_scale, local_shift, map(Fraction, point), strict=True))
                            for point in points]
    return candidates


def residuals(candidates, reference):
    reference = [tuple(Fraction(str(axis)) for axis in xyz) for xyz in reference]
    score = {}
    for name, points in candidates.items():
        trials = []
        for order in permutations(reference):
            paired = [tuple(abs(a - b) for a, b in zip(point, cached_point, strict=True))
                      for point, cached_point in zip(points, order, strict=True)]
            trials.append((max(max(axis) for axis in paired), paired))
        maximum = min(trials)[0]
        tied = [paired for error, paired in trials if error == maximum]
        row = {'max_axis_residual_exact': [maximum.numerator, maximum.denominator], 'best_bijection_count': len(tied),
               'within_rounded_source_cell': maximum <= DECIMAL_CELL_HALF}
        if len(tied) == 1:
            row['assigned_point_xz_residuals'] = [hypot(delta[0], delta[2]) for delta in tied[0]]
            row['assigned_point_euclidean_residuals'] = [dist(delta, ZERO) for delta in tied[0]]
        score[name] = row
    return score


def anchor_bounds(origin, point, distances):
    # Only norms survive in the admitted Row 58 receipts. The bearing and signed Y error are unknown.
    xz, y, signed_xz, signed_y = distances
    point_offset = tuple(abs(a - Fraction(b)) for a, b in zip(point, origin, strict=True))
    horizontal = hypot(point_offset[0], point_offset[2])
    travel = signed_xz + 2 * RECEIPT_CELL_HALF
    vertical = signed_y + 2 * RECEIPT_CELL_HALF
    return {'hypothetical_scene_frame_xz_interval': [max(0., abs(xz - horizontal) - travel), xz + horizontal + travel],
            'hypothetical_scene_frame_abs_y_interval': [max(0., abs(y - float(point_offset[1])) - vertical),
                                                        y + float(point_offset[1]) + vertical]}


def probe():
    expected, distances = authority()
    cached_points = cached()
    points = cached_points[TARGET_NAME]
    require(cached_points[CONTROL_NAME][1] == [cached_points[CONTROL_NAME][0]] and len(points[1]) == 2,
            'The exact older control and independent point pair changed')
    scope = control_helpers()
    budget = _Budget()
    budget.deadline = STARTED + .85
    budget.check()
    stamp = source_stamp(IMAGE)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == EXTENT, 'The exact stock scene owner changed')
        archive.read_pack(OWNER, maximum_width=EXTENT[1])
        record, payload, reason = read_member(archive, OWNER, KEY, MEMBER['decoded_size_declared'])
        require(not reason and record == MEMBER and len(payload) == MEMBER['decoded_size_declared'], 'The exact numbered scene changed')
        origin, scale, shift, local = graph_vectors(payload, budget, expected, scope)
        require(set(archive.opened) == {OWNER} and archive.total_read == EXTENT[1] and source_stamp(IMAGE) == stamp,
                'The exact one-owner geometry scope changed')
    candidates = compose(origin, scale, shift, local)
    joins = residuals(candidates, points[1])
    matches = [name for name, row in joins.items() if row['within_rounded_source_cell'] and row['best_bijection_count'] == 1]
    bounds = [anchor_bounds(origin, point, distances) for point in candidates[matches[0]]] if len(matches) == 1 else []
    budget.check()
    print(json.dumps({'kind': 'za_compass_stock_spawner_950_srt_composition', 'scene_receipt_sha256': SCENE_SHA,
                      'signed_landing_receipt_sha256': LANDING_SHA, 'old_rounding_cell_half_width': str(DECIMAL_CELL_HALF),
                      'target_root_origin_bits_sha256': TARGET_XYZ_SHA, 'position_compositions': joins,
                      'cross_source_unique_compositions': matches, 'root_to_original_row58_source_xz': distances[0],
                      'root_to_original_row58_source_abs_y': distances[1], 'signed_pose_error_to_row58_xz_y': list(distances[2:]),
                      'signed_origin_distance_bounds_if_source_frames_agree': bounds,
                      'active_native_matrix_or_ground_path_verified': False, 'payload_output_bytes': 0}, allow_nan=False), flush=True)


def self_test():
    authority()
    variants = compose((10., 0., -1.), (2., 3., 4.), (1., 2., 3.), [(1., 1., 1.), (-1., 0., 2.)])
    report = residuals(variants, [(9., 2., 10.), (13., 5., 6.)])
    assert report['parent_scale_then_translation']['within_rounded_source_cell']
    assert report['parent_scale_then_translation']['best_bijection_count'] == 1
    assert not report['parent_translation_only']['within_rounded_source_cell']
    assert report['parent_scale_then_translation']['max_axis_residual_exact'] == [0, 1]
    interval = anchor_bounds((0., 0., 0.), (Fraction(3), Fraction(1), Fraction()), (5., 2., 0., .01))
    low, high = interval['hypothetical_scene_frame_xz_interval']
    assert low < 2 < 8 < high
    print('Exact source admissions, reversed independent point pairing, and distance interval controls passed.', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else probe)()
