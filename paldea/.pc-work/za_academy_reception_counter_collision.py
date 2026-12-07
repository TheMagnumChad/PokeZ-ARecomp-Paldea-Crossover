"""Compare the sealed counter bind box with the mounted primary Academy collider."""

from time import monotonic

STARTED = monotonic()

from fractions import Fraction
import json
from math import isfinite
import struct
import sys

from violet_courtyard_block5_contact_height import clip_axis
from violet_scene_collision_convert import data_range, normal
from za_academy_reception_counter_bind import (
    BIND_JOB, BIND_PROFILE, BIND_SHA, BIND_VERTICES, LAUNCHER_PROFILE, LAUNCHER_SHA,
    MOUNT, QA, RUN, SCENE_SHA, exact_asset, pinned, released, require,
)
from za_native_gate_building_capacity import GATE_BUILDING_SHA, building_counts
from za_native_gate_building_geometry import world_grid_records


SKIN_JOB = 'paldea-unified-za-paldea-acad-counter-skin-01'
SKIN_PROFILE = '82e2a3b1353dab7e1d4761f6912d3019abf5b452e4eb233417b932dbd4aa71e9'
SKIN_SHA = '280a5605853403de09fca85c4df4f72a079862f1a0d190f2e46f04dd1260cda9'
BASE_SCENE_SHA = 'd8098d5299b46aa9cae5aa29b70697e7f6aa42b75949706d477516f589f2648a'
STAGE_JOB = 'paldea-unified-violet-academy-full-collision-stage-01'
STAGE_PROFILE = '28781c6177b29057fd2b5559cd0082339a16c9f151257ac981ceecc6c8daa004'
STAGE_SHA = '03e310fcd0280300b174bb01f3e3633a2da67a0eb846b993fb035cf6b4644068'
STAGE_NAME = 'violet-acad-full-col-01'
STAGE_MANIFEST = 'c0990656edfa5b4f998d42be1eaf044ab5a89fd5b751050bb99719358d8b323f'
PARTITION_SHA = '04825adfeca4a56985e834f7d8398dda717d6df894a3865a55c54026ca4374b8'
READBACK_JOB = 'paldea-unified-violet-academy-full-runtime-readback-01'
READBACK_PROFILE = '03f0030601e522ff959fafe02e9e8aabf9756c8a3ecd26f79c380fafce9f4cf9'
READBACK_SHA = '1688946a7adf121d9bdabd33d3a52b12bc0a0a4e05a736389f9feeef6de72e08'
LAYOUT_JOB = 'paldea-unified-native-collision-relocation-audit-01'
LAYOUT_PROFILE = '05abada108e471e5d6a55b19c085db17d3d923994621cea28b911aa49bcadf0f'
LAYOUT_SHA = 'fdcffabdd8c42c2f088272ae3e59c1d5aa6229a48a5e3423fe379429771154ee'
STEM = 'field_graphic/paldea_scene/p1_acad_floor00/p1_acad_floor00'
UNITS, BLOCKS, FACES, BLOCK_SIZE, CAPACITY = 512, 17, 1232, 6588, 128
COUNTS = {'geometry_sections': 1, 'primitive_records': CAPACITY, 'aabb8_nodes': 51,
          'simd_nodes': 3, 'vertex_capacity_6byte_plus_zero_tail': 179}


def read_closed(job, profile_sha, child_sha, cap):
    return json.loads(pinned(released(job, profile_sha) / 'child.log', cap, child_sha))


def grid_box(bounds):
    require(len(bounds) == 3 and all(len(axis) == 2 and all(isfinite(value) for value in axis)
                                     and axis[0] < axis[1] for axis in bounds), 'counter_collision_invalid_bind_box')
    return tuple(tuple(Fraction(value) * UNITS for value in axis) for axis in bounds)


