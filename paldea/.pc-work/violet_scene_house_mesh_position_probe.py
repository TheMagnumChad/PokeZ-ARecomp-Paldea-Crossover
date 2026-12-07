"""Refine House positions using the proven narrow u16 index and stride layouts."""
from collections import Counter, defaultdict
import json
from math import hypot, isfinite
from pathlib import Path
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_dependencies import DATA, _Budget, _Reader
from violet_scene_house_mesh_bounds_probe import (
    BUFFER, COLLIDER_BOUNDS, COLLIDER_SHA, FLOOR, MESH, bounds, compare_floor, load_exact_controls,
    normal, read_pairs, stream_layout,
)
from violet_scene_render_compare import table_vector
from violet_scene_station_assets import receipt


STRIDES = {36, 52}
COLLIDER_FLOOR_TRIANGLES = 8
COLLIDER_FLOOR_XZ_AREA = 23.89


def small_words(table):
    values = {}
    for slot, present in enumerate(table.slots):
        if not present:
            continue
        try:
            value = table.scalar(slot, 'I')
        except ValueError:
            continue
        if value <= 128:
            values[str(slot)] = value
    return values


def attribute_profile(row):
    reader = row.reader
    groups = row.vector(3, 1, required=True)
    if len(groups) != 1:
        raise ValueError('house_position_attribute_group_count_changed')
    group = reader.table(groups[0])
    if group.byte_size != 12 or len(group.slots) != 2 or not all(group.slots):
        raise ValueError('house_position_attribute_group_shape_changed')
    profile = {'small_u32_words': small_words(group), 'candidate_attribute_table_vectors': {}}
    for slot in (0, 1):
        try:
            target = group.pointer(slot, required=True)
            count = reader.unpack('I', target)
        except ValueError:
            continue
        children = table_vector(group, slot, count) if count <= 16 else ()
        if children:
            profile['candidate_attribute_table_vectors'][str(slot)] = [
                {'inline_bytes': child.byte_size, 'small_u32_words': small_words(child),
                 'present_slots': [i for i, offset in enumerate(child.slots) if offset]}
                for child in children]
    return profile


def attribute_profiles(mesh, strides, budget):
    reader = _Reader(memoryview(mesh), budget)
    rows = reader.root.vector(1, len(strides), required=True)
    if len(rows) != len(strides):
        raise ValueError('house_position_attribute_mesh_count_changed')
    profiles = defaultdict(Counter)
    for at, stride in zip(rows, strides):
        profile = attribute_profile(reader.table(at))
        profiles[stride][json.dumps(profile, sort_keys=True)] += 1
    budget.check()
    return {stride: [dict(json.loads(profile), mesh_records=count) for profile, count in sorted(histogram.items())]
            for stride, histogram in sorted(profiles.items())}


def plane_witnesses(floor_triangles):
    bins = defaultdict(list)
    for points, perpendicular in floor_triangles:
        for axis, signed in enumerate(perpendicular):
            limits = [point[axis] for point in points]
            if abs(signed) > 2e-5 and max(limits) - min(limits) <= 2 / 512:
                bins[axis, round(sum(limits) * 512 / 3)].append((points, signed / 2))
    witnesses = []
    for (axis, band), entries in bins.items():
        area = sum(abs(signed) for _, signed in entries)
        if len(entries) < 2 or area <= .01:
            continue
        box = bounds(point for points, _ in entries for point in points)
        witness = {'plane_axis': axis, 'estimated_plane_coordinate': band / 512, 'axis_bounds': box,
                   'projected_area': area, 'triangles': len(entries),
                   'positive_normal_triangles': sum(signed > 0 for _, signed in entries)}
        if axis == 1:
            witness.update(compare_floor(box), projected_area_difference_from_collider=area - COLLIDER_FLOOR_XZ_AREA)
        witnesses.append(witness)
    return sorted(witnesses, key=lambda row: (-row['projected_area'], row['plane_axis']))


