"""Select and stage one genuine rising wall from the sealed Academy partition."""

from collections import Counter
import json
from math import hypot
import re

from violet_scene_academy_collision_blocks import build_proof, edges, normal
from violet_scene_academy_collision_simd import ANCHORS
from violet_scene_academy_wall_stage import (
    BLOCK_RECEIPT, BLOCK_RECEIPT_SHA, ENTRY_LIFT, HOST, HOUSE_COLLIDER, QA, SIZE, UNITS, arrival_basis, checked_json,
    door_landing, floor_basis, landing,
    mount_fixture, publish_wall, renderer_control, signed_lines, source_stamp, validate_names, wall_relation,
)
from violet_scene_station_assets import ACADEMY_MODEL_INGREDIENT, ACADEMY_RISE_PAIR, ACADEMY_RISE_SUPPORT, receipt
from za_native_scene_delivery import ingredient


ALIASES = tuple(HOUSE_COLLIDER.removesuffix('_col.trcol') + f'_c{i}.trcol' for i in (10, 11))
REFERENCE_CLEARANCE = .294
APPROACH_DISTANCE = 2 * REFERENCE_CLEARANCE
PARTITION_SHA = '04825adfeca4a56985e834f7d8398dda717d6df894a3865a55c54026ca4374b8'


def admitted_partition():
    report = checked_json(QA.parent / 'runs' / BLOCK_RECEIPT / 'child.log', 16 * 1024, BLOCK_RECEIPT_SHA)
    if (report['private_partition_geometry_sha256'] != PARTITION_SHA or len(report['partition']) != 17
            or report['two_sided_exact_shared_palette_wall_join_candidates'] != 173 or report['source_faces'] != 1232):
        raise ValueError('academy_rise_original_partition_scope_changed')
    return report


def floor_overlap(start, end, floor):
    for triangle in floor:
        low, high = 0., 1.
        for x, z, c in signed_lines(triangle):
            first, last = (x * u + z * v - c for u, v in (start, end))
            if first < 0 and last < 0:
                break
            if first < 0:
                low = max(low, first / (first - last))
            elif last < 0:
                high = min(high, first / (first - last))
        else:
            if low <= high:
                return True
    return False


def midpoint_rise(wall, edge):
    a, b = edge
    dx, dz = b[0] - a[0], b[2] - a[2]
    mid = (dx * dx + dz * dz) / 2
    length_along = [((p[0] - a[0]) * dx + (p[2] - a[2]) * dz, p[1]) for p in wall]
    ends = [y0 + (y1 - y0) * (mid - x0) / (x1 - x0) for (x0, y0), (x1, y1) in edges(length_along)
            if x0 != x1 and min(x0, x1) <= mid <= max(x0, x1)]
    ends.extend(y for x, y in length_along if x == mid)
    return (max(ends) - a[1]) / UNITS


def measure(seam, support, wall, floor):
    edge = tuple(tuple(point) for point in seam['grid_endpoints_xyz'])
    roles = [row['geometry_witness'] for row in seam['sides']]
    if roles != ['upward_support', 'vertical_face'] or len({point[1] for point in support}) != 1:
        raise ValueError('academy_rise_requires_level_support_and_one_vertical_face')
    a, b = seam['sides']
    relation = wall_relation(wall, edge, source_face=b['source_primitive'])
    rise = midpoint_rise(wall, edge)
    if relation['wall_nonseam_height_delta_range'][0] <= 0 or rise <= ENTRY_LIFT:
        raise ValueError('academy_rise_wall_does_not_clear_native_entry_lift')
    arrival = landing(support, edge, source_face=a['source_primitive'], ground_permitted=True, approach_distance=APPROACH_DISTANCE)
    x, y, z = arrival['source_contact_xyz']
    dx, dz = arrival['source_horizontal_toward_edge_xz']
    end = x + dx, z + dz
    if support[0][1] == 0 and floor_overlap((x, z), end, floor):
        raise ValueError('academy_rise_approach_overlaps_existing_ground_fixture')
    wall_normals = [normal(*wall[:3])]
    if len(wall) == 4:
        wall_normals.append(normal(wall[0], wall[2], wall[3]))
    if any(row[0] * dx + row[2] * dz >= 0 for row in wall_normals):
        raise ValueError('academy_rise_wall_does_not_face_support_approach')
    return dict(arrival, **relation, projected_wall_rise_at_approach_midpoint=rise, source_approach_travel_world_units=hypot(dx, dz),
                nearest_previous_ground_anchor_distance_xz=min(hypot(x - u, z - v) for u, v in ANCHORS),
                approach_same_height_ground_fixture_overlap=False, wall_normals_face_the_support=True)


