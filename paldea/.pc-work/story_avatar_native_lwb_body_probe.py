"""Inspect the four necessary members of one fully read native Z-A LWB pack."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import isfinite
from pathlib import PurePosixPath
import struct
from time import monotonic

from story_avatar_footwear_closure import material_description
from story_avatar_model_probe import MEMBER_CAP, directory_refs, exact_path
from story_avatar_native_lwb_trace import PACK, RUN, TRACE_SHA, admitted_stock_reads
from story_avatar_skin_probe import BUFFER_CAP, declared_row_layout
from story_avatar_uniform_model_probe import model_metadata
from story_avatar_uniform_skin_order import PALETTE_RUN, PALETTE_SHA, ROWS
from story_avatar_uniform_trace import pinned
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_house_material_stage import read_text_field
from violet_scene_house_mesh_bounds_probe import read_pairs, stream_layout
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_station_asset_identity import member_coverage
from za_native_trace_packs import INPUT, PRIVATE


TRACE_RUN = 'paldea-story-avatar-za-stock-lwb-trace-02'
TRACE_RECEIPT_SHA = '8d92d51a9049a33c25f60f3c6839a8cc5a28023544ff02d4f8e8d59263f964d0'
DESTINATION_RUN = 'paldea-story-avatar-za-uniform-skin-order-01'
DESTINATION_SHA = '1be18c4ca0dd0122295609244b8c34f9b0e28ad725a9bf8ceeddbd8ceec95fa8'
PACK_START, PACK_BYTES = 4711732016, 1069872
STOCK_READ = (1444, PACK_START, PACK_BYTES, 19731)
LEAF = 'p2_lwb0001_00.trmdl'
MAX_ROWS = 4


def exact_stock_member(archive, logical, reads, cap):
    coverage = member_coverage(archive, PACK, logical, reads)
    if not coverage or len(coverage['baseline_reads']) != 1 or coverage['baseline_reads'][0]['ordinal'] != STOCK_READ[0]:
        raise ValueError('Stock member is outside the known full city archive read')
    member, payload, reason = read_member(archive, PACK, fnv(logical), cap)
    if (reason or payload is None or len(payload) != member['decoded_size_declared']
            or coverage['encoded_size'] != member['encoded_bytes']):
        raise ValueError('Exact stock body member failed readback')
    return {'logical_path': logical, 'archive_member': member, 'native_encoded_member_coverage': coverage}, payload


def primary_edges(model, edges):
    name = PurePosixPath(model['logical_path']).with_suffix('.trmsh').name
    mesh_rows = model['root_slot1_mesh_rows']
    primary = [row for row in edges if row['literal'] == name and row['evidence'] == 'mesh_vector']
    material = [row for row in edges if PurePosixPath(row['logical_path']).suffix == '.trmtr']
    if (mesh_rows[0]['mesh_literal'] != name or sum(row['mesh_literal'] == name for row in mesh_rows) != 1
            or len(primary) != 1 or len(material) != 1
            or {row['owner_pack'] for row in primary + material} != {PACK}):
        raise ValueError('Native LWB model lacks an exact ordered primary mesh and material in the stock pack')
    return primary[0]['logical_path'], material[0]['logical_path']


def position_bounds(indices, verts, stride, attrs):
    pos = [a for a in attrs if (a['attribute_id'], a['attribute_instance']) == (1, 0)]
    if len(pos) != 1 or (pos[0]['format_id'], pos[0]['span_to_next_attribute']) != (51, 12):
        return None
    points = [struct.unpack_from('<3f', verts, i * stride + pos[0]['offset']) for i in sorted(set(indices))]
    if not all(isfinite(x) and abs(x) < 500 for point in points for x in point):
        raise ValueError('Stock body position witness exceeds coordinate bounds')
    return [[min(axis), max(axis)] for axis in zip(*points)]


def body_rows(mesh, buffer, literal, budget):
    reader = _Reader(memoryview(mesh), budget)
    targets = reader.root.vector(1, MAX_ROWS, required=True)
    pairs = read_pairs(mesh, buffer, budget, expected=len(targets), buffer_name=literal.encode('ascii'),
                       stream_limit=BUFFER_CAP)
    results = []
    for i, (target, (raw_name, parts, streams)) in enumerate(zip(targets, pairs)):
        stride, attrs = declared_row_layout(reader.table(target))
        options = [(slot, width, layout) for slot in range(2) for width in (2, 4)
                   if (layout := stream_layout(parts, streams, slot, width)) and layout[2] == stride]
        row = {'mesh_row_ordinal': i, 'mesh_name': raw_name.decode('ascii'), 'declared_stride': stride,
               'declared_attributes': attrs, 'part_material_names': sorted({name.decode('ascii') for _, _, name in parts}),
               'paired_stream_bytes': list(map(len, streams)),
               'matching_index_stream_options': [[slot, width] for slot, width, _ in options]}
        if len(options) == 1:
            _, _, (indices, verts, _, ranges) = options[0]
            row.update(indexed_vertices=len(set(indices)), index_count=len(indices),
                       accounted_part_ranges=[[start, count, name.decode('ascii')] for start, count, name in ranges],
                       bounded_position_extents_xyz=position_bounds(indices, verts, stride, attrs))
        results.append(row)
    return results


def lower_fit_inputs(rows, material, donor):
    if len(rows) != 1 or 'accounted_part_ranges' not in rows[0]:
        return {'status': 'one_stock_material_bound_mesh_row_unproved'}
    row = rows[0]
    names = row['part_material_names']
    material_rows = [entry for entry in material['materials'] if entry['name'] in names]
    if len(names) != 1 or len(material_rows) != 1:
        return {'status': 'one_stock_material_bound_mesh_row_unproved'}
    compatible = (row['declared_stride'], row['declared_attributes']) == (
        donor['declared_stride'], donor['declared_attributes'])
    return {'status': 'exact_stock_material_row_and_donor_declaration_witness',
            'stock_material': material_rows[0], 'same_full_vertex_declaration': compatible,
            'stock_mesh_row_ordinal': 0, 'donor_bottoms_row_ordinal': donor['mesh_row_ordinal'],
            'donor_indexed_vertices': donor['indexed_vertices'],
            'stock_body_animation_or_uniform_fit_verified': False}


def admitted_donor_and_stock():
    prior = pinned(PRIVATE / 'runs' / TRACE_RUN / 'child.log', TRACE_RECEIPT_SHA)
    if (prior['kind'] != 'za_stock_city_named_lwb_pack_discrimination' or prior['run'] != RUN or prior['pack'] != PACK
            or prior['trace_sha256'] != TRACE_SHA or prior['decoded_members'] != 0
            or prior['directory_interval'] != [PACK_START, PACK_START + PACK_BYTES]
            or prior['status'] != 'one_exact_complete_named_pack_read' or tuple(prior['exact_stock_whole_pack_read']) != STOCK_READ
            or STOCK_READ not in admitted_stock_reads()):
        raise ValueError('Expected the exact byte-complete stock LWB interval proof')
    palette = pinned(PRIVATE / 'runs' / PALETTE_RUN / 'child.log', PALETTE_SHA)
    donor = palette['diagnostic']['mesh_rows'][0]
    mapped = pinned(PRIVATE / 'runs' / DESTINATION_RUN / 'child.log', DESTINATION_SHA)
    if ((donor['mesh_name'], donor['mesh_row_ordinal'], donor['indexed_vertices']) != (ROWS[0], 0, 424)
            or donor['status'] != 'indexed_skin_lane_diagnostic'
            or mapped['rows'][ROWS[0]]['all_active_lanes_have_exact_destination'] is not True
            or len(mapped['rows'][ROWS[0]]['joints']) != 5):
        raise ValueError('Expected exact measured donor bottoms and five native destination IDs')
    return donor


def main():
    donor = admitted_donor_and_stock()
    image = INPUT / 'za/romfs.bin'
    before, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 18
    ordinal, start, width, ms = STOCK_READ
    reads = [(ordinal, start, start + width, ms)]
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if archive.packs[fnv(PACK)] != (PACK_START, PACK_BYTES):
            raise ValueError('The exact native lower-body pack range changed')
        _, _, members = archive.read_pack(PACK, maximum_width=PACK_BYTES)
        model_path, key = exact_path(PACK, LEAF, members, budget)
        if archive_members(image, before[0], {key}, budget) != {key: [PACK]}:
            raise ValueError('Stock LWB model root path is ambiguous')
        model, payload = exact_stock_member(archive, model_path, reads, MEMBER_CAP)
        descriptor, queries = model_metadata(payload, model_path, budget)
        model.update(descriptor)
        paths = {}
        for query in queries:
            for path in query['paths']:
                if paths.setdefault(fnv(path), path) != path:
                    raise ValueError('Stock LWB dependency path hash collision')
        owners = archive_members(image, before[0], paths.keys(), budget)
        model.update(directory_refs(queries, owners))
        mesh_path, material_path = primary_edges(model, model['exact_reference_owners'])
        mesh, mesh_payload = exact_stock_member(archive, mesh_path, reads, MEMBER_CAP)
        literal = read_text_field(_Reader(memoryview(mesh_payload), budget).root, 2)[2].decode('ascii')
        sibling = PurePosixPath(mesh_path).with_suffix('.trmbf')
        if literal != sibling.name or archive_members(image, before[0], {fnv(sibling.as_posix()), fnv(literal)}, budget) != {
                fnv(sibling.as_posix()): [PACK], fnv(literal): []}:
            raise ValueError('Expected the sole observed stock LWB buffer sibling')
        buffer, buffer_payload = exact_stock_member(archive, sibling.as_posix(), reads, BUFFER_CAP)
        material, mat_payload = exact_stock_member(archive, material_path, reads, MEMBER_CAP)
        mat, _ = material_description(mat_payload, material_path, budget)
        material['materials'] = mat['materials']
        rows = body_rows(mesh_payload, buffer_payload, literal, budget)
        if archive.total_read != PACK_BYTES or set(archive.opened) != {PACK}:
            raise ValueError('Unexpected additional native stock garment pack read')
    if source_stamp(image) != before:
        raise ValueError('Native Z-A source changed during stock LWB check')
    report = {'kind': 'za_stock_lwb_primary_mesh_and_material_proof', 'stock_lwb_trace_receipt_sha256': TRACE_RECEIPT_SHA,
              'matched_stock_run': RUN, 'pack': PACK, 'model': model, 'mesh': mesh, 'buffer': buffer, 'material': material,
              'primary_mesh_rows': rows, 'first_fit_inputs': lower_fit_inputs(rows, material, donor),
              'decoded_members': 4, 'uniform_overlay_prepared': False, 'source_unchanged': True}
    body = json.dumps(report, separators=(',', ':'), allow_nan=False)
    if len(body.encode('utf-8')) > 64 * 1024:
        raise ValueError('Stock LWB metadata output bound')
    print(body, flush=True)


def self_test():
    model = {'logical_path': 'fixture/body.trmdl', 'root_slot1_mesh_rows': [{'mesh_literal': 'body.trmsh'}]}
    edges = [{'literal': 'body.trmsh', 'evidence': 'mesh_vector', 'logical_path': 'fixture/body.trmsh', 'owner_pack': PACK},
             {'literal': 'body.trmtr', 'logical_path': 'fixture/body.trmtr', 'owner_pack': PACK}]
    assert primary_edges(model, edges) == ('fixture/body.trmsh', 'fixture/body.trmtr')
    row = {'declared_stride': 48, 'declared_attributes': [], 'accounted_part_ranges': [[0, 3, 'native']],
           'part_material_names': ['native'], 'indexed_vertices': 424, 'mesh_row_ordinal': 0}
    material = {'materials': [{'name': 'native'}]}
    assert lower_fit_inputs([row], material, row)['same_full_vertex_declaration']
    assert lower_fit_inputs([row, row], material, row)['status'] == 'one_stock_material_bound_mesh_row_unproved'
    assert lower_fit_inputs([row], {'materials': []}, row)['status'] == 'one_stock_material_bound_mesh_row_unproved'
    print('Stock LWB typed target and material synthetic checks passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        main()
