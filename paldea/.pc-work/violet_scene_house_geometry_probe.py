"""Compare one verified house collider's typed arrays with its recorded section AABB."""
from hashlib import sha256
from itertools import permutations, product
import json
from math import isfinite
from pathlib import Path
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_collision_convert import data_range
from violet_scene_collision_index import indexes
from violet_scene_collision_tna import decode_tna
from violet_scene_collision_type_audit import string_table, type_sections
from violet_scene_dependencies import Archive, DATA, _Budget, archive_members, fnv
from violet_scene_house_dependency_probe import COLLISION, LEGACY_SECTION
from violet_scene_room_family import read_member
from violet_scene_stage import asset_path, source_stamp
from violet_scene_station_assets import receipt


PRIMITIVE = 'hkcdStaticMeshTree::Primitive'
PACKED_TYPES = {'unsigned int', 'hkUint32'}
WIDTHS = ((11, 11, 10), (11, 10, 11), (10, 11, 11))
COUNT_LIMIT = 4096
ARRAY_LIMIT = 4
COLLIDER_LIMIT = 256 * 1024


def decode_items(payload):
    data, parts = type_sections(payload)
    sections = {tag['tag']: bytes(data[start:end]) for tag, start, end in parts if tag['tag'] in ('TST1', 'TNA1')}
    names, _ = string_table(sections['TST1'])
    slots = {index: name for name, indices in names.items() for index in indices}
    types, coverage = decode_tna(sections['TNA1'], slots, count_includes_null=False,
                                 split_high_prefix=True, allow_unambiguous_zero=True)
    return indexes(payload, types)['resolved_item_records'], coverage


def following(item, items, end):
    return min((row['data_offset'] for row in items if row['data_offset'] > item['data_offset']), default=end)


def extrema(words, widths):
    possible = []
    shift = 0
    for width in widths:
        sign = 1 << (width - 1)
        mask = (sign << 1) - 1
        raw = [(word >> shift) & mask for word in words]
        unsigned = min(raw), max(raw)
        signed = [(value ^ sign) - sign for value in raw]
        possible.append((unsigned, (min(signed), max(signed))))
        shift += width
    return possible


def fits(values, words):
    low, high = values[4:7], values[8:11]
    possible = []
    for offset in range(len(values) - 5):
        # The two four-lane boxes are the fixed AABB candidate from the prior report.
        if offset < 12 and offset + 6 > 4:
            continue
        left, right = values[offset:offset + 3], values[offset + 3:offset + 6]
        for offset_first in (True, False):
            origin, steps = (left, right) if offset_first else (right, left)
            if not all(isfinite(x) and abs(x) < 1e5 for x in origin) or not all(
                    isfinite(x) and 0 < abs(x) < 100 for x in steps):
                continue
            possible.append((offset * 4, offset_first, origin, steps))
    matches = []
    for widths in WIDTHS:
        ranges = extrema(words, widths)
        for signed in product((False, True), repeat=3):
            chosen = [variants[int(flag)] for variants, flag in zip(ranges, signed)]
            for axis_order in permutations(range(3)):
                reordered = [chosen[i] for i in axis_order]
                for offset, offset_first, origin, steps in possible:
                    bounds = [sorted((base + lo * step, base + hi * step))
                              for (lo, hi), base, step in zip(reordered, origin, steps)]
                    errors = [max(abs(a - lo), abs(b - hi)) / abs(step)
                              for (a, b), lo, hi, step in zip(bounds, low, high, steps)]
                    if all(error <= 2 for error in errors):
                        matches.append({'codec_offset': offset, 'offset_first': offset_first, 'widths': widths,
                                        'signed_in_packed_order': signed, 'packed_axes_in_aabb_order': axis_order,
                                        'negative_steps_in_aabb_order': [step < 0 for step in steps],
                                        'maximum_residual_in_quantization_steps': max(errors)})
    return matches


