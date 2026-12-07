"""Check compressed Violet vertex encoding against the staged section bounds."""
import json
from math import isfinite
import struct
import sys

from violet_scene_collision_tags import DATA, DONOR, children, chunk, staged_collision


def vertex(word, widths, origin, steps):
    result = []
    for width, base, step in zip(widths, origin, steps):
        result.append(base + (word & ((1 << width) - 1)) * step)
        word >>= width
    return tuple(result)


def scan_section(values, words):
    matches = []
    for domain_at in range(len(values) - 5):
        for lanes in (3, 4):
            low = values[domain_at:domain_at + 3]
            high = values[domain_at + lanes:domain_at + lanes + 3]
            if len(high) != 3 or not all(isfinite(a) and isfinite(b) and -1e5 < a < b < 1e5
                                         and b - a > 1e-4 for a, b in zip(low, high)):
                continue
            for codec_at in range(len(values) - 5):
                if codec_at < domain_at + lanes + 3 and codec_at + 6 > domain_at:
                    continue
                first, second = values[codec_at:codec_at + 3], values[codec_at + 3:codec_at + 6]
                for offset_first in (True, False):
                    origin, steps = (first, second) if offset_first else (second, first)
                    if not all(isfinite(p) and 0 < p < 100 for p in steps) or not all(isfinite(p) for p in origin):
                        continue
                    for widths in ((11, 11, 10), (11, 10, 11), (10, 11, 11)):
                        points = [vertex(word, widths, origin, steps) for word in words]
                        if all(abs(min(axis) - a) <= 2 * step and abs(max(axis) - b) <= 2 * step
                               for axis, a, b, step in zip(zip(*points), low, high, steps)):
                            matches.append({'domain_offset': 4 * domain_at, 'domain_vector_lanes': lanes,
                                            'codec_offset': 4 * codec_at, 'offset_first': offset_first, 'widths': widths})
    return matches


def main():
    assert vertex(5 | (6 << 11) | (7 << 22), (11, 11, 10), (0, 1, 2), (2, 2, 2)) == (10, 13, 16)
    _, row, contents = staged_collision(DONOR)
    audit = json.loads((DATA / 'violet-collision-item-types-01.json').read_text(encoding='utf-8'))['violet']
    if row['sha256'] != audit['sha256']:
        raise ValueError('Staged collision does not match audited item data')
    _, end = chunk(contents, 0, len(contents))
    data_start, data_stop = next((at, stop) for info, at, stop in children(contents, 8, end)
                                 if info['tag'] == 'DATA')
    data = memoryview(contents)[data_start:data_stop]
    items = audit['resolved_item_records']
    sections, = [item for item in items if item['type_name'] == 'hkcdStaticMeshTree::Section']
    primitives, = [item for item in items if item['type_name'] == 'hkcdStaticMeshTree::Primitive']
    packed, = [item for item in items if item['type_name'] == 'unsigned int']
    start = sections['data_offset']
    assert sections['count'] == 1 and primitives['data_offset'] == start + 96
    assert packed['data_offset'] == primitives['data_offset'] + 4 * primitives['count']
    aabb_and_codec = struct.unpack_from('<14f', data, start)
    lower = aabb_and_codec[0:3]
    upper = aabb_and_codec[4:7]
    domain = all(isfinite(a) and isfinite(b) and -1e7 < a <= b < 1e7 for a, b in zip(lower, upper))
    words = [entry[0] for entry in struct.iter_unpack('<I', data[packed['data_offset']:
                                                               packed['data_offset'] + 4 * packed['count']])]
    primitives = list(struct.iter_unpack('<BBBB', data[primitives['data_offset']:packed['data_offset']]))
    assert words and len(words) == packed['count'] and all(len(words) > max(face) for face in primitives)

    matches = []
    tested = []
    for widths in ((11, 11, 10), (11, 10, 11), (10, 11, 11)):
        for offset_first in (True, False):
            first, second = aabb_and_codec[8:11], aabb_and_codec[11:14]
            origin, steps = (first, second) if offset_first else (second, first)
            if not domain or not all(isfinite(x) for x in origin + steps) or any(step < 0 for step in steps):
                continue
            points = [vertex(word, widths, origin, steps) for word in words]
            axes = tuple(zip(*points))
            agreement = [abs(min(axis) - a) <= max(2 * step, 1e-6)
                         and abs(max(axis) - b) <= max(2 * step, 1e-6)
                         for axis, a, b, step in zip(axes, lower, upper, steps)]
            outcome = {'widths': widths, 'offset_first': offset_first, 'matching_bounds_axes': sum(agreement)}
            tested.append(outcome)
            if all(agreement):
                matches.append(outcome)
    filename = 'violet-collision-legacy-geometry-01.json'
    if sys.argv[1:] == ['--scan-section']:
        matches = scan_section(struct.unpack_from('<24f', data, start), words)
        filename = 'violet-collision-legacy-section-scan-01.json'
    report = {'sha256': row['sha256'], 'packed_vertex_records': len(words), 'all_quad_indices_in_range': True,
              'valid_section_domain_candidate': domain, 'tested_layouts': tested, 'matching_layouts': matches,
              'native_collision_generation_verified': False}
    with (DATA / filename).open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'packed_vertices': len(words), 'primitive_records': len(primitives),
                      'valid_section_domain_candidate': domain, 'fully_matching_candidate_layouts': len(matches)}),
          flush=True)


if __name__ == '__main__':
    main()