def authority():
    bind = read_closed(BIND_JOB, BIND_PROFILE, BIND_SHA, 1024)
    skin = read_closed(SKIN_JOB, SKIN_PROFILE, SKIN_SHA, 1024)
    released(f'paldea-unified-za-{RUN}', LAUNCHER_PROFILE)
    launch = json.loads(pinned(QA / RUN / 'receipt.json', 128 << 10, LAUNCHER_SHA))
    scene = launch['academy_reception_geometry']['scene']
    renderer = launch['academy_reception_geometry']['renderer']
    require(bind['referenced_vertex_count'] == BIND_VERTICES
            and skin['declared_skin_pair_status'] == 'known_skin_semantics_absent'
            and skin['mounted_purple_root_model_component_only'] is True
            and skin['original_violet_sibling_animation_attached_to_mounted_root'] is False
            and launch['academy_area_retained'] == 'p1_acad' and launch['full_academy_delivery_count'] == 461
            and (scene['native_sha256'], scene['composed_sha256']) == (BASE_SCENE_SHA, SCENE_SHA)
            and (scene['native_root_objects'], scene['donor_root_objects'], scene['donor_reachable_nodes']) == (18, 1, 2)
            and scene['native_root_fields_preserved'] is scene['native_object_order_preserved'] is True
            and scene['nested_topology_preserved'] is True
            and renderer['original_parent_srt'] == [[1, 1, 1], [0, 0, 0], [0, 0, 0]],
            'counter_collision_shared_identity_frame_changed')

    stage = read_closed(STAGE_JOB, STAGE_PROFILE, STAGE_SHA, 1024)
    readback = read_closed(READBACK_JOB, READBACK_PROFILE, READBACK_SHA, 32 << 10)
    manifest = json.loads(pinned(QA / '_ingredients' / STAGE_NAME / 'receipt.json', 96 << 10, STAGE_MANIFEST))
    require((stage['ingredient'], stage['source_faces'], stage['verified_blocks']) == (STAGE_NAME, FACES, BLOCKS)
            and (manifest['kind'], manifest['source_face_count']) == ('violet_academy_full_main_collider', FACES)
            and manifest['all_source_geometry_staged'] is True and manifest['prior_partial_floor_included'] is False
            and manifest['sealed_partition_sha256'] == readback['sealed_partition_sha256'] == PARTITION_SHA
            and len(manifest['native_block_proofs']) == readback['staged_main_collision_blocks'] == BLOCKS
            and all(readback['runs'][arm]['full_native_collider_read_ranges'] == BLOCKS for arm in ('save', 'reload'))
            and readback['independent_reload_matches_committed_checkpoint'] is True,
            'counter_collision_primary_partition_or_delivery_changed')
    paths = []
    for block, (row, proof) in enumerate(zip(manifest['files'][1:], manifest['native_block_proofs'], strict=True)):
        require((proof['block'], proof['private_encoded_size'], proof['verified_geometric_primitives'],
                 proof['checked_tree_nodes'], proof['checked_parent_boxes']) == (block, BLOCK_SIZE, CAPACITY, 51, 174)
                and (row['size'], row['sha256']) == (BLOCK_SIZE, proof['collision_sha256'])
                and 0 < proof['encoded_vertices'] <= COUNTS['vertex_capacity_6byte_plus_zero_tail'],
                'counter_collision_exact_encoded_block_changed')
        paths.append((MOUNT / f'{STEM}_p{block:02}.trcol', row['sha256'], proof['encoded_vertices']))
    gate = read_closed(LAYOUT_JOB, LAYOUT_PROFILE, LAYOUT_SHA, 32 << 10)['stock_templates']['gate_building_128']
    require((gate['sha256'], gate['data_file_offset'], gate['data_bytes']) == (GATE_BUILDING_SHA, 32, 3712)
            and gate['stock_geometry_counts'] == COUNTS
            and (gate['bvh_leaf_coverage'], gate['bvh_parent_bounds_verified']) == (CAPACITY, 174),
            'counter_collision_typed_grid_record_layout_changed')
    return grid_box(bind['bind_xyz_bounds']), paths, gate['typed_item_records']


