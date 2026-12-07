"""Check whether the stock city barefeet part supplies the skin exposed by donor shorts."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from math import hypot, isfinite
from pathlib import PurePosixPath
import struct
from time import monotonic

from story_avatar_model_probe import MEMBER_CAP, descriptor_refs, directory_refs, exact_path
from story_avatar_native_lwb_trace import CATALOG_SHA, RUN, SHARED_SHA, TRACE_SHA, admitted_stock_reads
from story_avatar_skin_probe import BUFFER_CAP, declared_row_layout
from story_avatar_uniform_trace import bounded, pinned
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_house_material_stage import read_text_field
from violet_scene_house_mesh_bounds_probe import normal, read_pairs, stream_layout
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_station_asset_identity import member_coverage
from za_native_trace_packs import INPUT, PACK_ARCHIVE, PRIVATE, trace_rows


FIT_RUN = 'paldea-story-avatar-violet-uniform-bottoms-fit-probe-01'
FIT_SHA = '054171d7c883c98782f816cb874127fcb4aa948d59ff70d646bd845563f84062'
PACK = 'arc/ik_charamodel_pcp0_lgw0000_00_barefeetp0_lgw0000_00.trmdl.trpak'
LEAF = 'p0_lgw0000_00.trmdl'
PACK_LIMIT = 1256608


def admission():
    fit = pinned(PRIVATE / 'runs' / FIT_RUN / 'child.log', FIT_SHA)
    shapes = fit['extent_comparison']
    donor_y = shapes['donor_extent_xyz'][1]
    belt, hole, pants = shapes['stock_targets']
    native_y = pants['stock_extent_xyz'][1]
    if (fit['kind'] != 'violet_bottoms_to_named_za_pants_extent_probe'
            or [row['stock_mesh_name'] for row in (belt, hole, pants)]
            != ['lwb_belt_mesh_shape', 'lwb_pantshole_mesh_shape', 'lwb_pants_mesh_shape']
            or not native_y[0] < donor_y[0] < donor_y[1] < native_y[1]
            or min(belt['signed_extent_overlap_xyz']) >= 0 or min(hole['signed_extent_overlap_xyz']) >= 0):
        raise ValueError('Expected the measured shorts gaps to both retained stock accessory rows')
    shared = pinned(INPUT / 'story-avatar-shared-trace-02.json', SHARED_SHA)
    candidate, = [r for r in shared['shared_candidate_samples']['pc_part'] if r['part_code'] == 'lgw']
    catalogue = pinned(INPUT / 'story-avatar-asset-catalog-02.json', CATALOG_SHA)
    named, = [r for r in catalogue['titles']['za']['pc_wardrobe_prefix']['sample'] if r['pack'] == PACK]
    if (shared['shared_pc_part_counts_by_kind']['lgw'] != {'trmdl': 1}
            or (candidate['pack'], candidate['opening_exact_start_reads'], candidate['reload_exact_start_reads'])
            != (PACK, 3, 1) or named['opening_first_ms'] != 3337):
        raise ValueError('Expected the sole shared named stock barefeet model candidate')
    admitted_stock_reads()
    raw, _ = bounded(PRIVATE / 'unified-za-qa' / RUN / 'romfs-reads.log', 256 * 1024)
    if sha256(raw).hexdigest() != TRACE_SHA:
        raise ValueError('Retained stock city trace changed')
    reads = [(i, a, a + size, time) for i, (subject, a, size, time) in enumerate(trace_rows(BytesIO(raw)), 1)
             if subject == PACK_ARCHIVE.encode() and size]
    return {'calf_y': [native_y[0], donor_y[0]], 'waist_y': [donor_y[1], native_y[1]]}, reads


def owned(archive, logical, key, reads, cap):
    proof = member_coverage(archive, PACK, logical, reads)
    if not proof:
        raise ValueError('Stock barefeet member lacks exact encoded coverage')
    member, data, error = read_member(archive, PACK, key, cap)
    if error or data is None or proof['encoded_size'] != member['encoded_bytes']:
        raise ValueError('Stock barefeet member exact decode changed')
    return {'logical_path': logical, 'archive_member': member, 'native_encoded_member_coverage': proof}, data


def side_triangles(indices, positions):
    ranges = {side: [] for side in ('negative_x', 'positive_x')}
    for offset in range(0, len(indices), 3):
        points = tuple(positions[i] for i in indices[offset:offset + 3])
        if hypot(*normal(*points)) <= 1e-10:
            continue
        x, y, _ = zip(*points)
        if max(x) <= 0 and min(x) < 0:
            ranges['negative_x'].append((min(y), max(y)))
        if min(x) >= 0 and max(x) > 0:
            ranges['positive_x'].append((min(y), max(y)))
    return ranges


def gaps(intervals, lower, upper):
    missing, last = [], lower
    for a, b in sorted(intervals):
        if a >= upper:
            break
        if b <= last:
            continue
        if a > last:
            missing.append([last, a])
        last = max(last, b)
        if last >= upper:
            break
    if last < upper:
        missing.append([last, upper])
    return missing


def geometry_rows(mesh, buffer, literal, budget):
    reader = _Reader(memoryview(mesh), budget)
    targets = reader.root.vector(1, 4, required=True)
    pairs = read_pairs(mesh, buffer, budget, expected=len(targets), buffer_name=literal.encode('ascii'),
                       stream_limit=BUFFER_CAP)
    for target, (name, parts, streams) in zip(targets, pairs):
        stride, attrs = declared_row_layout(reader.table(target))
        layouts = [value for slot in (0, 1) for width in (2, 4)
                   if (value := stream_layout(parts, streams, slot, width)) and value[2] == stride]
        pos = [row for row in attrs if (row['attribute_id'], row['attribute_instance']) == (1, 0)]
        if len(layouts) != 1 or len(pos) != 1 or (pos[0]['format_id'], pos[0]['span_to_next_attribute']) != (51, 12):
            raise ValueError('Stock barefeet has no unique position/index declaration')
        ids, data, _, ranges = layouts[0]
        points = {i: struct.unpack_from('<3f', data, i * stride + pos[0]['offset']) for i in set(ids)}
        if not all(isfinite(v) and abs(v) < 500 for point in points.values() for v in point):
            raise ValueError('Stock barefeet coordinates exceed bounded player geometry')
        yield name, ids, points, ranges


def measure(mesh, buffer, literal, bands, budget):
    surfaces = {'negative_x': [], 'positive_x': []}
    result = []
    for name, ids, points, parts in geometry_rows(mesh, buffer, literal, budget):
        for side, ranges in side_triangles(ids, points).items():
            surfaces[side].extend(ranges)
        result.append({'mesh_name': name.decode('ascii'), 'materials': sorted({m.decode('ascii') for _, _, m in parts}),
                       'indexed_vertices': len(points), 'position_extents_xyz': [
                           [min(axis), max(axis)] for axis in zip(*points.values())]})
    missing = {label: {side: gaps(intervals, *band) for side, intervals in surfaces.items()}
               for label, band in bands.items()}
    return {'mesh_rows': result, 'exposure_bands': bands, 'missing_non_degenerate_triangle_y_ranges': missing,
            'barefeet_mesh_spans_both_calves': not any(missing['calf_y'].values())}


def main():
    bands, reads = admission()
    image = INPUT / 'za/romfs.bin'
    before, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 17
    report = {'kind': 'za_stock_barefeet_shorts_exposure_probe', 'stock_run': RUN, 'pack': PACK,
              'fit_receipt_sha256': FIT_SHA, 'source_body_surface_continuity_or_visibility_verified': False,
              'bind_pose_alignment_verified': False}
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        start, width = archive.packs[fnv(PACK)]
        exact = [row for row in reads if row[1:3] == (start, start + width)]
        if not exact or not 0 < width <= PACK_LIMIT:
            report.update(status='no_bounded_exact_stock_barefeet_pack_read', decoded_members=0)
        else:
            _, _, members = archive.read_pack(PACK, maximum_width=width)
            root, key = exact_path(PACK, LEAF, members, budget)
            if archive_members(image, before[0], {key}, budget) != {key: [PACK]}:
                raise ValueError('Stock barefeet model root owner ambiguous')
            model, payload = owned(archive, root, key, exact, MEMBER_CAP)
            shape, refs = descriptor_refs(payload, root, budget)
            report.update(model=model, model_mesh_reference_count=shape['mesh_reference_count'])
            if shape['mesh_reference_count'] == 0:
                report.update(status='stock_barefeet_model_has_no_mesh', decoded_members=1)
            else:
                mesh_candidate = PurePosixPath(root).with_suffix('.trmsh')
                query, = [q for q in refs if q['literal'] == mesh_candidate.name and q['evidence'] == 'mesh_vector']
                owners = archive_members(image, before[0], {fnv(p) for p in query['paths']}, budget)
                resolved, = directory_refs([query], owners)['exact_reference_owners']
                if resolved['owner_pack'] != PACK or resolved['logical_path'] != mesh_candidate.as_posix():
                    raise ValueError('Stock barefeet first mesh owner ambiguous')
                mesh, mesh_bytes = owned(archive, resolved['logical_path'], int(resolved['member_hash'], 16), exact, MEMBER_CAP)
                literal = read_text_field(_Reader(memoryview(mesh_bytes), budget).root, 2)[2].decode('ascii')
                sibling = mesh_candidate.with_suffix('.trmbf')
                checks = {fnv(sibling.as_posix()): [PACK], fnv(literal): []}
                if literal != sibling.name or archive_members(image, before[0], checks, budget) != checks:
                    raise ValueError('Expected one exact stock barefeet primary buffer')
                buffer, buffer_bytes = owned(archive, sibling.as_posix(), fnv(sibling.as_posix()), exact, BUFFER_CAP)
                report.update(status='stock_barefeet_exposure_measured', mesh=mesh, buffer=buffer,
                              diagnostic=measure(mesh_bytes, buffer_bytes, literal, bands, budget), decoded_members=3)
            if set(archive.opened) != {PACK} or archive.total_read != width:
                raise ValueError('Stock barefeet probe opened an unrelated pack')
    if source_stamp(image) != before:
        raise ValueError('Native source image changed during shorts exposure probe')
    body = json.dumps(report, separators=(',', ':'), allow_nan=False)
    if len(body.encode('utf-8')) > 32 * 1024:
        raise ValueError('Stock barefeet exposure metadata exceeds its bound')
    print(body, flush=True)


def self_test():
    p = {0: (-1, .1, 0), 1: (-1, .5, 0), 2: (-.5, .2, 0),
         3: (1, .2, 0), 4: (.5, .3, 0), 5: (1, .4, 0)}
    result = side_triangles([0, 1, 2, 3, 4, 5], p)
    assert gaps(result['negative_x'], .17, .44) == []
    assert gaps(result['positive_x'], .17, .44) == [[.17, .2], [.4, .44]]
    assert gaps([(.1, .2), (.2, .3), (.3, .5)], .17, .44) == []
    print('Native leg exposure positive and gap controls passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        main()
