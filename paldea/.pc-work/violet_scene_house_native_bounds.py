"""Report the encoded house collider bounds without exporting its vertices or faces."""
from collections import Counter
import json
import struct

from violet_scene_collision_convert import data_range, item
from violet_scene_house_collision_stage import NAME
from violet_scene_stage import DATA, LAYER
from violet_scene_station_assets import checked_payloads, receipt
from za_native_scene_delivery import ingredient


def horizontal_faces(vertices, faces):
    groups = {}
    for i, j, k, last in faces:
        a, b, c = (vertices[i], vertices[j], vertices[k])
        if k != last or not a[1] == b[1] == c[1]:
            continue
        # The native Y component of the winding normal distinguishes floor from ceiling.
        normal_y = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2])
        key = a[1] / 512, (normal_y > 0) - (normal_y < 0)
        groups.setdefault(key, []).append((a, b, c, normal_y))
    return [{'y': y, 'normal_sign': sign, 'triangles': len(triangles),
             'area': sum(abs(normal_y) for *_, normal_y in triangles) / (2 * 512 ** 2),
             'triangle_bounds_xz': [[[min(p[axis] for p in face) / 512, max(p[axis] for p in face) / 512]
                                     for axis in (0, 2)] for *face, _ in triangles]}
            for (y, sign), triangles in sorted(groups.items())]


def main():
    fixture = [(0, 0, 0), (0, 0, 512), (512, 0, 0)]
    assert horizontal_faces(fixture, [(0, 1, 2, 2)])[0] == {
        'y': 0.0, 'normal_sign': 1, 'triangles': 1, 'area': .5,
        'triangle_bounds_xz': [[[0.0, 1.0], [0.0, 1.0]]]}
    root = ingredient(NAME)
    report = receipt(root / 'receipt.json')
    (_, payload), = checked_payloads(root, report['files'], LAYER)
    if report['kind'] != 'violet_house_native_collision':
        raise ValueError('Expected the staged House collider')
    rows = receipt(DATA / 'violet-collision-item-types-01.json')['za_native']['resolved_item_records']
    section, sections = item(rows, 'hknpMeshShape::GeometrySection')
    primitive, count = item(rows, 'hknpMeshShape::GeometrySection::Primitive')
    start, end = data_range(payload)
    data = memoryview(payload)[start:end]
    origin = struct.unpack_from('<3i', data, section + 16)
    faces = list(struct.iter_unpack('<4B', data[primitive:primitive + 4 * count]))
    vertices = {}
    for index in {idx for face in faces for idx in face}:
        stored = struct.unpack_from('<3H', data, primitive + 4 * count + 6 * index)
        vertices[index] = tuple(value + base for value, base in zip(stored, origin))
    if sections != 1 or count != 40 or len(vertices) != 42:
        raise ValueError('Unexpected House collider index extent')
    bounds = [[min(col) / 512, max(col) / 512] for col in zip(*vertices.values())]
    planes = [Counter() for _ in range(3)]
    for face in faces:
        for axis, values in enumerate(zip(*(vertices[index] for index in face))):
            if min(values) == max(values):
                planes[axis][values[0] / 512] += 1
    print(json.dumps({'native_local_bounds_xyz': bounds, 'axis_aligned_planes': [dict(row) for row in planes],
                      'horizontal_face_groups': horizontal_faces(vertices, faces),
                      'primitive_count': count, 'vertex_count': len(vertices),
                      'world_pose_or_contact_verified': False}), flush=True)


if __name__ == '__main__':
    main()
