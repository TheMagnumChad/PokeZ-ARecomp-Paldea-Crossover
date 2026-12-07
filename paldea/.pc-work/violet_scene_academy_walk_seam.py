"""Stage a matched crossing of two original Academy supports across one sealed edge."""

from collections import Counter
import json
from math import hypot
import re

from violet_scene_academy_collision_blocks import build_proof, edges, normal
from violet_scene_academy_collision_simd import ANCHORS
from violet_scene_academy_floor_stage import SOURCE_FACES
from violet_scene_academy_hotel_stage import STOCK_COLLIDER
from violet_scene_academy_rising_wall import APPROACH_DISTANCE, PARTITION_SHA, REFERENCE_CLEARANCE, admitted_partition
from violet_scene_academy_wall_stage import (HOST, HOUSE_COLLIDER, SIZE, UNITS, arrival_basis, door_landing, mount_fixture,
                                            publish_wall, renderer_control, signed_lines, source_stamp, support_height, validate_names)
from violet_scene_station_assets import ACADEMY_MODEL_INGREDIENT, ACADEMY_WALK_PAIR, ACADEMY_WALK_SUPPORT, receipt
from za_native_scene_delivery import ingredient


ALIASES = (STOCK_COLLIDER, HOUSE_COLLIDER.removesuffix('_col.trcol') + '_c12.trcol')
OLD_FLOOR = {ordinal for group in SOURCE_FACES.values() for ordinal in group}
ROLES = ['upward_support', 'upward_support']


def interior_point(polygon, edge):
    if (len(polygon) not in (3, 4) or not all(normal(polygon[i - 2], polygon[i - 1], p)[1] > 0 for i, p in enumerate(polygon))
            or len({p[1] for p in polygon}) != 1):
        raise ValueError('academy_walk_support_is_not_a_level_convex_contour')
    directed = [pair for pair in edges(polygon) if pair == edge or pair == edge[::-1]]
    if len(directed) != 1:
        raise ValueError('academy_walk_shared_edge_is_not_an_original_perimeter')
    (a, b), = directed
    dx, dz = b[0] - a[0], b[2] - a[2]
    length = hypot(dx, dz)
    ux, uz = dz / length, -dx / length
    x, z = ((a[i] + b[i]) / (2 * UNITS) for i in (0, 2))
    limits = []
    lines = signed_lines(polygon)
    for vx, vz, intercept in lines:
        offset, rate = vx * x + vz * z - intercept, vx * ux + vz * uz
        if rate < 0:
            limits.append(offset / -rate)
    distance = min(APPROACH_DISTANCE, min(limits, default=0) / 2)
    x, z = x + distance * ux, z + distance * uz
    margin = min(vx * x + vz * z - c for vx, vz, c in lines)
    if distance <= 0 or margin <= 0:
        raise ValueError('academy_walk_no_strict_perimeter_crossing_interior')
    return (x, a[1] / UNITS, z), margin, distance, (ux, uz)


def measure(seam, polygons):
    edge = tuple(tuple(v) for v in seam['grid_endpoints_xyz'])
    if [row['geometry_witness'] for row in seam['sides']] != ROLES:
        raise ValueError('academy_walk_requires_two_upward_source_faces')
    a, b = seam['sides']
    position, margin, approach, inward = interior_point(polygons[0], edge)
    destination, final_margin, crossing, outward = interior_point(polygons[1], edge)
    if position[1] != destination[1] or position[1] < 0 or inward != tuple(-v for v in outward):
        raise ValueError('academy_walk_source_surfaces_have_no_level_normal_crossing')
    return {'source_contact_xyz': position, 'paired_destination_xyz': destination,
            'original_grid_edge_midpoint_xyz': tuple((p + q) / (2 * UNITS) for p, q in zip(*edge, strict=True)),
            'horizontal_clearance_to_original_perimeter': margin, 'destination_perimeter_clearance': final_margin,
            'source_approach_to_edge': approach, 'source_crossing_beyond_edge': crossing,
            'source_horizontal_travel_xz': tuple(outward), 'hotel_door_basis_horizontal_travel_xz': tuple(-v for v in outward),
            'prior_bedroom_landing_perimeter_clearance_comparator': REFERENCE_CLEARANCE,
            'two_original_source_face_ordinals': [a['source_primitive'], b['source_primitive']],
            'source_polygons_grid_xyz': polygons, 'floor_crossing_live_verified': False}


def support_at(point, interval, faces, quantized):
    x, y, z = point
    hits = []
    for ordinal, keys, _ in faces[slice(*interval)]:
        points = tuple(quantized[key] for key in keys)
        if not (min(p[1] for p in points) - 1 <= y * UNITS <= max(p[1] for p in points) + 1):
            continue
        triangles = (points[:3],) if len(points) == 3 else (points[:3], (points[0], points[2], points[3]))
        for triangle in triangles:
            if normal(*triangle)[1] > 0:
                height = support_height((triangle,), (x, z))
                if height is not None and abs(height - y) <= 1 / UNITS:
                    hits.append(ordinal)
                    break
    return hits


def ids(source, seam):
    if len(seam['sides']) != 2 or [row['geometry_witness'] for row in seam['sides']] != ROLES:
        raise ValueError('academy_walk_expected_two_original_supports')
    result = []
    for side in seam['sides']:
        block = side['block']
        if not 0 <= block < 17 or block in result:
            raise ValueError('academy_walk_block_is_not_distinct_and_in_partition')
        low, high = source['partition'][block]['range']
        if not low <= side['source_primitive'] < high:
            raise ValueError('academy_walk_face_outside_its_sealed_block')
        result.append(block)
    return tuple(result)


