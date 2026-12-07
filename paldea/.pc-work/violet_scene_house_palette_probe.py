"""Test one owned legacy collider's shared-palette index map and bounds."""
from hashlib import sha256
from itertools import permutations
import json
from math import isfinite
from pathlib import Path
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_house_geometry_probe import (
    Archive, COLLIDER_LIMIT, COLLISION, COUNT_LIMIT, DATA, LEGACY_SECTION, PRIMITIVE,
    _Budget, archive_members, asset_path, data_range, decode_items, fnv, following,
    read_member, receipt, source_stamp,
)


SHAPE = 'hknpCompressedMeshShape'
SHAPE_DATA = 'hknpCompressedMeshShapeData'
WIDTHS = ((21, 21, 22), (21, 22, 21), (22, 21, 21))
AXES = tuple(permutations(range(3)))
MAX_WORLD_MAGNITUDE = 100_000


def typed_span(data, items, name, width=None, *, zero_alignment=0):
    rows = [row for row in items if row['type_name'] == name]
    if len(rows) != 1:
        raise ValueError('house_palette_typed_item_not_unique')
    row = rows[0]
    offset, count = row['data_offset'], row['count']
    end = following(row, items, len(data))
    if not 0 <= offset < end <= len(data) or not 0 < count <= COUNT_LIMIT:
        raise ValueError('house_palette_typed_item_span_refused')
    if width is not None:
        payload_end = offset + count * width
        if not 0 <= end - payload_end <= zero_alignment or any(data[payload_end:end]):
            raise ValueError(f'Typed array extent refused for {name}: {end - offset} bytes, {count} × {width}.')
        end = payload_end
    return data[offset:end], count


def cardinality(faces):
    counts = [len(set(face)) for face in faces]
    triangles, quads = counts.count(3), counts.count(4)
    degenerate = len(faces) - triangles - quads
    return {'triangle_index_records': triangles, 'quadrilateral_index_records': quads,
            'degenerate_index_records': degenerate,
            'triangles_with_repeated_final_index': sum(len(set(face[:3])) == 3 and face[2] == face[3]
                                                       for face in faces),
            'triangle_count_after_quad_split_if_geometrically_valid': None if degenerate else triangles + 2 * quads}


def encloses(low, high, section_low, section_high):
    return all(isfinite(lo) and isfinite(hi) and -MAX_WORLD_MAGNITUDE < lo < hi < MAX_WORLD_MAGNITUDE
               and lo <= section_lo <= section_hi <= hi
               for lo, hi, section_lo, section_hi in zip(low, high, section_low, section_high))


def domain_candidates(data, items, section, section_low, section_high):
    for name in (SHAPE, SHAPE_DATA):
        span, count = typed_span(data, items, name)
        if count != 1 or not 24 <= len(span) <= 256 or len(span) % 4:
            raise ValueError('house_palette_shape_domain_extent_refused')
        values = tuple(value for (value,) in struct.iter_unpack('<f', span))
        for stride in (3, 4):
            for first in range(len(values) - stride - 2):
                low, high = values[first:first + 3], values[first + stride:first + stride + 3]
                if encloses(low, high, section_low, section_high):
                    yield {'mode': 'normalized_global_bounds', 'item': name,
                           'origin_offset': first * 4, 'scale_offset': (first + stride) * 4}, low, tuple(
                               hi - lo for lo, hi in zip(low, high))

    # The prior single-section codec used six floats at section +48. Also test
    # the corresponding four-lane pairing, keeping both as hypotheses here.
    for second in (60, 64):
        for origin_at, step_at in ((48, second), (second, 48)):
            origin = struct.unpack_from('<3f', section, origin_at)
            steps = struct.unpack_from('<3f', section, step_at)
            if all(isfinite(x) and 0 < x for x in steps) and all(map(isfinite, origin)):
                yield {'mode': 'section_min_step', 'item': LEGACY_SECTION,
                       'origin_offset': origin_at, 'scale_offset': step_at}, origin, steps


