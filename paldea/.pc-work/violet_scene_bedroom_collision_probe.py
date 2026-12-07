"""Verify the three-section original bedroom collision and enumerate level support."""

from collections import Counter
from hashlib import sha256
import json
from math import hypot
import struct
from time import monotonic

from violet_scene_academy_collision import section_layout
from violet_scene_academy_collision_geometry import (
    ARRAYS, SHAPE_DATA, SHARED_WIDTHS, data_range, decode_items, geometry, partitions,
    positional_tolerance, typed_span,
)
from violet_scene_academy_collision_simd import compare_mixed
from violet_scene_bedroom_owner_probe import Archive, DATA, IMAGE, _Budget, archive_members, bounded, fnv, read_member, source_stamp
from violet_scene_collision_convert import normal
from violet_scene_house_simd_probe import SIMD, simd_bounds


ADMISSION_SHA = 'd9dc0cb962f1c45225acb34a591a8f1fe3a7777e01259419e27f21c64dbf290e'
COLLIDER = 'field_graphic/common_model/a_t01_i01/a_t01_i01_col.trcol'


def upward_faces(faces, vertices, tolerance):
    for ordinal, face in enumerate(faces):
        points = tuple(vertices[index] for index in dict.fromkeys(face))
        if len(points) not in (3, 4):
            continue
        ys = [point[1] for point in points]
        if max(ys) - min(ys) > tolerance:
            continue
        triangles = (points[:3],) if len(points) == 3 else (points[:3], (points[0], points[2], points[3]))
        vectors = [normal(*triangle) for triangle in triangles]
        if all(vector[1] > 0 and vector[1] >= .99 * hypot(*vector) for vector in vectors):
            yield ordinal, round(sum(ys) / len(ys) * 64) / 64, points


def inspect_source(observe=None, *, observe_faces=None):
    raw, _ = bounded(DATA / 'violet-native-bedroom-main-admission-01.json', 512 * 1024)
    if sha256(raw).hexdigest() != ADMISSION_SHA:
        raise ValueError('Expected the accepted original bedroom collision receipt.')
    prior = json.loads(raw)
    row, = [member for member in prior['core_members'] if member['logical_path'] == COLLIDER]
    key = fnv(COLLIDER)
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 18
    if row['decoded_size_declared'] != 23248 or archive_members(IMAGE, stamp[0], {key}, budget)[key] != [row['pack']]:
        raise ValueError('The exact bedroom collider owner or size changed.')
    with IMAGE.open('rb') as stream:
        observed, payload, reason = read_member(Archive(IMAGE, stream, budget), row['pack'], key, 23248)
    if reason or dict(observed, logical_path=COLLIDER) != row:
        raise ValueError('The exact bedroom collider failed its readback.')
    items, _ = decode_items(payload)
    layout = section_layout(payload, items, expected_sections=3)
    count_by_type = Counter()
    for item in items:
        count_by_type[item['type_name']] += item['count']
    counts = tuple(count_by_type[name] for name, _ in ARRAYS)
    parts = partitions(layout, expected_sections=3, expected_counts=counts)
    first, last = data_range(payload)
    data = memoryview(payload)[first:last]
    shape, _ = typed_span(data, items, SHAPE_DATA, 128)
    domain = tuple(zip(*(struct.unpack_from('<3f', shape, offset) for offset in (16, 32))))
    steps = tuple((hi - lo) / ((1 << width) - 1) for (lo, hi), width in zip(domain, SHARED_WIDTHS))
    margins = positional_tolerance(domain, steps)
    simd, simd_count = typed_span(data, items, SIMD, 128)
    boxes, _ = simd_bounds(simd, tuple((lo - pad, hi + pad) for (lo, hi), pad in zip(domain, margins)))
    witnesses = []

    def collect(part, faces, local, shared, local_tolerance, shared_tolerance):
        tolerance = tuple(max(a, b) for a, b in zip(local_tolerance, shared_tolerance))
        evidence = compare_mixed(part, faces, local, shared, boxes, tolerance) if local else None
        planes = tuple(upward_faces(faces, local + shared, tolerance[1]))
        if observe:
            observe(part, planes, tolerance, evidence)
        if observe_faces:
            observe_faces(part, faces, local + shared, planes, tolerance, evidence)
        witnesses.append({'section': part['ordinal'], 'mixed_aabb_evidence': evidence,
                          'upward_plane_candidates_packed_first': dict(sorted(Counter(row[1] for row in planes).items()))})

    result = geometry(data, items, layout, budget, observe=collect, partition=parts, zero_alignment=15)
    if source_stamp(IMAGE) != stamp:
        raise ValueError('The staged source image changed during the check.')
    return {'source': row, 'item_counts': dict(count_by_type), 'simd_nodes': simd_count,
              'section_layout': layout, 'geometry': result, 'witnesses': witnesses, 'native_contact_verified': False}


def main():
    report = inspect_source()
    with (DATA / 'violet-native-bedroom-collider-geometry-01.json').open('x', encoding='utf-8') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({'sections': len(report['geometry']['sections']), 'simd_nodes': report['simd_nodes'],
                      'plane_candidates': [row['upward_plane_candidates_packed_first'] for row in report['witnesses']]}))


if __name__ == '__main__':
    main()
