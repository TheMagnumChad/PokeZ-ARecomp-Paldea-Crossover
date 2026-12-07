"""Plan three fixed Z-A gate allocations from the admitted bedroom geometry receipt."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import chain
import json

from violet_scene_bedroom_collision_preflight import (
    AC, DATA, GATE_BUILDING_SHA, GEOMETRY_SHA, NATIVE, REPORT as PREFLIGHT, REPORT_CAP as PREFLIGHT_CAP,
    SOURCE_COUNTS, SOURCE_DIGEST, UNITS, classify, grid_topology, section_summary,
)
from violet_scene_enrollment_attribution import bounded


PREFLIGHT_SHA = 'd2e23810f8ae9475619d049897a6397a5522f0a467ebde245952aa25ffec2378'
REPORT = 'violet-bedroom-collision-partition-01.json'
REPORT_CAP = 256 * 1024
CAPACITY = NATIVE['primitive_records']
VERTEX_CAPACITY = NATIVE['vertex_capacity_6byte_plus_zero_tail']
NATIVE_LAYOUT = {'sha256': GATE_BUILDING_SHA, 'units_per_world': UNITS, **NATIVE}


def json_values(value):
    return json.loads(json.dumps(value, allow_nan=False))


def edges(corners):
    return tuple(zip(corners, (*corners[1:], corners[0])))


def partition_section(source, vertices, capacity):
    global_ids = sorted(set(chain.from_iterable(row['native_vertex_ids'] for row in source)))
    local = {key: index for index, key in enumerate(global_ids)}
    grid = [vertices[index] for index in global_ids]
    minimum = sum(min(row['candidate_primitive_counts']) for row in source)
    maximum = sum(max(row['candidate_primitive_counts']) for row in source)
    if not minimum <= capacity <= maximum or len(grid) > VERTEX_CAPACITY:
        raise ValueError('Source section exceeds the verified Z-A allocation')
    spare = capacity - minimum
    primitives = []
    boundaries = {}
    for row in source:
        ordinal = row['source_ordinal']
        polygon = tuple(local[index] for index in row['native_vertex_ids'])
        options = row['candidate_primitive_counts']
        count = min(options)
        if spare and options == [1, 2]:
            count = 2
            spare -= 1
        if count == 2 and (len(polygon) != 4 or row['candidate_diagonal'] != 'ac'):
            raise ValueError('A split lacks its verified AC quad witness')
        selected = [tuple(polygon[i] for i in corners) for corners in AC] if count == 2 else [polygon]
        boundary = Counter(chain.from_iterable(map(edges, selected)))
        reverse = Counter({(b, a): uses for (a, b), uses in boundary.items()})
        ordered_edges = edges(polygon)
        if boundary - reverse != Counter(ordered_edges):
            raise ValueError('A planned primitive changed the source face boundary or winding')
        boundaries[ordinal] = ordered_edges
        for part, corners in enumerate(selected):
            native = (*corners, corners[-1]) if len(corners) == 3 else corners
            primitives.append({'source_ordinal': ordinal, 'source_part': part if count == 2 else None,
                               'vertex_indices': native})
    used = {index for primitive in primitives for index in primitive['vertex_indices']}
    if (spare or len(primitives) != capacity or used != set(range(len(grid)))
            or list(dict.fromkeys(row['source_ordinal'] for row in primitives)) != list(boundaries)):
        raise ValueError('Planned primitive, ordering, or vertex accounting changed')
    low = tuple(map(min, zip(*grid)))
    high = tuple(map(max, zip(*grid)))
    if any(not -(2 ** 31) <= a < 2 ** 31 or b - a > 65535 for a, b in zip(low, high)):
        raise ValueError('Section grid extrema exceed native vertex encoding')
    section = {'source_section': source[0]['section'], 'source_ordinal_start': source[0]['source_ordinal'],
               'source_record_count': len(source), 'grid_vertices': grid, 'grid_min_xyz': low,
               'grid_max_xyz': high, 'primitives': primitives}
    return section, boundaries


def plan(evidence):
    if (evidence['source']['decoded_sha256'] != SOURCE_DIGEST or evidence['admitted_geometry_sha256'] != GEOMETRY_SHA
            or evidence['stock_native_layout'] != NATIVE_LAYOUT):
        raise ValueError('Expected the exact bedroom and its stock native format proof')
    faces = evidence['source_faces']
    if [row['source_ordinal'] for row in faces] != list(range(sum(SOURCE_COUNTS))):
        raise ValueError('The source face order or coverage changed')
    previous_topology = evidence['topology']
    witness = []
    for row in faces:
        points = tuple(tuple(point) for point in row['source_corners'])
        grid = tuple(tuple(round(value * UNITS) for value in point) for point in points)
        if len(points) not in (3, 4) or len(row['source_indices']) != len(points):
            raise ValueError('A source face has unexpected arity')
        proof = classify(points, grid, row['source_indices'])
        if (not proof['candidate_primitive_counts']
                or json_values(proof) != {key: row[key] for key in proof}):
            raise ValueError('An admitted source option failed the geometric readback')
        witness.append({'source_ordinal': row['source_ordinal'], 'section': row['section'],
                        'source_corners': points, 'grid_corners': grid, **proof})
    topology = grid_topology(witness)
    if (json_values(topology) != previous_topology or topology['collapsed_source_outer_edges']
            or [list(row['native_vertex_ids']) for row in witness] != [row['native_vertex_ids'] for row in faces]):
        raise ValueError('The admitted shared grid or seam edges changed')

    vertices = topology['native_grid_vertices']
    sections, borders = [], []
    start = 0
    for ordinal, count in enumerate(SOURCE_COUNTS):
        members = faces[start:start + count]
        if [(row['section'], row['local_ordinal']) for row in members] != [(ordinal, i) for i in range(count)]:
            raise ValueError('The admitted section order changed')
        summary = section_summary(witness[start:start + count], vertices)
        if summary != evidence['source_sections'][ordinal]:
            raise ValueError('The admitted section capacity or extent changed')
        section, boundary = partition_section(members, vertices, CAPACITY)
        sections.append(section)
        borders.append(boundary)
        start += count
    coverage = Counter(row['source_ordinal'] for section in sections for row in section['primitives'])
    if (set(coverage) != set(range(start)) or set(coverage.values()) - {1, 2}
            or sum(coverage.values()) != CAPACITY * len(SOURCE_COUNTS)):
        raise ValueError('The plan omitted or duplicated source faces')

    seams = []
    for seam in topology['cross_section_native_edges']:
        endpoints = tuple(vertices[index] for index in seam['native_vertex_ids'])
        groups = []
        for group in seam['exact_source_edge_groups']:
            rows = []
            for source, section, corner in group:
                local_pair = borders[section][source][corner]
                local_grid = sections[section]['grid_vertices']
                if tuple(sorted(local_grid[index] for index in local_pair)) != endpoints:
                    raise ValueError('Planned collision no longer shares the exact section seam')
                rows.append({'source_ordinal': source, 'source_section': section, 'corner_edge_ordinal': corner,
                             'local_vertex_indices': local_pair})
            groups.append(rows)
        seams.append({'grid_endpoints_xyz': endpoints, 'exact_source_edge_groups': groups})

    return {'preflight_sha256': PREFLIGHT_SHA, 'source_sha256': SOURCE_DIGEST, 'stock_native_layout': NATIVE_LAYOUT,
            'source_face_count': start, 'planned_primitive_count': sum(coverage.values()),
            'split_source_face_count': sum(uses == 2 for uses in coverage.values()), 'sections': sections,
            'cross_section_seams': seams, 'geometry_partition_verified': True,
            'material_and_flag_mapping_verified': False, 'native_serialization_verified': False,
            'runtime_contact_verified': False}


def main():
    raw, _ = bounded(DATA / PREFLIGHT, PREFLIGHT_CAP)
    if sha256(raw).hexdigest() != PREFLIGHT_SHA:
        raise ValueError('Expected the exact admitted 245-face preflight receipt')
    report = plan(json.loads(raw))
    body = json.dumps(report, separators=(',', ':'), allow_nan=False) + '\n'
    if len(body.encode('utf-8')) > REPORT_CAP:
        raise ValueError('Bedroom partition metadata exceeds the private report bound')
    with (DATA / REPORT).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(body)
    print(json.dumps({'source_faces': report['source_face_count'], 'planned_primitives': report['planned_primitive_count'],
                      'split_source_faces': report['split_source_face_count'],
                      'section_vertices': [len(row['grid_vertices']) for row in report['sections']],
                      'cross_section_seams': len(report['cross_section_seams'])}), flush=True)


def self_test():
    points = [(0, 0, 0), (512, 0, 0), (512, 0, 512), (0, 0, 512), (0, 64, 512)]
    rows = [{'source_ordinal': i, 'section': 0, 'native_vertex_ids': corners,
             'candidate_primitive_counts': options, 'candidate_diagonal': 'ac' if len(corners) == 4 else None}
            for i, (corners, options) in enumerate((((0, 1, 2, 3), [1, 2]), ((0, 1, 2, 4), [2]),
                                                    ((0, 1, 2), [1]), ((0, 1, 2, 3), [1, 2])))]
    section, boundary = partition_section(rows, points, 6)
    assert [row['source_ordinal'] for row in section['primitives']] == [0, 0, 1, 1, 2, 3]
    assert [row['source_part'] for row in section['primitives']] == [0, 1, 0, 1, None, None]
    assert section['grid_max_xyz'] == (512, 64, 512)
    assert boundary[0] == ((0, 1), (1, 2), (2, 3), (3, 0))
    for bad_capacity in (4, 8):
        try:
            partition_section(rows, points, bad_capacity)
        except ValueError as exc:
            assert str(exc) == 'Source section exceeds the verified Z-A allocation'
        else:
            raise AssertionError('Impossible fixed allocations must be refused')
    print('Bedroom collision partition synthetic checks passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        main()