def inspect_geometry(payload, items, expected_extents):
    start, end = data_range(payload)
    data = memoryview(payload)[start:end]
    section, = [row for row in items if row['type_name'] == LEGACY_SECTION]
    primitive, = [row for row in items if row['type_name'] == PRIMITIVE]
    a, b = section['data_offset'], primitive['data_offset']
    face_count = primitive['count']
    if section['count'] != 1 or following(section, items, len(data)) != a + 96:
        raise ValueError('house_geometry_section_extent_changed')
    face_stop = b + 4 * face_count
    if not 0 < face_count <= COUNT_LIMIT or face_stop > following(primitive, items, len(data)):
        raise ValueError('house_geometry_primitive_extent_refused')
    faces = tuple(struct.iter_unpack('<BBBB', data[b:face_stop]))
    referenced = {index for face in faces for index in face}
    values = struct.unpack_from('<24f', data, a)
    low, high = values[4:7], values[8:11]
    extents = [z - x for x, z in zip(low, high)]
    if extents != expected_extents or not all(isfinite(x) and x > 0 for x in extents):
        raise ValueError('house_geometry_aabb_evidence_changed')

    candidates = [row for row in items if row['type_name'] in PACKED_TYPES]
    result = {'typed_face_records': face_count, 'typed_item_inventory': items,
              'distinct_primitive_index_bytes': len(referenced), 'highest_primitive_index_byte': max(referenced),
              'declared_local_aabb_extents': extents, 'packed_array_candidates': [],
              'packed_candidate_array_limit_reached': len(candidates) > ARRAY_LIMIT}
    if len(candidates) > ARRAY_LIMIT:
        return result
    matching_ordinals = []
    axis_modes = set()
    for ordinal, row in enumerate(candidates):
        offset, count = row['data_offset'], row['count']
        extent = following(row, items, len(data)) - offset
        valid = 0 < count <= COUNT_LIMIT and 0 <= extent - count * 4 <= 15
        observation = {'typed_array': row, 'array_extent': extent, 'four_byte_records_fit': valid,
                       'all_primitive_index_bytes_fit': all(max(face) < count for face in faces),
                       'primitive_faces_with_three_distinct_indices': sum(len(set(face[:3])) == 3 for face in faces),
                       'matching_layout_count': 0}
        result['packed_array_candidates'].append(observation)
        if not valid or not observation['all_primitive_index_bytes_fit']:
            continue
        words = tuple(word for (word,) in struct.iter_unpack('<I', data[offset:offset + 4 * count]))
        matches = fits(values, words)
        if matches:
            matching_ordinals.append(ordinal)
            axis_modes.update(row['packed_axes_in_aabb_order'] for row in matches)
        observation.update(matching_layout_count=len(matches),
                           matching_layout_sample=sorted(matches, key=lambda row: row['maximum_residual_in_quantization_steps'])[:24])
    axis_result = ('no_verified_aabb_fit' if not axis_modes else 'identity_axis_order_only' if axis_modes == {(0, 1, 2)}
                   else 'requires_axis_permutation' if (0, 1, 2) not in axis_modes else 'identity_and_axis_permutations_fit')
    result.update(packed_arrays_with_aabb_fit=len(matching_ordinals), plausible_axis_orders=sorted(axis_modes),
                  aabb_axis_evidence=axis_result, supported_vertex_record_count=(
                      candidates[matching_ordinals[0]]['count'] if len(matching_ordinals) == 1 else None))
    return result


def main():
    prior = receipt(DATA / 'violet-house-a02-dependency-proof-01.json')
    collision = prior['collision']
    if (not prior['source_unchanged'] or collision['sdk_tokens'] != ['20210100']
            or collision['exact_collision_shape_item_types'] != {'hknpCompressedMeshShape': 1}
            or collision['exact_section_item_counts'] != {LEGACY_SECTION: 1}):
        raise ValueError('house_geometry_prior_collision_proof_changed')
    path = asset_path(prior['typed_component_paths'][COLLISION])
    row, = [item for item in prior['decoded_members'] if item['logical_path'] == path]
    key = fnv(path)
    if row['member_hash'] != f'{key:016x}':
        raise ValueError('house_geometry_expected_exact_member_key')
    source = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    stamp = source_stamp(source)
    budget = _Budget()
    budget.deadline = monotonic() + 12
    if archive_members(source, stamp[0], {key}, budget)[key] != [row['pack']]:
        raise ValueError('house_geometry_exact_owner_changed')
    with source.open('rb') as stream:
        entry, payload, error = read_member(Archive(source, stream, budget), row['pack'], key, COLLIDER_LIMIT)
    if error or entry['decoded_sha256'] != row['decoded_sha256'] or sha256(payload).hexdigest() != row['decoded_sha256']:
        raise ValueError('house_geometry_collider_digest_changed')
    items, coverage = decode_items(payload)
    budget.check()
    if coverage != collision['tna_coverage'] or len(items) != collision['validated_item_index']['item_records']:
        raise ValueError('house_geometry_type_item_evidence_changed')
    result = inspect_geometry(payload, items, collision['section_aabb_candidates'][0]['local_extents'])
    budget.check()
    if source_stamp(source) != stamp:
        raise ValueError('house_geometry_source_changed')
    result.update(collision_path=path, collider_sha256=row['decoded_sha256'], source_unchanged=True,
                  native_collision_or_conversion_verified=False)
    with (DATA / 'violet-house-a02-geometry-proof-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'typed_face_records': result['typed_face_records'],
                      'supported_vertex_record_count': result.get('supported_vertex_record_count'),
                      'packed_arrays_with_aabb_fit': result.get('packed_arrays_with_aabb_fit'),
                      'aabb_axis_evidence': result.get('aabb_axis_evidence'),
                      'native_collision_or_conversion_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
        code = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,80}', str(error)) else None
        print(json.dumps({'house_geometry_probe_failed': type(error).__name__, 'reason': code}), flush=True)
        raise SystemExit(1) from None
