"""Read typed geometry and cross-check bounds in the exact staged Hotel Z collider."""

from collections import Counter, defaultdict
import json
from math import isfinite
import struct

from violet_scene_collision_convert import data_range
from violet_scene_collision_index import indexes
from violet_scene_collision_tags import children, inspect_tagged
from violet_scene_collision_tna import decode_staged
from violet_scene_collision_type_audit import inspect_type
from violet_scene_native_geometry import mesh_tree
from violet_scene_station_assets import checked_payloads
from za_native_gate_building_capacity import PRIMITIVE, SECTION, TREE, item_counts
from za_native_scene_delivery import ingredient
from za_native_station_asset_identity import HOTEL_COLLISION, HOTEL_MODEL_OWNER, LAYER, QA, receipt


NAME = 'supplied-hotel-pair-identity-01'
SIZE = 53444
DIGEST = '27f52efa6a2cdc9ac0c157c81b01ec7ef710a2ea94dc7b7fe1c9f3a1b283f178'
SHAPE = 'hknpMeshShape'
SIMD = 'hkcdSimdTree::Node'
UNITS = 512
TOLERANCE = 2 / UNITS


def staged():
    root = ingredient(NAME)
    manifest = receipt(root / 'receipt.json')
    runtime = receipt(QA / NAME / 'station-asset-read-report.json')
    row, = (row for row in manifest['files'] if row['logical_path'] == HOTEL_COLLISION)
    observed, = (row for row in runtime['files'] if row['logical_path'] == HOTEL_COLLISION)
    paired, = runtime['pairs']
    if (manifest['kind'] != 'za_station_asset_identity' or not manifest['source_romfs_unchanged']
            or runtime['ingredient'] != NAME or not runtime['native_run_verified']
            or not paired['joint_complete_runtime_bytes'] or paired['pack'] != HOTEL_MODEL_OWNER
            or (row['size'], row['sha256'], row['source_pack']) != (SIZE, DIGEST, HOTEL_MODEL_OWNER)
            or (observed['covered_bytes'], observed['sha256']) != (SIZE, DIGEST)):
        raise ValueError('Expected the exact Hotel Z collider and full paired native delivery receipt')
    (_, data), = checked_payloads(root, [row], LAYER)
    return data


def patches(payload, data):
    (_, start, end), = (p for p in children(payload, 8, len(payload)) if p[0]['tag'] == 'INDX')
    rows = [row for row in children(payload, start, end) if row[0]['tag'] == 'PTCH']
    result = {}
    for _, pos, stop in rows:
        while pos < stop:
            _, count = struct.unpack_from('<II', payload, pos)
            pos += 8
            for (offset,) in struct.iter_unpack('<I', payload[pos:pos + 4 * count]):
                result[offset] = struct.unpack_from('<I', data, offset)[0]
            pos += 4 * count
    return result


def span(data, row, width, cap):
    start, count = row['data_offset'], row['count']
    stop = start + width * count
    limit = row['next_offset']
    if not 0 < count <= cap or not 0 <= start < stop <= limit <= len(data) or limit - stop > 15 or any(data[stop:limit]):
        raise ValueError('Typed array does not fit the expected record width and bounded zero padding')
    return data[start:stop]


def simd_boxes(data, row):
    blob = span(data, row, 128, 512)
    boxes = []
    for ordinal, start in enumerate(range(0, len(blob), 128)):
        fields = struct.unpack_from('<24f', blob, start)
        for lane in range(4):
            low = tuple(fields[8 * axis + lane] for axis in range(3))
            high = tuple(fields[8 * axis + 4 + lane] for axis in range(3))
            if all(isfinite(a) and isfinite(b) and -1e6 <= a <= b <= 1e6 for a, b in zip(low, high)) and low != high:
                boxes.append((ordinal, lane, low, high))
    return boxes


def matching_boxes(low, high, boxes):
    return [{'node': node, 'lane': lane} for node, lane, a, b in boxes
            if max(abs(x - y) for x, y in zip((*a, *b), (*low, *high))) <= TOLERANCE]


def envelope(low, high):
    return {'low': low, 'high': high, 'xyz_extents': [b - a for a, b in zip(low, high)]}


