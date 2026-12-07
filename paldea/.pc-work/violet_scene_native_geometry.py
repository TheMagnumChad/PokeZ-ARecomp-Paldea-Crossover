"""Evaluate native packed vertex layouts using the exact mesh topology."""
import json
from itertools import permutations
from math import floor, isfinite
import struct
import sys

from violet_scene_collision_tags import DATA, NATIVE, children, chunk, staged_collision


def planar(points, faces):
    count = 0
    for i, j, k, last in faces:
        if len({i, j, k, last}) != 4:
            continue
        a, b, c, d = (points[n] for n in (i, j, k, last))
        u, v, w = (tuple(p - q for p, q in zip(point, a)) for point in (b, c, d))
        normal = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        norm = sum(abs(part) for part in normal)
        if norm and abs(sum(x * y for x, y in zip(normal, w))) <= 3 * norm:
            count += 1
    return count


def mesh_tree(data, item, points, faces, stored_grid=None, *, exact_grid=False):
    node_count = item['count']
    assert 1 <= node_count <= 256
    start = item['data_offset']
    blob = data[start:start + 28 * node_count]
    assert len(blob) == 28 * node_count
    nodes = [blob[index:index + 28] for index in range(0, len(blob), 28)]
    active_slots = []
    unused_codes = []
    for node_index, node in enumerate(nodes):
        children = []
        for slot in range(4):
            bounds = tuple((node[8 * axis + slot], node[8 * axis + 4 + slot]) for axis in range(3))
            if all(low <= high for low, high in bounds):
                children.append((node[24 + slot], bounds))
            elif bounds != ((255, 0), (255, 0), (255, 0)):
                raise ValueError('Unexpected unused Aabb8 child encoding')
            elif node[24 + slot]:
                unused_codes.append({'node': node_index, 'slot': slot, 'code': node[24 + slot]})
        if not children:
            raise ValueError('Empty Aabb8 node')
        active_slots.append(children)

    leaves = {}
    parent_boxes_cover_child = []
    internal_nodes = []

    def walk(at, stop):
        slots = active_slots[at]
        if stop == at + 1:
            for index, bounds in slots:
                if index in leaves or not 0 <= index < len(faces):
                    raise ValueError('Duplicate or out-of-range Aabb8 primitive')
                leaves[index] = bounds
            return
        indexes = [index for index, _ in slots]
        if indexes != sorted(set(indexes)) or indexes[0] != at + 1 or indexes[-1] >= stop:
            raise ValueError('Aabb8 internal nodes do not cover contiguous preorder subtrees')
        internal_nodes.append(at)
        for (index, bounds), limit in zip(slots, indexes[1:] + [stop]):
            parent_boxes_cover_child.extend(all(a <= low <= high <= b for (a, b), (low, high) in zip(bounds, box))
                                            for _, box in active_slots[index])
            walk(index, limit)

    walk(0, node_count)
    if len(leaves) != len(faces):
        raise ValueError('Aabb8 tree does not cover all source primitives')
    minimum = tuple(map(min, zip(*points)))
    maximum = tuple(map(max, zip(*points)))
    candidates = {
        'upper_byte': [tuple(value / 256 for value in point) for point in points],
        'upper_byte_biased': [tuple(((value + 32768) & 65535) / 256 for value in point) for point in points],
        'section_extent': [tuple(255 * (value - low) / max(1, high - low)
                                 for value, low, high in zip(point, minimum, maximum)) for point in points],
    }
    if stored_grid is not None:
        candidates['stored_grid'] = stored_grid
    counts = []
    for name, vertices in candidates.items():
        tolerance = 0 if name == 'stored_grid' and exact_grid else 1
        for axes in permutations(range(3)):
            covered = sum(all(low - tolerance <= vertices[index][axis] <= high + tolerance
                              for index in faces[face] for axis, (low, high) in zip(axes, box))
                          for face, box in leaves.items())
            counts.append({'mapping': name, 'axes': axes, 'primitive_boxes_covering_vertices': covered})
    fits = []
    for axis in range(3):
        observations = []
        for face, box in leaves.items():
            coordinates = [points[index][axis] for index in faces[face]]
            observations += [(min(coordinates), box[axis][0] + .5), (max(coordinates), box[axis][1] - .5)]
        x_mean = sum(x for x, _ in observations) / len(observations)
        y_mean = sum(y for _, y in observations) / len(observations)
        xx = sum((x - x_mean) ** 2 for x, _ in observations)
        if xx:
            slope = sum((x - x_mean) * (y - y_mean) for x, y in observations) / xx
            shift = y_mean - slope * x_mean
            fits.append({'axis': axis, 'slope': slope, 'shift': shift,
                         'max_grid_residual': max(abs(slope * x + shift - y) for x, y in observations)})
    return {'node_count': node_count, 'node_width': 28, 'indexed_primitives': len(leaves),
            'preorder_graph_verified': True,
            'parent_box_checks': len(parent_boxes_cover_child),
            'parent_boxes_covering_child': sum(parent_boxes_cover_child),
            'internal_node_indices': internal_nodes, 'nonzero_codes_in_unused_bounds_slots': unused_codes,
            'bounds_consistent_child_codes': [[index for index, _ in row] for row in active_slots],
            'quantized_bounds_candidates': counts, 'per_axis_affine_fits': fits}


