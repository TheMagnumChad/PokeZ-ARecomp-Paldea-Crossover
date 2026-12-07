"""Test the exact Academy collider's section partitions and prior vertex codecs."""

from collections import Counter
import json
from math import hypot, isfinite
from pathlib import Path
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_academy_collision import COLLIDER, DIGEST, section_layout
from violet_scene_compose import _Budget
from violet_scene_dependencies import Archive, DATA, archive_members, fnv
from violet_scene_house_geometry_probe import LEGACY_SECTION, PRIMITIVE, data_range, decode_items
from violet_scene_house_palette_probe import SHAPE_DATA, cardinality, typed_span
from violet_scene_house_simd_probe import aabb, face_witnesses
from violet_scene_legacy_geometry import vertex
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from violet_scene_station_assets import receipt


TOTALS = (10, 2612, 1232, 254)
RUN = 'hkcdDefaultStaticMeshTree::PrimitiveDataRun'
OUTER_TREE = 'hkcdCompressedAabbCodecs::Aabb5BytesCodec'
SECTION_TREE = 'hkcdCompressedAabbCodecs::Aabb4BytesCodec'
ARRAYS = (('unsigned int', 'I'), ('hkUint16', 'H'), (PRIMITIVE, '4B'), (RUN, 'I'), ('unsigned long long', 'Q'))
LOCAL_WIDTHS, SHARED_WIDTHS = (11, 11, 10), (21, 21, 22)


def partitions(layout, *, expected_sections=16, expected_counts=(*TOTALS, 2389)):
    rows = layout['sections']
    if layout['section_stride_bytes'] != 96 or layout['section_count'] != len(rows) or len(rows) != expected_sections:
        raise ValueError('academy_geometry_section_layout_changed')
    items = layout['items']
    counts = Counter()
    for item in items:
        counts[item['type_name']] += item['count']
    outer_count = 2 * expected_sections - 1
    if tuple(counts[name] for name, _ in ARRAYS) != expected_counts or counts[OUTER_TREE] != outer_count:
        raise ValueError('academy_geometry_typed_counts_changed')
    trees = sorted((row for row in items if row['type_name'] == SECTION_TREE), key=lambda row: row['data_offset'])
    tails = [row['bounded_numeric_tail'] for row in rows]
    starts = [tuple(tail[6:10]) for tail in tails]
    ends = starts[1:] + [expected_counts[:4]]
    if starts[0] != (0, 0, 0, 0) or len(trees) != len(rows) or len({tail[11] for tail in tails}) != len(rows):
        raise ValueError('academy_geometry_partition_origin_or_tree_count')
    result = []
    for ordinal, (row, tail, start, end, tree) in enumerate(zip(rows, tails, starts, ends, trees)):
        sizes = tuple(b - a for a, b in zip(start, end))
        packed, shared, primitives, runs = sizes
        count_bytes = tuple(tail[10].to_bytes(4, 'little'))
        if (row['ordinal'] != ordinal or min(shared, primitives, runs) <= 0 or packed < 0
                or packed + shared > 256 or count_bytes != (packed, primitives, runs, 0)
                or not 0 <= tail[11] < outer_count or tree['count'] != 2 * primitives - 1):
            raise ValueError('academy_geometry_section_partition_changed')
        result.append({'ordinal': ordinal, 'starts': start, 'counts': sizes,
                       'section_tree_records': tree['count'], 'outer_tree_row_candidate': tail[11]})
    return result


def positional_tolerance(domain, steps):
    return tuple(2 * step + max(abs(low), abs(high), 1.0) * 2 ** -22
                 for (low, high), step in zip(domain, steps))


def within(points, bounds, tolerance):
    return all(low - margin <= value <= high + margin
               for point in points for value, (low, high), margin in zip(point, bounds, tolerance))


def section_evidence(faces, local, shared, bounds, local_tolerance, shared_tolerance):
    result = {}
    for mode, vertices in (('packed_first', local + shared), ('shared_first', shared + local)):
        refs = {index for face in faces for index in face}
        boundary = len(local) if mode == 'packed_first' else len(shared)
        if not refs or any(index >= len(vertices) for index in refs):
            result[mode] = {'index_range_valid': False, 'max_index': max(refs, default=None)}
            continue
        points = tuple(vertices[index] for index in refs)
        actual = aabb(points)
        tolerance = tuple(max(a, b) for a, b in zip(local_tolerance, shared_tolerance))
        endpoint_errors = tuple(max(abs(a - low), abs(b - high))
                                for (a, b), (low, high) in zip(actual, bounds))
        faces_as_points = [tuple(vertices[index] for index in dict.fromkeys(face)) for face in faces]
        result[mode] = dict(face_witnesses(faces_as_points, hypot(*tolerance)), index_range_valid=True,
                            distinct_referenced_slots=len(refs),
                            referenced_packed_slots=sum((index < boundary) == (mode == 'packed_first') for index in refs),
                            points_within_section_aabb=within(points, bounds, tolerance), section_bounds_xyz=actual,
                            section_aabb_endpoint_errors_xyz=endpoint_errors,
                            section_aabb_endpoints_match=all(err <= limit for err, limit in zip(endpoint_errors, tolerance)))
    return result