def simd_report(data, index, row):
    boxes = simd_boxes(data, row)
    result = {'item': index, 'typed_node_count': row['count'], 'coherent_finite_lanes': len(boxes)}
    if not boxes:
        return boxes, result
    low = tuple(min(box[2][axis] for box in boxes) for axis in range(3))
    high = tuple(max(box[3][axis] for box in boxes) for axis in range(3))
    broad = []
    thin = []
    for node, lane, a, b in boxes:
        bounds = {'node': node, 'lane': lane, **envelope(a, b)}
        x, y, z = bounds['xyz_extents']
        if x and z:
            broad.append((x * z, bounds))
            if y <= 0.08 * min(x, z):
                thin.append((x * z, bounds))
    result.update(candidate_finite_lane_union=envelope(low, high),
                  individual_lanes_matching_union=matching_boxes(low, high, boxes)[:8],
                  wide_xz_lane_samples=[entry for _, entry in sorted(broad, key=lambda pair: pair[0], reverse=True)[:6]],
                  thin_y_threshold_relative_to_shorter_xz_extent=0.08,
                  thin_y_lane_candidates=[entry for _, entry in sorted(thin, key=lambda pair: pair[0], reverse=True)[:8]])
    return boxes, result


def section_reference_pattern(data, at, refs, items):
    patched = tuple((offset, items.get(refs[at + offset], {}).get('type_name', 'null_or_untyped'))
                    for offset in range(0, 48, 4) if at + offset in refs)
    words = struct.unpack_from('<4I', data, at)
    candidate_types = tuple(items.get(word, {}).get('type_name') for word in words)
    return patched, candidate_types