def unpack_fields(words, widths):
    masks = tuple((1 << width) - 1 for width in widths)
    shifts = (0, widths[0], widths[0] + widths[1])
    return tuple(tuple((word >> shift) & mask for word in words) for shift, mask in zip(shifts, masks)), masks


def compare_bounds(words, domains, section_low, section_high):
    matches, coordinate_witnesses, best = [], set(), {}
    for widths in WIDTHS:
        fields, masks = unpack_fields(words, widths)
        ranges = tuple((min(field), max(field)) for field in fields)
        for axes in AXES:
            for domain, origin, scale in domains:
                mode = domain['mode']
                steps = tuple(size / masks[axis] for size, axis in zip(scale, axes)) if (
                    mode == 'normalized_global_bounds') else scale
                if mode == 'section_min_step' and not encloses(
                        origin, tuple(base + step * masks[axis] for base, step, axis in zip(origin, steps, axes)),
                        section_low, section_high):
                    continue
                errors = [max(abs(base + step * ranges[axis][0] - lo), abs(base + step * ranges[axis][1] - hi))
                          for axis, base, step, lo, hi in zip(axes, origin, steps, section_low, section_high)]
                # Two packed steps plus one float32 relative rounding bound.
                tolerances = [2 * step + max(abs(lo), abs(hi)) * 2 ** -23
                              for step, lo, hi in zip(steps, section_low, section_high)]
                ratio = max(error / tolerance for error, tolerance in zip(errors, tolerances))
                evidence = dict(domain, widths=widths, packed_fields_in_section_order=axes,
                                aabb_absolute_residuals=errors, maximum_tolerance_ratio=ratio)
                if mode not in best or ratio < best[mode]['maximum_tolerance_ratio']:
                    best[mode] = evidence
                if ratio > 1:
                    continue
                matches.append(evidence)
                witness = sha256()
                for vertex in zip(*(fields[axis] for axis in axes)):
                    witness.update(struct.pack('<3d', *(base + step * code for base, step, code in zip(origin, steps, vertex))))
                coordinate_witnesses.add(witness.digest())
    return {'domain_candidate_count': len(domains), 'matching_aabb_layout_count': len(matches),
            'distinct_matching_coordinate_witness_count': len(coordinate_witnesses),
            'matching_layout_sample': sorted(matches, key=lambda row: row['maximum_tolerance_ratio'])[:24],
            'best_hypothesis_by_mode': best}


def read_mapped_palette(data, items, prior):
    section, section_count = typed_span(data, items, LEGACY_SECTION, 96)
    face_data, face_count = typed_span(data, items, PRIMITIVE, 4)
    index_data, index_count = typed_span(data, items, 'hkUint16', 2)
    palette_data, palette_count = typed_span(data, items, 'unsigned long long', 8)
    faces = tuple(struct.iter_unpack('<4B', face_data))
    index_map = tuple(value for (value,) in struct.iter_unpack('<H', index_data))
    referenced_local = {index for face in faces for index in face}
    section_low, section_high = struct.unpack_from('<3f', section, 16), struct.unpack_from('<3f', section, 32)
    section_extents = [hi - lo for lo, hi in zip(section_low, section_high)]
    if (section_count != 1 or face_count != prior['typed_face_records']
            or len(referenced_local) != prior['distinct_primitive_index_bytes']
            or max(referenced_local) != prior['highest_primitive_index_byte']
            or section_extents != prior['declared_local_aabb_extents']
            or not all(isfinite(size) and size > 0 for size in section_extents)):
        raise ValueError('house_palette_prior_geometry_evidence_changed')
    if max(referenced_local) >= index_count or max(index_map) >= palette_count:
        raise ValueError('house_palette_index_map_range_refused')
    mapped = tuple(tuple(index_map[index] for index in face) for face in faces)
    palette = tuple(word for (word,) in struct.iter_unpack('<Q', palette_data))
    return section, faces, index_map, mapped, palette


