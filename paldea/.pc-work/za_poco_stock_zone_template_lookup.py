"""Locate the one governed stock wild-zone template and its first numbered peer."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from time import monotonic

from story_avatar_player_schema import OPENING, PLAYER, PLAYER_PACK, PLAYER_SHA
from violet_scene_dependencies import index_romfs
from za_native_fletchling_parameter_delivery import CONTROLS_BY_RUN
from za_native_instance_owner_inventory import coverage
from za_native_station_asset_identity import covered_member, member_coverage
from za_native_station_profile_diff import bounded_bytes
from za_native_station_third_consent_trace import archive_ranges, history
from za_poco_stock_wild_instance import NAME, VOLUME_SHA
from za_poco_t1_activation_scene import OUTDOOR_RUN, POCO_PINS
from za_poco_t1_field_activation_edges import (
    Archive, IMAGE, PACK_LIMIT, _Budget, fnv, index_paths, released_report, source_stamp,
)


INSTANCE_JOB = 'paldea-za-poco-stock-wild-instance-01'
INSTANCE_SHA = '05de3fdc673117868c99498082c1699d81a120c5dc2204f5e956903eb19cb030'
PLAYER_REPORT = IMAGE.parent.parent / 'story-avatar-player-template-01.json'
PLAYER_REPORT_SHA = '2f13fdd55e9c9a512e3bc03ddadbfe85c388a7411243edb38e9281b5755787d7'
PATH = 'world/ik_obj_template/field/zone/Zone_ground_Object_/Zone_ground_Object.trsot'
PATHS = (PATH, PATH.removesuffix('.trsot') + '_0.trsot')


def admission():
    instance = released_report(INSTANCE_JOB, INSTANCE_SHA)
    if (instance['kind'] != 'za_stock_named_wild_volume_instance_witness'
            or instance['wild_volume_receipt_sha256'] != VOLUME_SHA or instance['template_name'] != NAME
            or instance['governed_slot_2_resource'] != PATH or instance['indexed_owners']
            or not all(instance[field] is True for field in ('slot_2_bounded_string_present',
                                                             'slot_4_exact_scene_object_label',
                                                             'exact_nested_storage_shape_matches_hotel_instance'))):
        raise ValueError('The exact stock wild template pointer or base archive negative changed')
    raw = bounded_bytes(PLAYER_REPORT, 8 << 10)
    if sha256(raw).hexdigest() != PLAYER_REPORT_SHA:
        raise ValueError('The sealed same-title numbered template precedent changed')
    player = json.loads(raw)
    member = player['archive_member']
    if (player['logical_path'] != PLAYER or not PLAYER.endswith('/Player_/Player_0.trsot')
            or player['opening_run'] != OPENING or player['source_unchanged'] is not True
            or (member['pack'], member['member_hash'], member['decoded_sha256'])
            != (PLAYER_PACK, f'{fnv(PLAYER):016x}', PLAYER_SHA)
            or not player['exact_encoded_member_read']['baseline_reads']):
        raise ValueError('The exact native numbered template precedent changed')


def exact_loose_reads(rows, path, size=None):
    target = path.encode('ascii')
    reads = [(ordinal, offset, offset + width, ms)
             for ordinal, (name, offset, width, ms) in enumerate(rows, 1) if name == target and width]
    valid = [row for row in reads if size is not None and row[2] <= size]
    return {'path_read_count': len(reads), 'complete_file_coverage': covered_member(valid, 0, size) if valid else []}


def inspect_path(path, owners, loose, traces, archive):
    loose_reads = {run: exact_loose_reads(rows, path, loose['size'] if loose else None)
                   for run, rows in traces.items()}
    row = {'logical_path': path, 'member_key': f'{fnv(path):016x}', 'loose_file_bytes': loose['size'] if loose else None,
           'exact_loose_path_reads': loose_reads, 'catalogue_owners': owners}
    if loose:
        return dict(row, status='archive_and_loose_owner_ambiguous' if owners else 'exact_loose_romfs_owner')
    if not owners:
        return dict(row, status='exact_original_path_missing')
    owner, = owners
    start, width = archive.packs[fnv(owner)]
    reads = {run: archive_ranges(raw) for run, raw in traces.items()}
    if any(hi > archive.end - archive.start for ranges in reads.values() for _, _, hi, _ in ranges):
        raise ValueError('A retained request exceeds the verified original archive extent')
    pack = {run: coverage(ranges, start, start + width) for run, ranges in reads.items()}
    row.update(archive_owner_span=[start, width], archive_owner_coverage=pack)
    if not any(item['overlap_count'] for item in pack.values()):
        return dict(row, status='exact_indexed_owner_has_no_native_overlap')
    if not 0 < width <= PACK_LIMIT:
        return dict(row, status='exact_indexed_owner_exceeds_member_metadata_read_bound')
    _, _, members = archive.read_pack(owner, maximum_width=PACK_LIMIT)
    if fnv(path) not in members:
        raise ValueError('The exact template catalogue and archive member metadata disagree')
    return dict(row, status='exact_archive_member_span_checked',
                complete_encoded_member_coverage={run: member_coverage(archive, owner, path, ranges)
                                                  for run, ranges in reads.items()})


def probe():
    admission()
    pins = {OUTDOOR_RUN: POCO_PINS, **CONTROLS_BY_RUN}
    traces = {run: history(run, pin, authored_prefix='unified-za-')[1] for run, pin in pins.items()}
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 22
    index, owners = index_paths(PATHS, stamp, budget)
    if index[fnv(PATH)] or len(owners) > 1:
        raise ValueError('The sealed template base negative or the one-owner scope changed')
    loose = {entry['path']: entry for entry in index_romfs(IMAGE) if entry['path'] in PATHS}
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if any(fnv(owner) not in archive.packs for owner in owners):
            raise ValueError('The exact archive catalogue owner is absent from the original index')
        rows = [inspect_path(path, index[fnv(path)], loose.get(path), traces, archive) for path in PATHS]
        if set(archive.opened) - owners or archive.total_read > PACK_LIMIT:
            raise ValueError('The exact template owner metadata read scope grew')
    if source_stamp(IMAGE) != stamp:
        raise ValueError('The original image changed during the template lookup')
    return {'kind': 'za_stock_zone_ground_template_lookup', 'instance_report_sha256': INSTANCE_SHA,
            'numbered_convention_report_sha256': PLAYER_REPORT_SHA, 'templates': rows,
            'original_owner_metadata_packs_opened': len(archive.opened), 'decoded_members': 0,
            'runtime_template_or_collision_registration_verified': False, 'game_payload_emitted': False}


def self_test():
    name = PATH.encode('ascii')
    rows = [(name.lower(), 0, 8, 3), (name, 0, 4, 4), (name, 4, 4, 5)]
    assert exact_loose_reads(rows[:2], PATH, 8) == {'path_read_count': 1, 'complete_file_coverage': []}
    complete = exact_loose_reads(rows, PATH, 8)
    assert complete['path_read_count'] == 2
    assert [row['ordinal'] for row in complete['complete_file_coverage']] == [2, 3]
    assert exact_loose_reads(rows, PATHS[1], 8)['path_read_count'] == 0
    print('Exact loose path, partial coverage and wrong alias synthetic checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