def select(joins, faces, quantized, floor, basis):
    ranked, refused = [], Counter()
    for row in joins:
        seam = dict(row, sides=sorted(row['sides'], key=lambda side: side['geometry_witness']))
        polygons = [tuple(quantized[key] for key in faces[side['source_primitive']][1]) for side in seam['sides']]
        try:
            arrival = measure(seam, *polygons, floor)
            door_landing(arrival, basis=basis)
        except ValueError as error:
            refused[str(error)] += 1
            continue
        key = (not arrival['meets_prior_bedroom_clearance_comparator'], arrival['source_contact_xyz'][1],
               arrival['nearest_previous_ground_anchor_distance_xz'], -arrival['horizontal_clearance_to_original_perimeter'],
               -arrival['projected_wall_rise_at_approach_midpoint'], tuple(side['source_primitive'] for side in seam['sides']))
        ranked.append((key, seam, arrival))
    if not ranked:
        return None, None, dict(refused)
    _, winner, approach = min(ranked, key=lambda row: row[0])
    return winner, approach, dict(refused)


def selected_ids(source, seam):
    roles = [side['geometry_witness'] for side in seam['sides']]
    ids = tuple(side['block'] for side in seam['sides'])
    if roles != ['upward_support', 'vertical_face'] or len(ids) != 2 or len(set(ids)) != 2:
        raise ValueError('academy_rise_expected_two_source_roles_in_distinct_blocks')
    for side in seam['sides']:
        if not 0 <= side['block'] < 17:
            raise ValueError('academy_rise_source_block_outside_sealed_partition')
        low, high = source['partition'][side['block']]['range']
        if not low <= side['source_primitive'] < high:
            raise ValueError('academy_rise_source_face_outside_sealed_block')
    return ids


def stage():
    root = ingredient(ACADEMY_RISE_PAIR)
    if root.exists() or ingredient(ACADEMY_RISE_SUPPORT).exists():
        raise ValueError('academy_rise_fresh_private_stage_required')
    prior = admitted_partition()
    stamp = source_stamp(HOST)
    _, pair = renderer_control()
    validate_names(stamp, ALIASES, renderer_ingredient=ACADEMY_MODEL_INGREDIENT)
    floor = floor_basis()
    basis = arrival_basis()
    result = {}

    def inspect(joins, faces, quantized, encode):
        if len(joins) != 173:
            raise ValueError('academy_rise_admitted_seam_inventory_changed')
        seam, arrival, refused = select(joins, faces, quantized, floor, basis)
        if seam is None:
            print(json.dumps({'academy_rise_selection_failed': 'no_exact_upward_wall_with_supported_approach', 'refused': refused}), flush=True)
            raise SystemExit(1)
        blocks = selected_ids(prior, seam)
        readback, payloads, _ = encode(seam)
        result.update(seam=seam, arrival=arrival, blocks=blocks, readback=readback, payloads=payloads,
                      feasible=len(joins) - sum(refused.values()))

    rebuilt, _, _ = build_proof(inspect_alternatives=inspect)
    if json.loads(json.dumps(rebuilt)) != prior or not result:
        raise ValueError('academy_rise_exact_original_partition_replay_changed')
    extra = {'rising_wall_partition_sha256': PARTITION_SHA, 'rising_wall_feasible_seams': result['feasible'],
             'rising_wall_encoded_readbacks': result['readback']}
    publish_wall(root, ACADEMY_RISE_SUPPORT, stamp, pair, result['payloads'], result['blocks'], ALIASES,
                 result['arrival'], result['seam'], extra=extra)


def mount_rise(data, *, support_only):
    root = ingredient(ACADEMY_RISE_PAIR)
    manifest = receipt(root / 'receipt.json')
    prior = admitted_partition()
    ids = selected_ids(prior, manifest['source_seam'])
    readback = manifest['rising_wall_encoded_readbacks']
    if (manifest['rising_wall_partition_sha256'] != PARTITION_SHA or not 1 <= manifest['rising_wall_feasible_seams'] <= 173
            or tuple(row['block'] for row in readback) != ids
            or any((row['private_encoded_size'], row['verified_geometric_primitives'], row['checked_tree_nodes'], row['checked_parent_boxes'])
                   != (SIZE, 128, 51, 174) or not re.fullmatch(r'[a-f0-9]{64}', row['collision_sha256']) for row in readback)):
        raise ValueError('academy_rise_staged_native_proof_changed')
    arrival = manifest['arrival']
    polygons = [tuple(tuple(point) for point in arrival[f'{name}_grid_corners_xyz']) for name in ('support', 'wall')]
    rebuilt = measure(manifest['source_seam'], *polygons, floor_basis())
    mount_fixture(data, root, manifest, ALIASES, ids, tuple(row['collision_sha256'] for row in readback), rebuilt,
                  support_only=support_only)


if __name__ == '__main__':
    try:
        stage()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'academy_rise_stage_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
