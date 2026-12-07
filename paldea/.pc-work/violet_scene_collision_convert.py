"""Translate the verified single-section Violet collision into its native Z-A QA template."""
from hashlib import sha256
import json
from math import ceil, floor, isfinite, sqrt
import struct

from violet_scene_collision_tags import DATA, children, chunk
from violet_scene_legacy_geometry import vertex
from violet_scene_native_geometry import mesh_tree


def data_range(payload):
    tag, stop = chunk(payload, 0, len(payload))
    if tag['tag'] != 'TAG0' or stop != len(payload):
        raise ValueError('Invalid tagged collision extent')
    return next((at, end) for info, at, end in children(payload, 8, stop) if info['tag'] == 'DATA')


def item(rows, type_name):
    found, = [row for row in rows if row['type_name'] == type_name]
    return found['data_offset'], found['count']


def enclosed_bounds(points, faces):
    return [tuple((floor(min(points[index][axis] for index in face)),
                   ceil(max(points[index][axis] for index in face))) for axis in range(3)) for face in faces]


def normal(a, b, c):
    u, v = (tuple(value - origin for value, origin in zip(point, a)) for point in (b, c))
    return u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]


def planar_quad(points, face):
    a, b, c, d = (points[index] for index in face)
    reference = normal(a, b, c)
    length = sqrt(sum(value * value for value in reference))
    distance = abs(sum(value * (tip - start) for value, tip, start in zip(reference, d, a)))
    return length and distance <= length * .004 and all(
        sum(first * second for first, second in zip(reference, other)) > 0
        for other in (normal(b, c, d), normal(c, d, a), normal(d, a, b)))


def validate_gate_proof(native_report):
    tree_report = native_report['tree']
    if (not tree_report['preorder_graph_verified'] or not native_report['stored_grid_candidate']['matches_floor_minus_one']
            or not any(row['mapping'] == 'stored_grid' and row['axes'] == [0, 1, 2]
                       and row['primitive_boxes_covering_vertices'] == tree_report['indexed_primitives']
                       for row in tree_report['quantized_bounds_candidates'])):
        raise ValueError('native_collision_quantization_not_verified')


def convert_selected_collision(legacy, native):
    """Keep the native serialization and acceleration-tree topology while replacing their geometry."""
    old_sha, native_sha = (sha256(payload).hexdigest() for payload in (legacy, native))
    types = json.loads((DATA / 'violet-collision-item-types-01.json').read_text(encoding='utf-8'))
    old_report = json.loads((DATA / 'violet-collision-legacy-section-scan-01.json').read_text(encoding='utf-8'))
    native_report = json.loads((DATA / 'violet-native-collision-quantization-01.json').read_text(encoding='utf-8'))
    if (types['violet']['sha256'], old_report['sha256'], types['za_native']['sha256'], native_report['sha256']) != (
            old_sha, old_sha, native_sha, native_sha):
        raise ValueError('collision_conversion_input_digest_mismatch')
    layout, = old_report['matching_layouts']
    if layout != {'domain_offset': 16, 'domain_vector_lanes': 4, 'codec_offset': 48, 'offset_first': True,
                  'widths': [11, 11, 10]}:
        raise ValueError('unsupported_legacy_section_layout')
    validate_gate_proof(native_report)

    old_start, old_end = data_range(legacy)
    source = memoryview(legacy)[old_start:old_end]
    old_items = types['violet']['resolved_item_records']
    old_section, section_count = item(old_items, 'hkcdStaticMeshTree::Section')
    old_faces, old_face_count = item(old_items, 'hkcdStaticMeshTree::Primitive')
    packed, packed_count = item(old_items, 'unsigned int')
    assert section_count == 1 and old_faces - old_section == 96 and packed == old_faces + old_face_count * 4
    lower = struct.unpack_from('<3f', source, old_section + 16)
    upper = struct.unpack_from('<3f', source, old_section + 32)
    origin = struct.unpack_from('<3f', source, old_section + 48)
    steps = struct.unpack_from('<3f', source, old_section + 60)
    vertices = [vertex(word, (11, 11, 10), origin, steps)
                for (word,) in struct.iter_unpack('<I', source[packed:packed + 4 * packed_count])]
    assert all(isfinite(value) for point in vertices for value in point)
    assert all(abs(min(axis) - minimum) <= 2 * step and abs(max(axis) - maximum) <= 2 * step
               for axis, minimum, maximum, step in zip(zip(*vertices), lower, upper, steps))
    original_faces = list(struct.iter_unpack('<BBBB', source[old_faces:packed]))
    assert all(max(face) < len(vertices) and len(set(face[:3])) == 3 for face in original_faces)

    # shortcut: keep the verified template item sizes and tree topology for this collider, then generalize when adding areas.
    rows = types['za_native']['resolved_item_records']
    _, capacity = item(rows, 'hknpMeshShape::GeometrySection::Primitive')
    split = capacity - len(original_faces)
    faces = []
    for a, b, c, d in original_faces:
        if split and len({a, b, c, d}) == 4 and planar_quad(vertices, (a, b, c, d)):
            faces.extend(((a, b, c, c), (a, c, d, d)))
            split -= 1
        else:
            faces.append((a, b, c, d))
    if split or len(faces) != capacity:
        raise ValueError('cannot_preserve_faces_in_verified_native_template')
    result, node_count = encode_gate_mesh(native, rows, native_report, vertices, faces)
    return result, {'legacy_sha256': old_sha, 'native_template_sha256': native_sha,
                    'converted_sha256': sha256(result).hexdigest(), 'source_vertices': len(vertices),
                    'source_primitives': len(original_faces), 'native_primitives': capacity,
                    'checked_bvh_nodes': node_count, 'native_load_verified': False}


