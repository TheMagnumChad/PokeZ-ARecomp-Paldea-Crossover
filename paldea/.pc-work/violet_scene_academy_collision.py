"""Identify the native wire and item layout of the exact Academy main collider."""

from collections import Counter
import json
from math import isfinite
import struct
import sys
from pathlib import Path
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_scene_collision_tags import inspect_tagged
from violet_scene_collision_convert import data_range
from violet_scene_dependencies import Archive, DATA, _Budget, archive_members, fnv
from violet_scene_house_geometry_probe import LEGACY_SECTION, decode_items, following
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from violet_scene_station_assets import receipt


COLLIDER = 'field_graphic/common_model/a_sch_entrance01/a_sch_entrance01_col.trcol'
DIGEST = '326902db7e48ef2db759ef7d1a12024679ba44c9bcb37487a75276034666cd81'


def section_layout(payload, items, *, expected_sections=16):
    start, end = data_range(payload)
    data = memoryview(payload)[start:end]
    section, = [row for row in items if row['type_name'] == LEGACY_SECTION]
    first = section['data_offset']
    count = section['count']
    extent = following(section, items, len(data)) - first
    report = {'section_count': count, 'section_extent': extent, 'items': items,
              'primitive_index_or_palette_mapping_verified': False}
    if count != expected_sections or not 0 <= extent - 96 * count <= 15:
        return dict(report, section_stride_bytes=None)
    result = []
    for ordinal in range(count):
        at = first + 96 * ordinal
        low = struct.unpack_from('<3f', data, at + 16)
        high = struct.unpack_from('<3f', data, at + 32)
        if any(not (isfinite(lo) and isfinite(hi) and lo <= hi) for lo, hi in zip(low, high)):
            raise ValueError('Invalid bounded section coordinate candidate')
        result.append({'ordinal': ordinal, 'candidate_local_low': low, 'candidate_local_high': high,
                       'bounded_numeric_tail': struct.unpack_from('<12I', data, at + 48)})
    return dict(report, sections=result, section_stride_bytes=96)


def main():
    if sys.argv[1:] not in ([], ['--section-layout']):
        raise ValueError('Expected the default or section layout check')
    proof = receipt(DATA / 'violet-academy-lobby-dependencies-01.json')
    row, = [item for item in proof['decoded_core_assets'] if item['logical_path'] == COLLIDER]
    if row['decoded_sha256'] != DIGEST or row['decoded_size_declared'] != 108432:
        raise ValueError('Unexpected Academy collision provenance')
    image = DATA / 'violet/extracted/v400/romfs/romfs.bin'
    before = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 12
    pack, key = row['pack'], fnv(COLLIDER)
    if row['member_hash'] != f'{key:016x}' or archive_members(image, before[0], {key}, budget)[key] != [pack]:
        raise ValueError('Academy collision owner changed')
    with image.open('rb') as stream:
        observed, payload, error = read_member(Archive(image, stream, budget), pack, key, 108432)
    if error or dict(observed, logical_path=COLLIDER) != row or before != source_stamp(image):
        raise ValueError('Academy collision member changed')

    tags = inspect_tagged(payload)
    if not tags['tag_tree_validated']:
        raise ValueError('Academy collision is not a validated tagged resource')
    try:
        items, coverage = decode_items(payload)
    except (ValueError, KeyError) as fail:
        items, coverage = [], {'item_decode_error': str(fail)}
    counts = Counter()
    for record in items:
        counts[record['type_name']] += record['count']
    output = {'source': row, 'tagged_layout': tags, 'item_type_counts': dict(counts),
              'item_records': len(items), 'type_decoder': coverage, 'native_contact_verified': False}
    if sys.argv[1:]:
        output['section_layout'] = section_layout(payload, items)
    suffix = 'sections-01' if sys.argv[1:] else '01'
    with (DATA / f'violet-academy-lobby-collision-{suffix}.json').open('x', encoding='utf-8') as stream:
        json.dump(output, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'bytes': len(payload), 'sdk': tags['sdk_tokens'], 'item_records': len(items),
                      'mesh_types': {name: size for name, size in counts.items() if 'Mesh' in name}}), flush=True)


if __name__ == '__main__':
    main()