def select(joins, faces, quantized, source, basis):
    candidates, refused = [], Counter()
    for joined in joins:
        for sides in (joined['sides'], joined['sides'][::-1]):
            seam = dict(joined, sides=sides)
            blocks = ids(source, seam)
            polygons = tuple(tuple(quantized[key] for key in faces[side['source_primitive']][1]) for side in sides)
            try:
                approach = measure(seam, polygons)
                door_landing(approach, basis=basis)
                start, end = (approach[name] for name in ('source_contact_xyz', 'paired_destination_xyz'))
                home, away = [source['partition'][block]['range'] for block in blocks]
                if support_at(end, home, faces, quantized) or support_at(start, away, faces, quantized):
                    raise ValueError('academy_walk_opposite_block_already_supports_a_test_endpoint')
            except ValueError as error:
                refused[str(error)] += 1
                continue
            margin = min(approach['horizontal_clearance_to_original_perimeter'], approach['destination_perimeter_clearance'])
            near = min(hypot(start[0] - x, start[2] - z) for x, z in ANCHORS)
            key = (margin < REFERENCE_CLEARANCE, start[1], near, not bool(OLD_FLOOR.intersection(approach['two_original_source_face_ordinals'])),
                   -margin, tuple(approach['two_original_source_face_ordinals']))
            candidates.append((key, seam, approach, blocks))
    return min(candidates, key=lambda row: row[0]) if candidates else None, dict(refused)


def stage():
    root = ingredient(ACADEMY_WALK_PAIR)
    if root.exists() or ingredient(ACADEMY_WALK_SUPPORT).exists():
        raise ValueError('academy_walk_fresh_private_stage_required')
    prior = admitted_partition()
    if prior['cross_block_source_perimeter_edges'] != 279:
        raise ValueError('academy_walk_exact_perimeter_inventory_changed')
    stamp = source_stamp(HOST)
    _, native_pair = renderer_control()
    validate_names(stamp, ALIASES[1:], renderer_ingredient=ACADEMY_MODEL_INGREDIENT)
    basis = arrival_basis()
    result = {}

    def inspect(joins, faces, quantized, encode):
        winner, refused = select(joins, faces, quantized, prior, basis)
        if winner is None:
            print(json.dumps({'academy_walk_selection_failed': 'no_exact_matched_walkable_perimeter',
                              'walkable_joins': len(joins), 'refused': refused}), flush=True)
            raise SystemExit(1)
        _, seam, arrival, blocks = winner
        proofs, payloads, _ = encode(seam)
        result.update(seam=seam, arrival=arrival, blocks=blocks, proofs=proofs, payloads=payloads,
                      admitted_joins=len(joins), refused=refused)

    rebuilt, _, _ = build_proof(inspect_walkable=inspect)
    if json.loads(json.dumps(rebuilt)) != prior or not result:
        raise ValueError('academy_walk_exact_original_partition_replay_changed')
    extra = {'walk_seam_partition_sha256': PARTITION_SHA, 'exact_walkable_seams': result['admitted_joins'],
             'walk_seam_encoded_readbacks': result['proofs'], 'profile_mounts_prior_partial_floor': False,
             'opposite_block_has_no_same_height_support_at_test_endpoint': True, 'selector_refused': result['refused']}
    publish_wall(root, ACADEMY_WALK_SUPPORT, stamp, native_pair, result['payloads'], result['blocks'], ALIASES,
                 result['arrival'], result['seam'], extra=extra, direct_first=True)


def mount_walk(data, *, support_only):
    from za_native_hotel_npc_empty import NAME as EMPTY_HOTEL, mount_empty_spawner

    root = ingredient(ACADEMY_WALK_PAIR)
    manifest = receipt(root / 'receipt.json')
    blocks = ids(admitted_partition(), manifest['source_seam'])
    proof = manifest['walk_seam_encoded_readbacks']
    if (manifest['walk_seam_partition_sha256'] != PARTITION_SHA or not 1 <= manifest['exact_walkable_seams'] <= 279
            or manifest['profile_mounts_prior_partial_floor'] is not False
            or manifest['opposite_block_has_no_same_height_support_at_test_endpoint'] is not True
            or tuple(row['block'] for row in proof) != blocks
            or any((row['private_encoded_size'], row['verified_geometric_primitives'], row['checked_tree_nodes'], row['checked_parent_boxes'])
                   != (SIZE, 128, 51, 174) or not re.fullmatch(r'[a-f0-9]{64}', row['collision_sha256']) for row in proof)):
        raise ValueError('academy_walk_staged_native_proof_changed')
    polygons = tuple(tuple(tuple(point) for point in polygon) for polygon in manifest['arrival']['source_polygons_grid_xyz'])
    arrival = measure(manifest['source_seam'], polygons)
    mount_fixture(data, root, manifest, ALIASES, blocks, tuple(row['collision_sha256'] for row in proof), arrival,
                  support_only=support_only, direct_first=True)
    mount_empty_spawner(ingredient(EMPTY_HOTEL), data)


if __name__ == '__main__':
    try:
        stage()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'academy_walk_stage_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
