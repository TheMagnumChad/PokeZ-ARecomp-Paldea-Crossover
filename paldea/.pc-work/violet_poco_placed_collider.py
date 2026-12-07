"""Project the three retained Poco collider labels and admit at most one placed terrain model."""

from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from hashlib import sha256
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_poco_lighthouse_arrival import new_complete_owners
from violet_poco_path_owner_delta import (IMAGE, INTERIOR, MAP, READ_COUNT, RUN, TRACE_CAP, TRACE_SHA, bounded,
                                          capture_cuts, extent, fingerprints, named_owners, read_control, require, trace_rows)
from violet_poco_terrain_bounds import HEIGHTFIELD, sealed_report
from violet_poco_terrain_collision import count_items, section_geometry
from violet_poco_terrain_root import flatten
from violet_poco_terrain_world_frame import ARRIVAL_SHA, LOG_SHA, live_points, retained_sources
from violet_scene_academy_collision import section_layout
from violet_scene_bedroom_render_closure import verify_source_index
from violet_scene_collision_tags import inspect_tagged
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv
from violet_scene_house_geometry_probe import LEGACY_SECTION, PRIMITIVE, decode_items
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


DELTA_SHA = '21a18cfea752c741afed506d6d8eabbed905adae7c896f39d8338f378e470cc3'
PROJECTION_SHA = '3fed257b71ef4cfa843cd9aa82693df330c76a7f2afd0502c2bb243c71dbeb19'
LIMIT = 1 << 20
MAX_PRIMITIVES = 2048
PRELOADED = (
    ('objects_un_collision04/objects_un_collision04_col.trcol', 924185664, 2656, 521),
    ('objects_un_collision05/objects_un_collision05_col.trcol', 266990480, 2784, 522),
    ('objects_un_t01collision01/objects_un_t01collision04_col.trcol', 184921952, 21920, 457),
)
MODEL = re.compile(r'arc/field_graphicterrain_model(?P<folder>objects_[a-z0-9_]{1,80})'
                   r'(?P<leaf>(?P=folder)(?:_[a-z0-9]+)*_col)\.trcol\.trpak')


def model_path(owner):
    match = MODEL.fullmatch(owner)
    if match:
        path = f'field_graphic/terrain_model/{match["folder"]}/{match["leaf"]}.trcol'
        require(flatten(path) == owner, 'poco_placed_collider_exact_path_grammar_changed')
        return path
    return None


def project(outside, interior, before_map, pairs, pre_continue):
    matched = (outside.keys() & before_map.keys()) - interior.keys()
    rows = []
    for key in sorted(matched):
        owner, start, end = key
        if not owner.casefold().endswith('.trcol.trpak'):
            continue
        older = extent(outside[key], start, end)
        map_read = extent(before_map[key], start, end)
        arrival = {kind: pair[key] for kind, pair in pairs.items() if key in pair}
        path = model_path(owner)
        admitted = (path is not None and 0 < end - start <= LIMIT and set(arrival) == {'fly', 'trail'}
                    and older['first_observer_ms'] > pre_continue
                    and all(run['indexed_prefix_read_bytes'] == end - start for run in (older, map_read)))
        rows.append({'owner': owner, 'archive_start': start, 'owner_size': end - start, 'retained': older,
                     'before_map': map_read, 'arrival_new_full_delivery': arrival, 'path_candidate': path,
                     'meets_decode_admission': admitted})
    return rows, len(matched)


def bounds_projection(sections, points):
    boxes = [tuple(zip(row['candidate_local_low'], row['candidate_local_high'])) for row in sections]
    xyz = [[min(box[axis][0] for box in boxes), max(box[axis][1] for box in boxes)] for axis in range(3)]

    def in_box(point, box, axes):
        return all(box[axis][0] <= point[axis] <= box[axis][1] for axis in axes)

    return {'as_stored_combined_section_bounds_xyz': xyz,
            'as_stored_combined_section_extents_xyz': [high - low for low, high in xyz],
            'trail_player_xz_within_any_section_as_stored': any(in_box(points[0], box, (0, 2)) for box in boxes),
            'trail_actor_xz_within_any_section_as_stored_count': sum(
                any(in_box(point, box, (0, 2)) for box in boxes) for point in points[1:]),
            'trail_player_xyz_within_any_section_as_stored': any(in_box(points[0], box, (0, 1, 2)) for box in boxes),
            'source_placement_or_trail_contact_verified': False}


