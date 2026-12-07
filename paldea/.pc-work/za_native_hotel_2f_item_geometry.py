"""Try the proven stock Hotel ITEM-only packing rules on the exact 2F mesh."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import struct

from story_avatar_uniform_trace import pinned
from violet_scene_academy_hotel_capacity import bounded_vertex_layouts, section_packing, top_level
from violet_scene_collision_convert import data_range, normal
from violet_scene_collision_index import indexes
from violet_scene_collision_tags import inspect_tagged
from violet_scene_collision_tna import decode_staged
from violet_scene_collision_type_audit import inspect_type
from za_native_gate_building_capacity import item_counts
from za_native_hotel_2f_collider_member import probe, require
from za_native_hotel_collision_bounds import DIGEST as LOBBY_SHA, SECTION, SHAPE, SIMD, UNITS, prove_section_geometry, simd_boxes, span
from za_native_hotel_saved_pose_compare import released_report
from za_native_trace_packs import INPUT


MEMBER_JOB = 'paldea-unified-za-hotel-2f-collider-member-01'
MEMBER_SHA = 'bc9289c9380751f98334872f244bc04a6614afa6ddf5949098b9fc0c3f5fbc90'
MEMBER_DATA_SHA = '5ddf023f801870b6b3c8db6c5453e2399388bd3d71a46856f13d00610130a479'
COUNTS = {'geometry_sections': 4, 'primitive_records': 234, 'aabb8_nodes': 99, 'simd_nodes': 2}
CONTROL_PATH = 'za-hotel-collision-item-packing-02.json'
CONTROL_SHA = '7a213a0dccb0cee06340319b9d9a28160dd6750a4d6f2c76bcff5752eafa4e77'
CONTROL_BOUNDS_JOB = 'paldea-unified-za-supplied-hotel-collision-bounds-02'
CONTROL_BOUNDS_SHA = '3906180b01290bbbe3b2269b5a60d1561ead6d532acefd068eac187cf6259883'
FIRST_GEOMETRY_JOB = 'paldea-unified-za-hotel-2f-item-geometry-01'
FIRST_GEOMETRY_SHA = '2175c08db8e780406d442cd0fc77fe028b7c5ba55d7b6b6b4c0753583c281a9e'
SHAPE_LINKS = ((68, SIMD), (76, SECTION))


def coherent_node_topology(declared, coherent, topology, section_count):
    return (declared > 1 and coherent == set(range(1, declared)) and topology is not None
            and topology['root_node'] == 1 and topology['reachable_nodes'] == len(coherent)
            and topology['matching_child_unions'] == len(coherent) - 1
            and topology['unique_section_leaves'] == topology['matching_section_leaf_bounds'] == section_count
            and topology['all_section_leaf_bounds_match'] is True)


def verify_control(*, allow_inactive_zero=False):
    control = pinned(INPUT / CONTROL_PATH, CONTROL_SHA)
    observed = control['top_level_simd']['node_level_role_candidate']
    require(control['sha256'] == LOBBY_SHA and control['usable_section_allocations'] == 25
            and control['primitive_capacity_total'] == 1903
            and tuple((r['shape_field_offset'], r['type_name']) for r in control['shape_direct_link_candidates']) == SHAPE_LINKS
            and (observed['node_role_word_offset'], observed['lane_target_word_array_offset'], observed['matching_child_unions'],
                 observed['matching_section_leaf_bounds']) == (112, 96, 10, 25)
            and observed['all_section_leaf_bounds_match'] is True, 'Expected the proven stock 1F direct ITEM coordinate control')
    if allow_inactive_zero:
        bounds = released_report(CONTROL_BOUNDS_JOB, CONTROL_BOUNDS_SHA)
        nodes = {row['node'] for row in control['top_level_simd']['lane_witnesses']}
        require(bounds['sha256'] == LOBBY_SHA and bounds['typed_counts']['simd_nodes'] == 12
                and coherent_node_topology(12, nodes, observed, 25),
                'Expected the proven 1F active topology with inactive allocated node zero')


def plane_summary(meshes):
    planes = {}
    for points, faces in meshes:
        grid = [tuple(int(value * UNITS) for value in point) for point in points]
        require(all(g == value * UNITS for point, q in zip(points, grid, strict=True)
                    for value, g in zip(point, q, strict=True)), 'Section coordinates are not on the verified integer grid')
        for face in faces:
            triangle = len(set(face)) == 3 and face[2] == face[3]
            if not triangle and len(set(face)) != 4:
                continue
            polygon = [grid[i] for i in (face[:3] if triangle else face)]
            for axis in range(3):
                if len({point[axis] for point in polygon}) != 1:
                    continue
                first = normal(*polygon[:3])[axis]
                second = 0 if triangle else normal(polygon[0], polygon[2], polygon[3])[axis]
                if not first or (not triangle and first * second <= 0):
                    continue
                coord = polygon[0][axis]
                row = planes.setdefault((axis, coord), {'axis_index': axis, 'height_grid': coord, 'primitives': 0,
                    'positive_winding': 0, 'twice_projected_area_sum_grid2': 0, 'bounds_low_grid': list(polygon[0]),
                    'bounds_high_grid': list(polygon[0])})
                row['primitives'] += 1
                row['positive_winding'] += first > 0
                row['twice_projected_area_sum_grid2'] += abs(first) + abs(second)
                row['bounds_low_grid'] = [min(row['bounds_low_grid'][i], *(p[i] for p in polygon)) for i in range(3)]
                row['bounds_high_grid'] = [max(row['bounds_high_grid'][i], *(p[i] for p in polygon)) for i in range(3)]
    return [row for axis in range(3) for row in sorted((row for (lane, _), row in planes.items() if axis == lane),
             key=lambda row: (-row['twice_projected_area_sum_grid2'], row['height_grid']))[:2]]


def bounds_from_packing(data, at, packing):
    accepted, = [row for row in packing['vertex_layout_candidates'] if row.get('independent_simd_lane_matches')]
    arrays = packing['typed_arrays']
    vertex = span(data, arrays['vertices'], 1, 6 * 256 + 8)
    layout, = [points for metadata, points in bounded_vertex_layouts(vertex, packing['largest_referenced_vertex_index'] + 1)
               if metadata == {key: accepted[key] for key in metadata}]
    faces = tuple(struct.iter_unpack('<4B', span(data, arrays['primitives'], 4, 256)))
    selected = []
    proof = prove_section_geometry(data, at, arrays['tree'], layout, faces, keep_geometry=selected.append)
    return proof, selected[0]


def classify_item_geometry(payload, budget, *, allow_inactive_zero=False, observe_meshes=None):
    require(len(payload) == 10680 and sha256(payload).hexdigest() == MEMBER_DATA_SHA, 'The exact released 2F collider body changed')
    tags = inspect_tagged(payload)
    require(tags['tag_tree_validated'] and tags['sdk_tokens'] == ['20220200'], 'The known native mesh tag or SDK changed')
    _, fields = inspect_type(payload)
    names, _ = decode_staged(payload, fields, count_includes_null=True, split_high_prefix=True, allow_unambiguous_zero=True)
    index = indexes(payload, names)
    if index['patch_groups'] or index['checked_file_relative_patch_locations']:
        return {'status': '2f_does_not_match_verified_1f_item_only_layout', 'patch_groups': index['patch_groups']}
    rows = index['resolved_item_records']
    require(item_counts(rows) == COUNTS, 'The exact 2F typed mesh counts changed')
    begin, end = data_range(payload)
    data = memoryview(payload)[begin:end]
    offsets = sorted({row['data_offset'] for row in rows} | {len(data)})
    next_offsets = dict(zip(offsets, offsets[1:]))
    items = {i: dict(row, next_offset=next_offsets[row['data_offset']]) for i, row in enumerate(rows, 1)}
    shape, = (row for row in items.values() if row['type_name'] == SHAPE and row['count'] == 1)
    targets = {}
    for offset, kind in SHAPE_LINKS:
        at = shape['data_offset'] + offset
        require(at + 4 <= shape['next_offset'], 'A stock mesh ITEM field exceeds its body')
        item = items.get(struct.unpack_from('<I', data, at)[0])
        if item is None or item['type_name'] != kind:
            return {'status': '2f_mesh_item_roles_differ_from_1f_control', 'refused_shape_field_offset': offset}
        targets[kind] = item
    sections, simd = targets[SECTION], targets[SIMD]
    require(sections['count'] == 4 and simd['count'] == 2, 'The original 2F sections or top tree are split')
    span(data, sections, 48, 4)
    boxes = simd_boxes(data, simd)
    observed, extents, meshes = [], [], []
    for ordinal in range(sections['count']):
        budget.check()
        at = sections['data_offset'] + 48 * ordinal
        try:
            facts, checked, _ = section_packing(data, at, items, boxes)
        except (AssertionError, ValueError):
            observed.append({'ordinal': ordinal, 'status': 'item_packing_refused'})
            continue
        if len(checked) != 1:
            observed.append({'ordinal': ordinal, 'status': 'no_unique_independent_bounds',
                             'candidate_count': len(facts.get('vertex_layout_candidates', [])), 'matching_count': len(checked)})
            continue
        geometry, mesh = bounds_from_packing(data, at, facts)
        require((geometry['low'], geometry['high']) == checked[0], 'The selected section did not reproduce its proven bounds')
        extents.append((ordinal, *checked[0]))
        meshes.append(mesh)
        observed.append({'ordinal': ordinal, 'status': 'independent_box_corroborated', **geometry})
    topology = top_level(data, simd, boxes, extents, sections['count'], packing=True)['node_level_role_candidate']
    complete = len(extents) == sections['count'] and sum(row.get('primitive_records', 0) for row in observed) == COUNTS['primitive_records']
    coherent = {node for node, _, _, _ in boxes}
    complete &= (coherent_node_topology(simd['count'], coherent, topology, sections['count']) if allow_inactive_zero
                 else bool(topology and topology['all_section_leaf_bounds_match'] and topology['reachable_nodes'] == 2))
    result = {'status': 'verified_2f_item_geometry_and_topology' if complete else 'incomplete_2f_item_geometry_or_topology',
              'sections': observed, 'node_role_topology': topology, 'stored_units_per_unit': UNITS if complete else None,
              'axis_neutral_plane_candidates': plane_summary(meshes) if complete else [],
              'native_gravity_axis_or_player_pose_verified': False}
    if allow_inactive_zero:
        result.update(coherent_simd_node_ordinals=sorted(coherent),
                      allocated_simd_nodes_without_coherent_lanes=sorted(set(range(simd['count'])) - coherent))
    if complete and observe_meshes is not None:
        observe_meshes(meshes)
    return result


def main(*, allow_inactive_zero=False):
    verify_control(allow_inactive_zero=allow_inactive_zero)
    old = released_report(MEMBER_JOB, MEMBER_SHA)
    require(old['member']['decoded_sha256'] == MEMBER_DATA_SHA and old['member']['decoded_size_declared'] == 10680
            and old['geometry']['typed_counts'] == COUNTS and old['geometry']['independently_corroborated_sections'] == 0,
            'Expected the exact earlier native mesh and its unresolved coordinates')
    result = probe(inspect_geometry=lambda payload, budget: classify_item_geometry(
        payload, budget, allow_inactive_zero=allow_inactive_zero))
    require(json.loads(json.dumps(result | {'geometry': old['geometry']}, allow_nan=False)) == old,
            'The exact encoded span, member or coverage differs from the sealed stock 2F report')
    report = {'prior_member_receipt_sha256': MEMBER_SHA, 'stock_1f_packing_receipt_sha256': CONTROL_SHA, **result}
    if allow_inactive_zero:
        earlier = released_report(FIRST_GEOMETRY_JOB, FIRST_GEOMETRY_SHA)
        report = json.loads(json.dumps(report, allow_nan=False))
        first, current = earlier['geometry'], report['geometry']
        require(first['status'] == 'incomplete_2f_item_geometry_or_topology'
                and first['sections'] == current['sections'] and first['node_role_topology'] == current['node_role_topology']
                and first['node_role_topology']['reachable_nodes'] == 1
                and {key: value for key, value in report.items() if key != 'geometry'}
                == {key: value for key, value in earlier.items() if key != 'geometry'},
                'The exact earlier section/SIMD topology evidence changed')
        report.update(prior_strict_topology_receipt_sha256=FIRST_GEOMETRY_SHA, stock_1f_bounds_receipt_sha256=CONTROL_BOUNDS_SHA)
    print(json.dumps(report, allow_nan=False), flush=True)


def self_test():
    topology = {'root_node': 1, 'reachable_nodes': 1, 'matching_child_unions': 0, 'unique_section_leaves': 4,
                'matching_section_leaf_bounds': 4, 'all_section_leaf_bounds_match': True}
    assert coherent_node_topology(2, {1}, topology, 4)
    assert not coherent_node_topology(2, {0, 1}, topology, 4)
    assert not coherent_node_topology(3, {1}, topology, 4)
    assert not coherent_node_topology(2, {1}, topology | {'matching_section_leaf_bounds': 3}, 4)
    mesh = ([(0, 2, 0), (1, 2, 0), (1, 2, 1), (0, 2, 1), (0, 3, 0), (1, 2, 2)],
            [(0, 1, 2, 3), (0, 1, 4, 4), (0, 2, 5, 4), (0, 0, 0, 0)])
    rows = plane_summary([mesh])
    assert {row['axis_index'] for row in rows} == {1, 2}
    flat, = [row for row in rows if row['axis_index'] == 1]
    assert flat['height_grid'] == 2 * UNITS and flat['twice_projected_area_sum_grid2'] == 2 * UNITS**2
    assert flat['primitives'] == 1 and flat['positive_winding'] == 0
    print('Exact inactive-zero topology and axis-neutral flat primitive controls passed', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--allow-inactive-zero', action='store_true')
    args = parser.parse_args()
    self_test() if args.self_test else main(allow_inactive_zero=args.allow_inactive_zero)