def inspect_palette(data, items, prior):
    section, faces, index_map, mapped, palette = read_mapped_palette(data, items, prior)
    referenced_palette = sorted({index for face in mapped for index in face})
    words = tuple(palette[index] for index in referenced_palette)
    section_low, section_high = struct.unpack_from('<3f', section, 16), struct.unpack_from('<3f', section, 32)
    domains = tuple(domain_candidates(data, items, section, section_low, section_high))
    return dict(compare_bounds(words, domains, section_low, section_high),
                typed_face_records=len(faces), candidate_index_map_records=len(index_map), packed_palette_records=len(palette),
                unique_referenced_palette_indexes=referenced_palette, unique_referenced_palette_count=len(referenced_palette),
                distinct_referenced_packed_word_count=len(set(words)),
                index_map_identity=all(i == value for i, value in enumerate(index_map)),
                all_index_entries_in_palette=True, local_index_cardinality=cardinality(faces),
                remapped_index_cardinality=cardinality(mapped),
                stored_section_aabb_extents=prior['declared_local_aabb_extents'],
                stored_section_aabb_data_offsets=[16, 32], packed_axis_order_relative_to='stored_section_aabb',
                vertex_positions_verified=False, native_collision_or_conversion_verified=False)


def inspect_verified_house(inspect, required_sha=None):
    prior = receipt(DATA / 'violet-house-a02-geometry-proof-01.json')
    dependency = receipt(DATA / 'violet-house-a02-dependency-proof-01.json')
    path = asset_path(dependency['typed_component_paths'][COLLISION])
    row, = [item for item in dependency['decoded_members'] if item['logical_path'] == path]
    key = fnv(path)
    expected_sha = prior['collider_sha256']
    if (not prior['source_unchanged'] or not dependency['source_unchanged'] or prior['collision_path'] != path
            or dependency['collision']['sdk_tokens'] != ['20210100']
            or (required_sha is not None and required_sha != expected_sha)
            or expected_sha != row['decoded_sha256'] or row['member_hash'] != f'{key:016x}'):
        raise ValueError('house_palette_exact_member_receipt_changed')
    source = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    stamp = source_stamp(source)
    budget = _Budget()
    budget.deadline = monotonic() + 12
    if archive_members(source, stamp[0], {key}, budget)[key] != [row['pack']]:
        raise ValueError('house_palette_exact_owner_changed')
    with source.open('rb') as stream:
        entry, payload, error = read_member(Archive(source, stream, budget), row['pack'], key, COLLIDER_LIMIT)
    if error or entry['decoded_sha256'] != expected_sha or sha256(payload).hexdigest() != expected_sha:
        raise ValueError('house_palette_collider_digest_changed')
    items, coverage = decode_items(payload)
    if items != prior['typed_item_inventory'] or coverage != dependency['collision']['tna_coverage']:
        raise ValueError('house_palette_type_item_evidence_changed')
    start, end = data_range(payload)
    budget.check()
    result = inspect(memoryview(payload)[start:end], items, prior)
    budget.check()
    if source_stamp(source) != stamp:
        raise ValueError('house_palette_source_changed')
    result.update(collision_path=path, collider_sha256=expected_sha, member_hash=row['member_hash'], owner=row['pack'],
                  source_unchanged=True)
    return result


def main():
    result = inspect_verified_house(inspect_palette)
    with (DATA / 'violet-house-a02-palette-proof-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({key: result[key] for key in ('typed_face_records', 'unique_referenced_palette_count',
                      'remapped_index_cardinality', 'matching_aabb_layout_count', 'vertex_positions_verified')}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
        code = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,80}', str(error)) else None
        print(json.dumps({'house_palette_probe_failed': type(error).__name__, 'reason': code}), flush=True)
        raise SystemExit(1) from None