def typed_shape(payload, *, points=None, budget=None):
    tags = inspect_tagged(payload)
    report = {'tag_tree_validated': tags['tag_tree_validated'], 'sdk_tokens': tags['sdk_tokens'],
              'compressed_mesh_writer_preflight_applicable': False}
    if not tags['tag_tree_validated'] or tags['sdk_tokens'] != ['20210100']:
        return report
    items, _ = decode_items(payload)
    counts = count_items(items)
    names = sorted({HEIGHTFIELD, LEGACY_SECTION, PRIMITIVE, 'hknpCompressedMeshShape'} |
                   {name for name in counts if name.startswith('hknp') and name.endswith('Shape')})
    report['relevant_typed_counts'] = {name: counts.get(name, 0) for name in names}
    sections = counts.get(LEGACY_SECTION, 0)
    if counts.get('hknpCompressedMeshShape') == 1 and 1 <= sections <= 64:
        layout = section_layout(payload, items, expected_sections=sections)
        report['section_stride_bytes'] = layout['section_stride_bytes']
        primitives = counts.get(PRIMITIVE, 0)
        report['compressed_mesh_writer_preflight_applicable'] = layout['section_stride_bytes'] == 96 and primitives > 0
        if points is not None and layout['section_stride_bytes'] == 96:
            report.update(bounds_projection(layout['sections'], points))
            if 0 < primitives <= MAX_PRIMITIVES:
                try:
                    geometry = section_geometry(payload, items, counts, layout, budget)
                except (KeyError, ValueError) as error:
                    budget.check()
                    report['geometry_reader_refusal'] = str(error) if re.fullmatch('[a-z0-9_]{4,100}', str(error)) else type(error).__name__
                else:
                    report.update(all_section_partitions_verified=geometry['all_section_partitions_verified'],
                                  geometry_status=geometry['geometry_status'],
                                  one_smallest_section=geometry.get('one_smallest_section'))
    return report


def decode_candidate(row, stamp):
    path, owner = row['path_candidate'], row['owner']
    key, size = fnv(path), row['owner_size']
    budget = _Budget()
    budget.deadline = monotonic() + 12
    owners = archive_members(IMAGE, stamp[0], {key}, budget)[key]
    if owners != [owner]:
        return {'status': 'exact_member_owner_withheld', 'catalogue_owner_count': len(owners)}
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(owner)) == (row['archive_start'], size), 'poco_placed_collider_owner_extent_changed')
        archive.read_pack(owner, maximum_width=size)
        entry, payload, refusal = read_member(archive, owner, key, LIMIT)
        require(set(archive.opened) == {owner} and archive.total_read == size, 'poco_placed_collider_exact_owner_limit_changed')
        if refusal:
            return {'status': 'bounded_member_decode_withheld', 'member': entry, 'reason': refusal, 'opened_packs': 1}
        require(0 < len(payload) == entry['decoded_size_declared'] <= LIMIT
                and entry['member_hash'] == f'{key:016x}', 'poco_placed_collider_exact_decoded_member_changed')
        return {'status': 'typed_shape_inspected', 'logical_path': path, 'member': entry,
                'opened_packs': 1, 'typed_shape': typed_shape(payload)}


def inspect():
    prior = sealed_report('paldea-violet-poco-path-owner-delta-01', DELTA_SHA)
    require(prior['exclusive_repeated_suffix_counts']['trcol'] == 3 and prior['pack_payloads_opened'] == 0,
            'poco_placed_collider_prior_projection_count_changed')
    arrival = sealed_report('paldea-violet-poco-lighthouse-arrival-01', ARRIVAL_SHA)
    paired = retained_sources()
    retained = fingerprints()
    raw, stat = bounded(RUN / 'romfs-reads.log', TRACE_CAP)
    require(sha256(raw).hexdigest() == TRACE_SHA, 'poco_placed_collider_retained_trace_changed')
    original = list(trace_rows(BytesIO(raw)))
    require(len(original) == READ_COUNT, 'poco_placed_collider_retained_trace_count_changed')
    cuts = capture_cuts(retained, stat)
    interior, _ = read_control(INTERIOR, retained)
    before_map, map_cut = read_control(MAP, retained)
    require((cuts[0], map_cut) == (prior['coarse_retained_pre_continue_cut_ms'], prior['coarse_pre_map_frame_cut_ms']),
            'poco_placed_collider_prior_coarse_cuts_changed')
    stamp = source_stamp(IMAGE)
    starts, names, size, _ = load_archive_index(IMAGE)
    catalogs = [named_owners(rows, starts, names, size, cut)[0]
                for rows, cut in ((original, cuts[2]), (interior, None), (before_map, map_cut))]
    pairs = {role: new_complete_owners(rows, (starts, names, size),
                                     arrival['bracket_observer_ms'][role][0], upper)
             for role, (rows, upper) in paired.items()}
    require(len(pairs['fly'].keys() & pairs['trail'].keys()) == arrival['both_brackets_new_complete_owner_count'],
            'poco_placed_collider_prior_arrival_intersection_changed')
    rows, count = project(*catalogs, pairs, cuts[0])
    require(len(rows) == 3 and count == prior['owners_absent_entire_interior_and_repeated_before_map'],
            'poco_placed_collider_exact_three_row_projection_changed')
    matches = [row for row in rows if row['meets_decode_admission']]
    decoded = decode_candidate(matches[0], stamp) if len(matches) == 1 else None
    require(source_stamp(IMAGE) == stamp, 'poco_placed_collider_private_source_changed')
    return {'kind': 'violet_poco_retained_placed_collider_projection', 'path_delta_sha256': DELTA_SHA,
            'lighthouse_arrival_sha256': ARRIVAL_SHA, 'projected_rows': rows, 'admitted_candidate_count': len(matches),
            'decoded_candidate': decoded, 'native_world_placement_or_contact_verified': False}


