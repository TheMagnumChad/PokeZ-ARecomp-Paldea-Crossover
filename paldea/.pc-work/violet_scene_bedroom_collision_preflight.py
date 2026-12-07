"""Check the admitted Violet bedroom faces against the verified Z-A 512-unit grid."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from math import hypot, isfinite

from violet_scene_bedroom_collision_probe import DATA, inspect_source
from violet_scene_bedroom_support_topology import SOURCE_DIGEST
from violet_scene_bedroom_upper_floor_stage import GEOMETRY, GEOMETRY_SHA
from violet_scene_collision_convert import normal
from violet_scene_enrollment_attribution import bounded
from za_native_gate_building_geometry import GATE_BUILDING_SHA, KNOWN_BOUNDS
from za_native_station_asset_identity import receipt
from za_native_trace_packs import PRIVATE


UNITS = 512
NATIVE = {'geometry_sections': 1, 'primitive_records': 128, 'aabb8_nodes': 51,
          'simd_nodes': 3, 'vertex_capacity_6byte_plus_zero_tail': 179}
SOURCE_COUNTS = (72, 95, 78)
TRIANGLE = ((0, 1, 2),)
AC = ((0, 1, 2), (0, 2, 3))
BD = ((0, 1, 3), (1, 2, 3))
REPORT = 'violet-bedroom-collision-preflight-01.json'
REPORT_CAP = 512 * 1024


def dot(a, b):
    return sum(u * v for u, v in zip(a, b))


def triangle_witness(source, grid, corners):
    first = normal(*(source[index] for index in corners))
    second = normal(*(grid[index] for index in corners))
    source_area, grid_area = hypot(*first), hypot(*second)
    orientation = dot(first, second)
    cosine = float(orientation) / (source_area * grid_area) if source_area and grid_area else None
    evidence = {'corners': corners, 'source_double_area': source_area,
                'native_double_area_world': grid_area / (UNITS * UNITS),
                'source_zero_area_exact': not any(first), 'native_zero_area_exact': not any(second),
                'orientation_preserved': orientation > 0,
                'normal_cosine': max(-1.0, min(1.0, cosine)) if cosine is not None else None}
    return first, second, evidence


def convex_quad(points, vectors):
    reference = vectors[0]
    last = tuple(d - a for a, d in zip(points[0], points[3]))
    return not dot(reference, last) and all(dot(reference, candidate) > 0 for candidate in vectors[1:])


def classify(points, grid, indices):
    # Binary64 values are exactly rational. A small nonzero cross product is not zero area.
    exact = tuple(tuple(Fraction(value) for value in point) for point in points)
    orders = {'triangle': TRIANGLE} if len(points) == 3 else {'ac': AC, 'bd': BD}
    passes = {}
    proof = {}
    for label, triangles in orders.items():
        source_normals, grid_normals, witnesses = zip(
            *(triangle_witness(exact, grid, triangle) for triangle in triangles))
        coherent = len(triangles) == 1 or (dot(*source_normals) > 0 and dot(*grid_normals) > 0)
        passes[label] = coherent and all(row['orientation_preserved'] for row in witnesses)
        proof[label] = {'facets': witnesses, 'winding_compatible': coherent, 'candidate': passes[label]}

    row = {'triangulations': proof, 'candidate_diagonal': None, 'candidate_primitive_counts': [],
           'zero_area_exclusion_reason': None, 'unresolved_reason': None}
    if all(part['source_zero_area_exact'] for path in proof.values() for part in path['facets']):
        row['zero_area_exclusion_reason'] = 'all_source_triangle_options_have_exact_zero_area'
    elif len(set(indices)) != len(indices) or len(set(points)) != len(points):
        row['unresolved_reason'] = 'duplicate_source_corner_with_nonzero_surface'
    elif len(set(grid)) != len(grid):
        row['unresolved_reason'] = 'distinct_source_corners_collapse_on_native_grid'
    elif len(points) == 3:
        if passes['triangle']:
            row['candidate_primitive_counts'] = [1]
        else:
            row['unresolved_reason'] = 'native_triangle_zero_area_or_orientation_changed'
    elif passes['ac']:
        # An exact convex grid quad and its two AC halves occupy the same surface.
        grid_normals = tuple(normal(*(grid[i] for i in triangle)) for triangle in (*AC, *BD))
        can_keep_quad = convex_quad(grid, grid_normals)
        row.update(candidate_diagonal='ac', candidate_primitive_counts=[1, 2] if can_keep_quad else [2])
    else:
        row['unresolved_reason'] = ('alternate_diagonal_requires_legacy_topology_confirmation' if passes['bd']
                                    else 'no_orientation_preserving_native_quad_diagonal')
    return row


def collect_faces(part, faces, vertices, _planes, _tolerance, mixed):
    envelope = part['variants']['packed_first']
    if not all(envelope[name] is True for name in (
            'index_range_valid', 'points_within_section_aabb', 'section_aabb_endpoints_match')):
        raise ValueError('Admitted bedroom packed-first bounds changed')
    if part['counts'][0] and mixed['packed_first']['mapping_dependent_bounds'][
            'independent_one_to_one_aabb_matches'] != len(faces):
        raise ValueError('Admitted bedroom mixed-section bounds changed')
    section = part['ordinal']
    if len(faces) != SOURCE_COUNTS[section]:
        raise ValueError('Admitted bedroom section primitive count changed')
    for local, (a, b, c, d) in enumerate(faces):
        indices = (a, b, c) if c == d else (a, b, c, d)
        points = tuple(vertices[index] for index in indices)
        if not all(len(point) == 3 and all(isfinite(v) and abs(v) < 1e5 for v in point) for point in points):
            raise ValueError('Bedroom source corner outside the verified coordinate domain')
        grid = tuple(tuple(round(value * UNITS) for value in point) for point in points)
        yield {'source_ordinal': part['starts'][2] + local, 'section': section, 'local_ordinal': local,
               'source_indices': indices, 'source_corners': points, 'grid_corners': grid,
               **classify(points, grid, indices)}


def grid_topology(rows):
    vertices = sorted({point for row in rows for point in row['grid_corners']})
    index = {point: ordinal for ordinal, point in enumerate(vertices)}
    edges = defaultdict(list)
    collapsed = []
    for row in rows:
        ids = tuple(index[point] for point in row.pop('grid_corners'))
        row['native_vertex_ids'] = ids
        source = row['source_corners']
        for left, a in enumerate(ids):
            right = (left + 1) % len(ids)
            b = ids[right]
            ref = (row['source_ordinal'], row['section'], left)
            if a == b:
                collapsed.append(ref)
            else:
                edges[tuple(sorted((a, b)))].append((ref, tuple(sorted((source[left], source[right])))))
    crossings = []
    for edge, uses in sorted(edges.items()):
        if len({ref[1] for ref, _ in uses}) > 1:
            exact_groups = defaultdict(list)
            for ref, points in uses:
                exact_groups[points].append(ref)
            crossings.append({'native_vertex_ids': edge, 'exact_source_edge_groups': list(exact_groups.values())})
    return {'native_grid_vertices': vertices, 'cross_section_native_edges': crossings,
            'collapsed_source_outer_edges': collapsed,
            'edge_reference_fields': ['source_ordinal', 'section', 'corner_edge_ordinal']}


def section_summary(rows, vertices):
    ids = {i for row in rows for i in row['native_vertex_ids']}
    candidates = [row for row in rows if row['candidate_primitive_counts']]
    options = [row['candidate_primitive_counts'] for row in candidates]
    span = [max(axis) - min(axis) for axis in zip(*(vertices[i] for i in ids))]
    return {'source_records': len(rows), 'distinct_source_positions': len(
                {point for row in rows for point in row['source_corners']}),
            'distinct_native_grid_vertices': len(ids), 'native_grid_span_xyz': span,
            'native_span_fits_unsigned16': all(axis <= 65535 for axis in span),
            'candidate_only_grid_vertices': len({i for row in candidates for i in row['native_vertex_ids']}),
            'candidate_records': len(options), 'zero_area_records': sum(
                row['zero_area_exclusion_reason'] is not None for row in rows),
            'unresolved_records': sum(row['unresolved_reason'] is not None for row in rows),
            'candidate_only_minimum_slots': sum(map(min, options)),
            'candidate_only_maximum_slots': sum(map(max, options))}


def preflight():
    gate = receipt(PRIVATE / 'runs/paldea-unified-za-gate-building-geometry-01/child.log')
    if (gate['sha256'] != GATE_BUILDING_SHA or gate['verified'] is not True or gate['geometry_counts'] != NATIVE
            or gate['coordinate_units_per_world_unit'] != UNITS or gate['preorder_graph_verified'] is not True
            or gate['original_complete_leaf_coverage'] != 128 or gate['original_exact_grid_boxes_covering_faces'] != 128
            or gate['parent_boxes_covering_child'] != 174 or gate['parent_box_checks'] != 174
            or gate['independent_matching_bounds'] != KNOWN_BOUNDS):
        raise ValueError('Expected the verified stock Z-A 128-primitive gate geometry')
    raw, _ = bounded(DATA / GEOMETRY, 128 * 1024)
    evidence = json.loads(raw)
    if sha256(raw).hexdigest() != GEOMETRY_SHA or evidence['source']['decoded_sha256'] != SOURCE_DIGEST:
        raise ValueError('Expected the exact admitted bedroom geometry receipt')
    faces = []

    def observe(*args):
        faces.extend(collect_faces(*args))

    observed = inspect_source(observe_faces=observe)
    if json.loads(json.dumps(observed)) != evidence:
        raise ValueError('Admitted bedroom geometry readback changed')
    if ([row['source_ordinal'] for row in faces] != list(range(sum(SOURCE_COUNTS)))
            or [sum(len(row['source_indices']) == arity for row in faces) for arity in (3, 4)] != [13, 232]):
        raise ValueError('Admitted bedroom primitive coverage or arity changed')
    topology = grid_topology(faces)
    sections = [section_summary([row for row in faces if row['section'] == section],
                                topology['native_grid_vertices']) for section in range(len(SOURCE_COUNTS))]
    report = {'source': observed['source'], 'admitted_geometry_sha256': GEOMETRY_SHA,
              'stock_native_layout': {'sha256': GATE_BUILDING_SHA, 'units_per_world': UNITS, **NATIVE},
              'source_faces': faces, 'topology': topology, 'source_sections': sections,
              'source_material_inventory': {
                  'typed_palette_descriptors': observed['item_counts']['hknpMaterialDescriptor'],
                  'typed_primitive_data_runs': observed['item_counts']['hkcdDefaultStaticMeshTree::PrimitiveDataRun'],
                  'section_run_counts': [row['counts'][3] for row in observed['geometry']['sections']]},
              'partition_verified': False, 'material_and_flag_mapping_verified': False,
              'native_collision_prepared': False, 'runtime_contact_verified': False}
    body = json.dumps(report, allow_nan=False, separators=(',', ':')) + '\n'
    if len(body.encode('utf-8')) > REPORT_CAP:
        raise ValueError('Bedroom geometry receipt exceeds its private metadata bound')
    with (DATA / REPORT).open('x', encoding='utf-8') as stream:
        stream.write(body)
    print(json.dumps({'source_records': len(faces), 'source_sections': sections,
                      'unique_native_grid_vertices': len(topology['native_grid_vertices']),
                      'cross_section_native_edges': len(topology['cross_section_native_edges']),
                      'zero_area_reasons': Counter(row['zero_area_exclusion_reason'] for row in faces
                                                   if row['zero_area_exclusion_reason']),
                      'unresolved_reasons': Counter(row['unresolved_reason'] for row in faces
                                                    if row['unresolved_reason'])}), flush=True)


def self_test():
    def check(points):
        grid = tuple(tuple(round(value * UNITS) for value in point) for point in points)
        return classify(points, grid, tuple(range(len(points))))

    quad = ((0., 0., 0.), (1., 0., 0.), (1., 0., 1.), (0., 0., 1.))
    assert check(quad)['candidate_primitive_counts'] == [1, 2]
    assert check((*quad[:3], (0., .125, 1.)))['candidate_primitive_counts'] == [2]
    assert check(((0., 0., 0.), (1., 0., 0.), (2., 0., 0.)))['zero_area_exclusion_reason']
    thin = check(((0., 0., 0.), (1., 0., 0.), (1., 0., .0001)))
    assert thin['zero_area_exclusion_reason'] is None
    assert thin['unresolved_reason'] == 'distinct_source_corners_collapse_on_native_grid'
    alternate = check(((0., 0., 0.), (1., 0., 0.), (2., 0., 1.), (1., 0., .25)))
    assert alternate['unresolved_reason'] == 'alternate_diagonal_requires_legacy_topology_confirmation'
    reverse = classify(quad[:3], ((0, 0, 0), (512, 0, 512), (512, 0, 0)), (0, 1, 2))
    assert reverse['unresolved_reason'] == 'native_triangle_zero_area_or_orientation_changed'
    assert reverse['triangulations']['triangle']['facets'][0]['normal_cosine'] < 0
    rows = [{'source_ordinal': i, 'section': i,
             'source_corners': (*quad[:2], (1., i / 8192, 1.)),
             'grid_corners': ((0, 0, 0), (512, 0, 0), (512, 0, 512))} for i in range(2)]
    topology = grid_topology(rows)
    assert len(topology['native_grid_vertices']) == 3
    assert len(topology['cross_section_native_edges']) == 3
    assert sorted(len(edge['exact_source_edge_groups']) for edge in topology['cross_section_native_edges']) == [1, 2, 2]
    print('Bedroom collision preflight synthetic checks passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        preflight()