def inspect_layouts(pairs, layouts, fmt, offsets):
    whole, floor_triangles = [], []
    bad_bounds, flat_meshes = 0, 0
    for (_, _, _), (indices, stream, stride, parts) in zip(pairs, layouts):
        points = {index: struct.unpack_from(fmt, stream, index * stride + offsets[stride]) for index in set(indices)}
        if any(not isfinite(value) or abs(value) > 500 for point in points.values() for value in point):
            bad_bounds += 1
            continue
        whole.extend(points.values())
        good_mesh = False
        for start, count, material in parts:
            for i in range(start, start + count, 3):
                triangle = tuple(points[indices[j]] for j in range(i, i + 3))
                cross = normal(*triangle)
                if hypot(*cross) <= 1e-6:
                    continue
                good_mesh = True
                if material == FLOOR:
                    floor_triangles.append((triangle, cross))
        flat_meshes += not good_mesh
    floors = plane_witnesses(floor_triangles)
    if bad_bounds or flat_meshes == len(pairs) or not floors:
        return None, {'meshes_with_out_of_range_coordinates': bad_bounds, 'meshes_without_nondegenerate_triangles': flat_meshes,
                      'nondegenerate_floor_triangles': len(floor_triangles), 'candidate_floor_planes': len(floors)}
    geometry = bounds(whole)
    return {'outer_axis_bounds': geometry, 'outer_axis_extents': [hi - lo for lo, hi in geometry],
            'meshes_with_nondegenerate_triangles': len(pairs) - flat_meshes,
            'outer_xyz_endpoint_deltas': [[a - b for a, b in zip(render, collision)]
                                          for render, collision in zip(geometry, COLLIDER_BOUNDS)],
            'floor_material_nondegenerate_triangles': len(floor_triangles),
            'floor_material_triangle_surface_area': sum(hypot(*cross) / 2 for _, cross in floor_triangles),
            'planar_floor_bands': floors[:8], 'candidate_floor_plane_count': len(floors)}, None


def refine(pairs):
    layout = [stream_layout(parts, streams, 0, 2) for _, parts, streams in pairs]
    if any(row is None for row in layout):
        raise ValueError('house_position_proven_index_evidence_changed')
    strides = {row[2] for row in layout}
    candidates, rejected = [], []
    result = {'candidates': candidates, 'rejections': rejected, 'expected_stride_subset_observed': strides <= STRIDES,
              'checked_stride_by_mesh_ordinal': [row[2] for row in layout],
              'index_referenced_vertices_by_mesh_ordinal': [len(set(row[0])) for row in layout]}
    if not result['expected_stride_subset_observed']:
        return result
    smallest = min(strides)
    for fmt, alignment in (('<3f', 4), ('<3e', 2)):
        width = struct.calcsize(fmt)
        for offset in range(0, smallest - width + 1, alignment):
            for from_end in ((False, True) if len(strides) > 1 else (False,)):
                offsets = {stride: offset + (stride - smallest if from_end else 0) for stride in sorted(strides)}
                identity = {'format_candidate': fmt, 'offset_by_stride': offsets}
                found, reason = inspect_layouts(pairs, layout, fmt, offsets)
                if found is not None:
                    candidates.append(dict(identity, **found))
                else:
                    rejected.append(dict(identity, **reason))
    return result


def main():
    prior = receipt(DATA / 'violet-house-render-mesh-bounds-01.json')
    if (prior['translated_collider_sha256'] != COLLIDER_SHA or prior['position_candidate_count'] != 0
            or prior['stream_role_witnesses'][0] != {'index_stream_slot': 0, 'index_word_bytes': 2,
                                                     'fully_accounted_mesh_pairs': 16}):
        raise ValueError('house_position_previous_exact_stream_witness_changed')
    controls = load_exact_controls()
    budget = _Budget()
    budget.deadline = monotonic() + 9
    pairs = read_pairs(controls[MESH], controls[BUFFER], budget)
    if [[len(stream) for stream in streams] for _, _, streams in pairs] != prior['paired_stream_bytes']:
        raise ValueError('house_position_previous_stream_bytes_changed')
    result = refine(pairs)
    result['attribute_group_profiles'] = attribute_profiles(
        controls[MESH], result['checked_stride_by_mesh_ordinal'], budget)
    result.update(translated_collider_local_bounds=COLLIDER_BOUNDS,
                  translated_collider_y_zero_floor={'positive_normal_triangles': COLLIDER_FLOOR_TRIANGLES,
                                                    'projected_xz_area': COLLIDER_FLOOR_XZ_AREA},
                  exact_main_camera_delivery_witness=prior['native_direct_main_camera_run'],
                  candidate_layouts_based_on_mesh_shape_before_collision_comparison=True,
                  disk_position_schema_verified=False, native_world_registration_verified=False)
    budget.check()
    with (DATA / 'violet-house-render-mesh-position-02.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({'position_candidates': len(result['candidates']), 'rejected_layouts': len(result['rejections']),
                      'index_derived_vertex_strides': sorted(set(result['checked_stride_by_mesh_ordinal'])),
                      'disk_position_schema_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'house_mesh_position_failed': type(error).__name__,
                          'reason': reason or 'read_or_validation_refused'}), flush=True)
        raise SystemExit(1) from None