def main():
    assert planar(((0, 0, 0), (8, 0, 0), (8, 8, 0), (0, 8, 0)), ((0, 1, 2, 3),)) == 1
    _, row, file = staged_collision(NATIVE)
    prior = json.loads((DATA / 'violet-collision-native-codec-facts-01.json').read_text(encoding='utf-8'))['za_native']
    if row['sha256'] != prior['sha256']:
        raise ValueError('Staged native collision does not match the item audit')
    _, end = chunk(file, 0, len(file))
    start, stop = next((at, limit) for info, at, limit in children(file, 8, end) if info['tag'] == 'DATA')
    contents = memoryview(file)[start:stop]
    items = prior['resolved_item_records']
    primitives, = [item for item in items if item['type_name'] == 'hknpMeshShape::GeometrySection::Primitive']
    arrays = sorted((item for item in items if item['type_name'] == 'hkUint8'), key=lambda entry: -entry['count'])
    assert len(arrays) == 2
    faces = tuple(struct.iter_unpack('<BBBB', contents[primitives['data_offset']:
                                                       primitives['data_offset'] + 4 * primitives['count']]))
    count = 1 + max(max(face) for face in faces)
    assert len({index for face in faces for index in face}) == count
    blob = contents[arrays[0]['data_offset']:arrays[0]['data_offset'] + arrays[0]['count']]
    assert len(blob) == 2 + 6 * count
    results = []
    for offset in (0, 2):
        for kind in ('H', 'h'):
            values = struct.unpack_from(f'<{3 * count}{kind}', blob, offset)
            for order in ('interleaved', 'planar'):
                points = (tuple(zip(values[0::3], values[1::3], values[2::3])) if order == 'interleaved'
                          else tuple(zip(values[:count], values[count:2 * count], values[2 * count:])))
                results.append({'offset': offset, 'signed': kind == 'h', 'order': order,
                                'near_planar_quads': planar(points, faces), 'unique_vertices': len(set(points))})
    report = {'sha256': row['sha256'], 'reference_vertex_indices': count,
              'byte_array_widths': [entry['count'] for entry in arrays],
              'first_two_bytes_encode_vertex_count': struct.unpack_from('<H', blob, 0)[0] == count,
              'last_two_are_zero': blob[-2:].tolist() == [0, 0],
              'four_index_face_count': sum(len(set(face)) == 4 for face in faces),
              'candidate_layouts': results, 'native_collision_generation_verified': False}
    filename = 'violet-native-vertex-layout-01.json'
    if sys.argv[1:] in (['--tree-layout'], ['--sections'], ['--section-tail'], ['--world-coordinates'], ['--quantization']):
        fixture = memoryview(bytes((0, 0, 255, 255, 1, 1, 0, 0)) * 3 + bytes((0, 1, 0, 0)))
        test = mesh_tree(fixture, {'count': 1, 'data_offset': 0}, ((0, 0, 0), (1, 0, 0), (0, 1, 0)),
                         ((0, 1, 2, 2), (1, 0, 2, 2)))
        assert test['preorder_graph_verified'] and test['indexed_primitives'] == 2
        item, = [entry for entry in items if entry['type_name'] == 'hknpAabb8TreeNode']
        assert primitives['data_offset'] - item['data_offset'] == 28 * item['count']
        values = struct.unpack_from(f'<{3 * count}H', blob)
        points = tuple(zip(values[0::3], values[1::3], values[2::3]))
        report['tree'] = mesh_tree(contents, item, points, faces)
        filename = 'violet-native-collision-tree-layout-01.json'
    if sys.argv[1:] in (['--sections'], ['--section-tail'], ['--world-coordinates'], ['--quantization']):
        section, = [entry for entry in items if entry['type_name'] == 'hknpMeshShape::GeometrySection']
        assert item['data_offset'] - section['data_offset'] == 48
        slots = list(struct.iter_unpack('<I', contents[section['data_offset']:item['data_offset']]))
        expected_item_types = {index: entry['type_name'] for index, entry in enumerate(items, 1)
                               if entry['type_name'] in ('hknpAabb8TreeNode', 'hkUint8', primitives['type_name'])}
        report['section_item_candidates'] = [{'section_offset': index * 4, 'item': value,
                                               'type_name': expected_item_types[value]}
                                              for index, (value,) in enumerate(slots) if value in expected_item_types]
        short = contents[arrays[1]['data_offset']:arrays[1]['data_offset'] + arrays[1]['count']]
        report['two_bit_value_sets_by_face_shape'] = {
            kind: sorted({(short[index // 4] >> (2 * (index % 4))) & 3 for index, row in enumerate(faces)
                          if (len(set(row)) == 4) == is_quad})
            for kind, is_quad in (('quadrilaterals', True), ('triangles', False))}
        filename = 'violet-native-collision-section-fields-01.json'
    if sys.argv[1:] in (['--section-tail'], ['--world-coordinates'], ['--quantization']):
        leaf_mask = sum(1 << n for n in range(item['count']) if n not in report['tree']['internal_node_indices'])
        internal_mask = ((1 << item['count']) - 1) ^ leaf_mask
        numeric_tail = []
        for offset in range(16, 48, 4):
            location = section['data_offset'] + offset
            word = struct.unpack_from('<I', contents, location)[0]
            value = struct.unpack_from('<f', contents, location)[0]
            numeric_tail.append({'section_offset': offset, 'small_unsigned': word if word <= 65535 else None,
                                 'plausible_finite_float': value if isfinite(value) and 1e-12 < abs(value) < 1e7 else None,
                                 'matches_internal_mask': word == internal_mask, 'matches_leaf_mask': word == leaf_mask})
        report['untyped_section_tail'] = numeric_tail
        report['input_u16_ranges'] = [{'min': min(axis), 'max': max(axis)} for axis in zip(*points)]
        filename = 'violet-native-collision-section-tail-01.json'
    if sys.argv[1:] in (['--world-coordinates'], ['--quantization']):
        section_origin = struct.unpack_from('<3i', contents, section['data_offset'] + 16)
        candidates = []
        decoded = [tuple((value + origin) / 512 for value, origin in zip(point, section_origin)) for point in points]
        lower = tuple(map(min, zip(*decoded)))
        upper = tuple(map(max, zip(*decoded)))

        def close(a, b):
            return all(isfinite(x) and abs(x - y) <= 2 / 512 for x, y in zip(a, b))

        shape, = [row for row in items if row['type_name'] == 'hknpMeshShape']
        shape_next = min(row['data_offset'] for row in items if row['data_offset'] > shape['data_offset'])
        root = struct.unpack_from(f'<{(shape_next - shape["data_offset"]) // 4}f', contents, shape['data_offset'])
        for offset in range(len(root) - 5):
            for stride in (3, 4):
                if offset + stride + 3 <= len(root) and close(root[offset:offset + 3], lower) and close(
                        root[offset + stride:offset + stride + 3], upper):
                    candidates.append({'structure': 'hknpMeshShape', 'field_offset': offset * 4, 'vector_lanes': stride})

        tree, = [row for row in items if row['type_name'] == 'hkcdSimdTree::Node']
        if section['data_offset'] - tree['data_offset'] != 128 * tree['count']:
            raise ValueError('SIMD tree does not occupy the expected bounded range')
        for node in range(tree['count']):
            fields = struct.unpack_from('<32f', contents, tree['data_offset'] + 128 * node)
            for offset in (0, 4, 8):
                for lows, highs in (((0, 2, 4), (1, 3, 5)), ((0, 1, 2), (3, 4, 5))):
                    for lane in range(4):
                        lo = [fields[offset + lane + 4 * group] for group in lows]
                        hi = [fields[offset + lane + 4 * group] for group in highs]
                        if close(lo, lower) and close(hi, upper):
                            candidates.append({'structure': 'hkcdSimdTree::Node', 'node': node,
                                               'field_offset': offset * 4, 'lane': lane, 'low_groups': lows})
        report['candidate_world_coordinates'] = {'section_origin_ints': section_origin, 'units_per_world_unit': 512,
                                                 'independent_matching_bounds': candidates}
        filename = 'violet-native-collision-world-coordinates-01.json'
    if sys.argv[1:] == ['--quantization']:
        steps = struct.unpack_from('<3f', contents, section['data_offset'] + 28)
        tree_origin = struct.unpack_from('<3h', contents, section['data_offset'] + 40)
        assert all(isfinite(step) and step > 0 for step in steps)
        grid = [tuple(value / step - origin for value, step, origin in zip(point, steps, tree_origin))
                for point in decoded]
        report['tree'] = mesh_tree(contents, item, points, faces, grid)
        report['stored_grid_candidate'] = {'tree_origin': tree_origin,
                                            'matches_floor_minus_one': tuple(floor(value / step) - 1
                                                                             for value, step in zip(lower, steps))
                                            == tree_origin}
        filename = 'violet-native-collision-quantization-01.json'
    with (DATA / filename).open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'reference_vertex_indices': count,
                      'four_index_face_count': report['four_index_face_count'],
                      'best_near_planar_count': max(entry['near_planar_quads'] for entry in results),
                      'tree_graph_verified': report.get('tree', {}).get('preorder_graph_verified', False),
                      'first_two_bytes_encode_vertex_count': report['first_two_bytes_encode_vertex_count']}),
          flush=True)


if __name__ == '__main__':
    main()