def section_geometry(data, at, refs, items, *, keep_geometry=None):
    targets = [items.get(refs.get(at + offset)) for offset in (0, 4, 8, 12)]
    if any(row is None for row in targets) or [row['type_name'] for row in targets] != [TREE, PRIMITIVE, 'hkUint8', 'hkUint8']:
        raise ValueError('Section does not have the four known typed patched arrays')
    tree, primitive, vertex, flags = targets
    face_blob = span(data, primitive, 4, 256)
    vertices = span(data, vertex, 1, 6 * 256 + 2)
    span(data, tree, 28, 256)
    span(data, flags, 1, 64)
    if (len(vertices) <= 2 or (len(vertices) - 2) % 6 or any(vertices[-2:])
            or flags['count'] != (primitive['count'] + 3) // 4):
        raise ValueError('Section vertex or face flag packing differs from the verified layout')
    points = tuple(struct.iter_unpack('<3H', vertices[:-2]))
    faces = tuple(struct.iter_unpack('<4B', face_blob))
    return prove_section_geometry(data, at, tree, points, faces, keep_geometry=keep_geometry)


def prove_section_geometry(data, at, tree, points, faces, *, keep_geometry=None):
    used = set().union(*map(set, faces))
    if max(used) >= len(points) or any(len(set(face[:3])) != 3 for face in faces):
        raise ValueError('Section face indices do not witness the vertex array')
    origin = struct.unpack_from('<3i', data, at + 16)
    steps = struct.unpack_from('<3f', data, at + 28)
    grid_origin = struct.unpack_from('<3h', data, at + 40)
    if not all(isfinite(step) and 1e-8 <= step <= 1e6 for step in steps):
        raise ValueError('Section grid steps do not support coordinate reconstruction')
    coordinates = [tuple((value + base) / UNITS for value, base in zip(point, origin)) for point in points]
    grid = [tuple(value / step - base for value, step, base in zip(point, steps, grid_origin)) for point in coordinates]
    proof = mesh_tree(data, tree, points, faces, grid, exact_grid=True)
    covered = next(row['primitive_boxes_covering_vertices'] for row in proof['quantized_bounds_candidates']
                   if row['mapping'] == 'stored_grid' and row['axes'] == (0, 1, 2))
    if (not proof['preorder_graph_verified'] or covered != len(faces)
            or proof['parent_boxes_covering_child'] != proof['parent_box_checks']):
        raise ValueError('Section vertices do not satisfy all original preorder boxes')
    if keep_geometry is not None:
        keep_geometry((coordinates, faces))
    return {'used_vertices': len(used), 'primitive_records': len(faces), 'aabb8_nodes': tree['count'],
            'low': tuple(min(coordinates[i][axis] for i in used) for axis in range(3)),
            'high': tuple(max(coordinates[i][axis] for i in used) for axis in range(3))}


def inspect(payload, *, observe_section=None):
    envelope = inspect_tagged(payload)
    if not envelope['tag_tree_validated'] or envelope['sdk_tokens'] != ['20220200']:
        raise ValueError('Expected one validated native TAG0 SDK marker')
    _, sections = inspect_type(payload)
    types, _ = decode_staged(payload, sections, count_includes_null=True, split_high_prefix=True, allow_unambiguous_zero=True)
    index_report = indexes(payload, types)
    rows = index_report['resolved_item_records']
    if observe_section is not None:
        shape_counts = Counter()
        for row in rows:
            name = row['type_name']
            if name.startswith('hknp') and name.endswith('Shape'):
                shape_counts[name] += row['count']
        if shape_counts != {SHAPE: 1}:
            raise ValueError('Expected exactly one native mesh collision shape')
    begin, end = data_range(payload)
    data = memoryview(payload)[begin:end]
    refs = patches(payload, data)  # indexes validated every PTCH group, location and target above.
    offsets = sorted({row['data_offset'] for row in rows} | {len(data)})
    endings = dict(zip(offsets, offsets[1:]))
    items = {index: dict(row, next_offset=endings[row['data_offset']]) for index, row in enumerate(rows, 1)}
    simd_items = {}
    simd_arrays = []
    for index, row in items.items():
        if row['type_name'] == SIMD:
            try:
                boxes, metadata = simd_report(data, index, row)
            except ValueError as error:
                metadata = {'item': index, 'typed_node_count': row['count'], 'withheld_reason': str(error)}
            else:
                simd_items[index] = boxes
            simd_arrays.append(metadata)
    shapes = defaultdict(list)
    for index, row in items.items():
        start, stop = row['data_offset'], row['next_offset']
        if row['type_name'] == SHAPE and row['count'] == 1 and 0 < stop - start <= 512:
            links = {target for offset, target in refs.items() if start <= offset < stop and target in items}
            arrays = [target for target in links if items[target]['type_name'] == SIMD]
            for target in links:
                if items[target]['type_name'] == SECTION and len(arrays) == 1:
                    shapes[target].append((index, arrays[0]))
    reports = []
    for index, row in items.items():
        if row['type_name'] != SECTION:
            continue
        result = {'section_item': index, 'count': row['count'], 'sections': []}
        reports.append(result)
        try:
            span(data, row, 48, 64)
            links = shapes[index]
            boxes = simd_items.get(links[0][1], []) if len(links) == 1 else []
        except ValueError as error:
            result['withheld_reason'] = str(error)
            continue
        result.update(linked_shape_and_simd_items=links, coherent_simd_lanes=len(boxes))
        patterns = Counter()
        for ordinal in range(row['count']):
            at = row['data_offset'] + 48 * ordinal
            patterns[section_reference_pattern(data, at, refs, items)] += 1
            selected = []
            try:
                geometry = section_geometry(data, at, refs, items,
                                            keep_geometry=selected.append if observe_section is not None else None)
            except ValueError as error:
                result['sections'].append({'ordinal': ordinal, 'withheld_reason': str(error)})
                continue
            low, high = geometry['low'], geometry['high']
            matches = matching_boxes(low, high, boxes)
            if observe_section is not None and len(links) == 1 and matches:
                observe_section(*selected[0])
            result['sections'].append({'ordinal': ordinal, **geometry, **envelope(low, high),
                                       'matching_independent_simd_lanes': matches[:8], 'coordinate_frame_corroborated': bool(matches)})
        result['section_reference_patterns'] = [
            {'record_count': count, 'validated_patch_sites_and_target_types': patched,
             'first_four_words_matching_item_types_without_pointer_claim': candidates}
            for (patched, candidates), count in patterns.most_common()]
        geometry_rows = result['sections']
        if all('low' in section for section in geometry_rows):
            low = tuple(min(section['low'][axis] for section in geometry_rows) for axis in range(3))
            high = tuple(max(section['high'][axis] for section in geometry_rows) for axis in range(3))
            matches = matching_boxes(low, high, boxes)
            result['section_union'] = {**envelope(low, high),
                                       'matching_independent_simd_lanes': matches[:8],
                                       'all_sections_independently_matched': all(section['coordinate_frame_corroborated'] for section in geometry_rows),
                                       'coordinate_frame_corroborated': bool(matches)}
    return {'typed_counts': item_counts(rows), 'patch_groups': index_report['patch_groups'],
            'validated_patch_sites': index_report['checked_file_relative_patch_locations'],
            'standalone_typed_simd_arrays': simd_arrays, 'section_items': reports,
            'section_codec_candidate_units': UNITS, 'independent_coordinate_tolerance': TOLERANCE,
            'active_world_pose_verified': False}


if __name__ == '__main__':
    print(json.dumps({'sha256': DIGEST, 'size': SIZE, **inspect(staged())}, indent=2), flush=True)