def encode_gate_mesh(native, rows, native_report, vertices, faces):
    """Write geometry into the verified native gate template's fixed item spans."""
    tree_report = native_report['tree']
    section, section_count = item(rows, 'hknpMeshShape::GeometrySection')
    aabb, node_count = item(rows, 'hknpAabb8TreeNode')
    primitive, capacity = item(rows, 'hknpMeshShape::GeometrySection::Primitive')
    arrays = sorted((row for row in rows if row['type_name'] == 'hkUint8'), key=lambda row: -row['count'])
    vertex_data, flag_data = arrays
    vertex_capacity = (vertex_data['count'] - 2) // 6
    assert section_count == 1 and aabb - section == 48 and primitive - aabb == 28 * node_count
    assert vertex_data['data_offset'] - primitive == 4 * capacity and flag_data['count'] * 4 == capacity
    assert 0 < len(vertices) <= vertex_capacity and 6 * vertex_capacity + 2 == vertex_data['count']
    assert len(faces) == capacity and all(0 <= min(face) <= max(face) < len(vertices) for face in faces)
    native_start, native_end = data_range(native)
    encoded = bytearray(native[native_start:native_end])
    section_origin = tuple(floor(min(axis) * 512) for axis in zip(*vertices))
    quantized = [tuple(round(value * 512) - base for value, base in zip(point, section_origin)) for point in vertices]
    if not all(0 <= value <= 65535 for point in quantized for value in point):
        raise ValueError('donor_exceeds_native_section_vertex_range')
    if any(not any(normal(quantized[a], quantized[b], quantized[c])) for a, b, c, _ in faces):
        raise ValueError('quantization_collapsed_collision_face')
    decoded = [tuple((value + base) / 512 for value, base in zip(point, section_origin)) for point in quantized]
    min_corner = tuple(map(min, zip(*decoded)))
    max_corner = tuple(map(max, zip(*decoded)))
    # The broad-phase grid origin is signed 16-bit even for an elevated flat floor.
    grid_steps = tuple(struct.unpack('<f', struct.pack('<f', max((hi - lo) / 252, 1 / (512 * 252), abs(lo) / 32760)))[0]
                       for lo, hi in zip(min_corner, max_corner))
    grid_origin = tuple(floor(lo / stride) - 1 for lo, stride in zip(min_corner, grid_steps))
    if not all(-32768 <= value <= 32767 for value in grid_origin):
        raise ValueError('donor_exceeds_native_tree_origin_range')
    grid = [tuple(value / stride - base for value, stride, base in zip(point, grid_steps, grid_origin))
            for point in decoded]
    bounds = enclosed_bounds(grid, faces)
    assert all(0 <= minimum <= maximum <= 255 for box in bounds for minimum, maximum in box)
    struct.pack_into('<3i3f3h', encoded, section + 16, *section_origin, *grid_steps, *grid_origin)
    for index, face in enumerate(faces):
        struct.pack_into('<BBBB', encoded, primitive + 4 * index, *face)
    for index in range(vertex_capacity):
        struct.pack_into('<3H', encoded, vertex_data['data_offset'] + 6 * index,
                         *quantized[index % len(quantized)])
    flags = flag_data['data_offset']
    encoded[flags:flags + flag_data['count']] = bytes(flag_data['count'])

    saved_node_bounds = {}
    internal = set(tree_report['internal_node_indices'])
    for node in reversed(range(node_count)):
        start = aabb + node * 28
        boxes = []
        for slot in range(4):
            if not all(encoded[start + 8 * axis + slot] <= encoded[start + 8 * axis + 4 + slot] for axis in range(3)):
                continue
            child = encoded[start + 24 + slot]
            box = saved_node_bounds[child] if node in internal else bounds[child]
            for axis, (low, high) in enumerate(box):
                encoded[start + 8 * axis + slot], encoded[start + 8 * axis + 4 + slot] = low, high
            boxes.append(box)
        saved_node_bounds[node] = tuple((min(box[axis][0] for box in boxes), max(box[axis][1] for box in boxes))
                                        for axis in range(3))

    simd, simd_count = item(rows, 'hkcdSimdTree::Node')
    matches = native_report['candidate_world_coordinates']['independent_matching_bounds']
    assert simd_count == 3 and matches == [
        {'structure': 'hkcdSimdTree::Node', 'node': node, 'field_offset': 0, 'lane': 0, 'low_groups': [0, 2, 4]}
        for node in (1, 2)]
    for node in (1, 2):
        for axis, (lo, hi) in enumerate(zip(min_corner, max_corner)):
            position = simd + 128 * node + 32 * axis
            struct.pack_into('<f', encoded, position, lo)
            struct.pack_into('<f', encoded, position + 16, hi)

    checked = mesh_tree(encoded, {'count': node_count, 'data_offset': aabb}, quantized, faces, grid, exact_grid=True)
    assert checked['parent_box_checks'] == checked['parent_boxes_covering_child']
    assert any(row['mapping'] == 'stored_grid' and row['axes'] == (0, 1, 2)
               and row['primitive_boxes_covering_vertices'] == capacity for row in checked['quantized_bounds_candidates'])
    result = native[:native_start] + bytes(encoded) + native[native_end:]
    assert len(result) == len(native) and result[:native_start] == native[:native_start]
    return bytes(result), node_count