def inspect_preloaded():
    prior = sealed_report('paldea-violet-poco-placed-collider-01', PROJECTION_SHA)
    require((prior['kind'], prior['path_delta_sha256'], prior['lighthouse_arrival_sha256'])
            == ('violet_poco_retained_placed_collider_projection', DELTA_SHA, ARRIVAL_SHA)
            and prior['decoded_candidate'] is None and prior['admitted_candidate_count'] == 0
            and len(prior['projected_rows']) == 3, 'poco_preloaded_collider_prior_projection_changed')
    planned = {}
    for i, ((tail, at, width, ordinal), row) in enumerate(zip(PRELOADED, prior['projected_rows'], strict=True)):
        path = f'field_graphic/terrain_model/{tail}'
        require((row['owner'], row['archive_start'], row['owner_size']) == (flatten(path), at, width)
                and row['path_candidate'] == (path if i < 2 else None) and row['arrival_new_full_delivery'] == {}
                and all((row[role]['first_read_ordinal'], row[role]['read_count'], row[role]['exact_start_reads'],
                         row[role]['indexed_prefix_read_bytes'], row[role]['indexed_interval_bytes'])
                        == (ordinal, 1, 1, width, width) for role in ('retained', 'before_map')),
                'poco_preloaded_collider_exact_original_delivery_changed')
        planned[fnv(path)] = (path, row['owner'], at, width, ordinal)
    require(len(planned) == 3, 'poco_preloaded_collider_path_key_collision')
    verify_source_index()
    points = live_points()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 20
    catalogue = archive_members(IMAGE, stamp[0], set(planned), budget)
    reports, read_total = [], 0
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        for key, (path, owner, at, width, ordinal) in planned.items():
            report = {'logical_path_candidate': path, 'owner': owner, 'full_original_read_ordinal': ordinal,
                      'unique_expected_catalogue_owner': catalogue[key] == [owner]}
            reports.append(report)
            if not report['unique_expected_catalogue_owner']:
                report['decode_status'] = 'withheld_unproved_exact_owner'
                continue
            require(archive.packs.get(fnv(owner)) == (at, width), 'poco_preloaded_collider_pack_extent_changed')
            archive.read_pack(owner, maximum_width=width)
            read_total += width
            entry, payload, refused = read_member(archive, owner, key, LIMIT)
            report.update(member=entry, decode_status=refused or 'decoded')
            if refused:
                continue
            require(0 < len(payload) == entry['decoded_size_declared'] <= LIMIT
                    and entry['member_hash'] == f'{key:016x}', 'poco_preloaded_collider_exact_member_changed')
            try:
                report['typed_shape'] = typed_shape(payload, points=points, budget=budget)
            except (KeyError, ValueError) as error:
                budget.check()
                report['typed_shape_refusal'] = str(error) if re.fullmatch('[a-z0-9_]{4,100}', str(error)) else type(error).__name__
        require(archive.total_read == read_total <= sum(row[2] for row in PRELOADED)
                and set(archive.opened) == {row['owner'] for row in reports if row['unique_expected_catalogue_owner']},
                'poco_preloaded_collider_exact_owner_limit_changed')
    require(source_stamp(IMAGE) == stamp, 'poco_preloaded_collider_source_changed')
    return {'kind': 'violet_poco_preloaded_collider_shapes', 'projection_sha256': PROJECTION_SHA,
            'trail_positions_receipt_sha256': LOG_SHA, 'exact_candidate_rows': reports,
            'pack_bytes_read': read_total, 'native_world_placement_or_contact_verified': False}


def self_test():
    path = 'field_graphic/terrain_model/objects_un_c01collision01/objects_un_c01collision01_01_col.trcol'
    owner, start, end = key = (flatten(path), 16, 32)
    assert model_path(owner) == path and model_path('arc/terrain00.trcol.trpak') is None
    outside = {key: [(start, end, 15, 1)]}
    pairs = dict.fromkeys(('fly', 'trail'), {key: {'indexed_prefix_read_bytes': 16}})
    assert project(outside, {}, outside, pairs, 10)[0][0]['meets_decode_admission']
    assert not project(outside, {}, outside, {'fly': pairs['fly'], 'trail': {}}, 10)[0][0]['meets_decode_admission']
    assert not project(outside, {}, outside, pairs, 20)[0][0]['meets_decode_admission']
    assert project(outside, outside, outside, pairs, 10) == ([], 0)
    box = {'candidate_local_low': (0, 0, 0), 'candidate_local_high': (10, 1, 10)}
    bounds = bounds_projection([box], [(2, 4, 3), (4, .5, 2), (20, .5, 10)])
    assert bounds['trail_player_xz_within_any_section_as_stored'] and not bounds['trail_player_xyz_within_any_section_as_stored']
    assert bounds['trail_actor_xz_within_any_section_as_stored_count'] == 1 and bounds['as_stored_combined_section_extents_xyz'] == [10, 1, 10]
    print('Synthetic exact path, arrival admission and untransformed coordinate projection checks passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--preloaded', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps(inspect_preloaded() if args.preloaded else inspect(), allow_nan=False), flush=True)