def geometry(data, items, layout, budget, *, observe=None, partition=None, zero_alignment=0):
    if partition is None:
        partition = partitions(layout)
    arrays = [tuple(struct.iter_unpack('<' + fmt, typed_span(data, items, name, struct.calcsize('<' + fmt),
                                                           zero_alignment=zero_alignment)[0]))
              for name, fmt in ARRAYS]
    packed, shared_refs, faces, _, palette = arrays
    shape, shape_count = typed_span(data, items, SHAPE_DATA, 128)
    if shape_count != 1:
        raise ValueError('academy_geometry_shape_data_not_unique')
    low, high = (struct.unpack_from('<3f', shape, offset) for offset in (16, 32))
    domain = tuple(zip(low, high))
    if not all(isfinite(a) and isfinite(b) and -1e5 < a < b < 1e5 for a, b in domain):
        raise ValueError('academy_geometry_global_domain_invalid')
    globally_normalized_steps = tuple((b - a) / ((1 << width) - 1) for (a, b), width in zip(domain, SHARED_WIDTHS))
    shared_tolerance = positional_tolerance(domain, globally_normalized_steps)
    shared_vertices = tuple(vertex(word, SHARED_WIDTHS, low, globally_normalized_steps) for (word,) in palette)
    details = []
    for part, row in zip(partition, layout['sections']):
        budget.check()
        p, s, f, _ = part['starts']
        pl, sl, fl, _ = part['counts']
        bounds = tuple(zip(row['candidate_local_low'], row['candidate_local_high']))
        if not within((row['candidate_local_low'], row['candidate_local_high']), domain, shared_tolerance):
            raise ValueError('academy_geometry_section_outside_global_domain')
        ref_indexes = tuple(index for (index,) in shared_refs[s:s + sl])
        shared_valid = all(index < len(shared_vertices) for index in ref_indexes)
        part.update(shared_references_in_range=shared_valid, unique_shared_palette_references=len(set(ref_indexes)),
                    stored_section_bounds_xyz=bounds, primitive_cardinality=cardinality(faces[f:f + fl]), variants={})
        details.append(part)
        if not shared_valid:
            continue
        origin, steps = (0, 0, 0), (0, 0, 0)
        if pl:
            coeff = struct.unpack('<6f', struct.pack('<6I', *row['bounded_numeric_tail'][:6]))
            origin, steps = coeff[:3], coeff[3:]
            if not all(isfinite(value) and abs(value) < 1e5 for value in origin) or not all(
                    isfinite(step) and 0 <= step < 1 for step in steps):
                raise ValueError('academy_geometry_local_codec_invalid')
        local = tuple(vertex(word, LOCAL_WIDTHS, origin, steps) for (word,) in packed[p:p + pl])
        shared = tuple(shared_vertices[index] for index in ref_indexes)
        section_faces = faces[f:f + fl]
        local_tolerance = positional_tolerance(bounds, steps)
        part['variants'] = section_evidence(section_faces, local, shared, bounds, local_tolerance, shared_tolerance)
        if observe is not None:
            observe(part, section_faces, local, shared, local_tolerance, shared_tolerance)
    summary = {}
    for mode in ('packed_first', 'shared_first'):
        evidence = [row['variants'].get(mode, {}) for row in details]
        summary[mode] = {key: sum(bool(row.get(key)) for row in evidence) for key in (
            'index_range_valid', 'points_within_section_aabb', 'section_aabb_endpoints_match')}
        summary[mode]['mixed_sections_with_referenced_packed_slots'] = sum(bool(row.get('referenced_packed_slots')) for row in evidence)
        summary[mode]['nondegenerate_faces'] = sum(row.get('nondegenerate_faces', 0) for row in evidence)
    return {'global_shape_data_bounds_xyz': domain, 'local_packed_widths_xyz': LOCAL_WIDTHS,
            'shared_packed_widths_xyz': SHARED_WIDTHS, 'section_partitions_verified': True,
            'stored_section_tree_record_counts_match_primitive_partitions': True, 'sections': details,
            'variants': summary, 'native_contact_verified': False}


def read_exact_geometry(inspect=geometry):
    prior = receipt(DATA / 'violet-academy-lobby-collision-sections-01.json')
    layout = prior['section_layout']
    partitions(layout)
    row = prior['source']
    key = fnv(COLLIDER)
    if (row['logical_path'] != COLLIDER or row['member_hash'] != f'{key:016x}' or row['decoded_sha256'] != DIGEST
            or row['decoded_size_declared'] != 108432 or prior['tagged_layout']['sdk_tokens'] != ['20210100']):
        raise ValueError('academy_geometry_source_receipt_changed')
    image = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    before = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 12
    pack = row['pack']
    if archive_members(image, before[0], {key}, budget)[key] != [pack]:
        raise ValueError('academy_geometry_exact_owner_changed')
    with image.open('rb') as stream:
        observed, payload, reason = read_member(Archive(image, stream, budget), pack, key, 108432)
    if reason or dict(observed, logical_path=COLLIDER) != row:
        raise ValueError('academy_geometry_exact_member_changed')
    items, coverage = decode_items(payload)
    if coverage != prior['type_decoder'] or json.loads(json.dumps(section_layout(payload, items))) != layout:
        raise ValueError('academy_geometry_prior_sections_changed')
    begin, end = data_range(payload)
    result = inspect(memoryview(payload)[begin:end], items, layout, budget)
    if before != source_stamp(image):
        raise ValueError('academy_geometry_source_changed')
    result.update(source=row, source_unchanged=True)
    return result


def main():
    result = read_exact_geometry()
    with (DATA / 'violet-academy-lobby-collision-geometry-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({'sections': len(result['sections']), 'variants': result['variants'], 'native_contact_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, ValueError, TypeError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'academy_geometry_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