def triangles(payload, items, used_vertices):
    require(data_range(payload) == (32, 3744) and building_counts(payload, items) == COUNTS,
            'counter_collision_exact_block_layout_changed')
    points, faces = world_grid_records(payload, items, COUNTS)
    require(len(faces) == CAPACITY and {index for face in faces for index in face} == set(range(used_vertices)),
            'counter_collision_exact_block_vertex_coverage_changed')
    for a, b, c, d in faces:
        yield points[a], points[b], points[c]
        if d != c:
            yield points[a], points[c], points[d]


def clipped(triangle, box):
    if any(max(point[axis] for point in triangle) < lo or min(point[axis] for point in triangle) > hi
           for axis, (lo, hi) in enumerate(box)):
        return []
    polygon = [tuple(Fraction(value) for value in point) for point in triangle]
    for axis, (lo, hi) in enumerate(box):
        polygon = clip_axis(polygon, axis, lo, True)
        polygon = clip_axis(polygon, axis, hi, False)
    return polygon


def overlap_counts(faces, box):
    counts = {'triangles_checked': 0, 'room_floor_y0_area_overlaps': 0, 'upright_above_floor_area_overlaps': 0,
              'other_area_overlaps': 0, 'edge_or_point_only_overlaps': 0}
    for triangle in faces:
        counts['triangles_checked'] += 1
        n = normal(*triangle)
        require(any(n), 'counter_collision_degenerate_mounted_triangle')
        polygon = clipped(triangle, box)
        if not polygon:
            continue
        has_area = any(any(normal(polygon[0], a, b)) for a, b in zip(polygon[1:], polygon[2:]))
        if not has_area:
            key = 'edge_or_point_only_overlaps'
        elif n[1] > 0 and all(point[1] == 0 for point in triangle):
            key = 'room_floor_y0_area_overlaps'
        elif n[1] ** 2 * 2500 <= sum(lane ** 2 for lane in n) and max(point[1] for point in polygon) > 0:
            key = 'upright_above_floor_area_overlaps'
        else:
            key = 'other_area_overlaps'
        counts[key] += 1
    return counts


def probe():
    from probe_world_resources import _Budget

    budget = _Budget()
    budget.deadline = STARTED + .85
    box, paths, items = authority()

    def geometry():
        for path, digest, count in paths:
            yield from triangles(exact_asset(path, BLOCK_SIZE, digest, budget), items, count)
            budget.check()

    counts = overlap_counts(geometry(), box)
    budget.check()
    return {'shared_identity_frame': 'p1_acad', 'collision_grid_units_per_world_unit': UNITS,
            'primary_violet_source_face_count': FACES, 'primary_mounted_collision_blocks': BLOCKS,
            'primary_mounted_primitive_records': BLOCKS * CAPACITY, **counts, 'live_counter_contact_verified': False}


def self_test():
    box = grid_box(((-1 / UNITS, 2 / UNITS), (-1 / UNITS, 2 / UNITS), (-1 / UNITS, 2 / UNITS)))
    floor = ((0, 0, 0), (0, 0, 2), (2, 0, 0))
    upright = ((1, 0, 0), (1, 2, 0), (1, 0, 2))
    other = ((0, 1, 0), (0, 1, 2), (2, 1, 0))
    touch = ((2, 1, 1), (3, 1, 0), (3, 1, 2))
    missed_by_triangle = ((1, 1, 4), (4, 1, 1), (4, 1, 4))
    assert overlap_counts((floor, upright, other, touch, missed_by_triangle), box) == {
        'triangles_checked': 5, 'room_floor_y0_area_overlaps': 1, 'upright_above_floor_area_overlaps': 1,
        'other_area_overlaps': 1, 'edge_or_point_only_overlaps': 1}


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--self-test']:
            self_test()
        else:
            require(not sys.argv[1:], 'counter_collision_no_arguments_expected')
            print(json.dumps(probe(), allow_nan=False), flush=True)
    except (AssertionError, IndexError, KeyError, OSError, StopIteration, TypeError, ValueError, struct.error) as error:
        code = str(error)
        print(json.dumps({'counter_collision_check_failed': type(error).__name__,
                          'reason': code if code.startswith('counter_') and code.isidentifier() else None}), flush=True)
        sys.exit(1)
