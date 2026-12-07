"""Resolve the reviewed original Violet lobby entry with archive index metadata only."""

from hashlib import sha256
import json
import os
import re

from violet_mesagoza_arrival_owners import PART_NAME, SCENE_NAME, read_replay
from violet_opening_yard_owners import overlap_count
from violet_poco_path_owner_delta import extent, frame_stamp, named_owners
from violet_scene_academy_owner_probe import OWNER, ROOM
from violet_scene_academy_parent_probe import PACK_WIDTH, known_members
from violet_scene_enrollment_attribution import (IMAGE, PACK_ARCHIVE, PROBE, STOCK_BUILD_ID, bounded,
                                                 capture_name, json_input, require, select_cuts)
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


OUTER = 'bedroom-route-academy-lobby-entry-01'
INNER = 'bedroom-route-academy-lobby-entry-02'
CHECKPOINT = 'bedroom-route-supplied-main-courtyard-save-01'
CHECKPOINT_SHA = '5b9c1f4faa1b104ef93ca9b9e6a2f6e8da56d3f8cb70d38ef43940997a23abbb'
OUTER_SHA = 'bc879c16218576f01db529d19bee5126fd204a507739b568554424bdc220f243'
INNER_SHA = 'c3185d1e6f2b1227988ad23fc98a5c30fca4714a96c7c313f871510ed4071581'
OUTSIDE, BLACK, LOBBY = 7680, 8080, 8480
OUTER_FRAME = '8d4b4bbcc6bfc9cd3128ab537694373e5a2442ac3ec73ac9512019954908b058'
INNER_FRAMES = {OUTSIDE: '1bf7bf7082c023f219250cc87015fa04f2b9e4c0f223398af1453d173893ecbd',
                BLACK: '61ab2f653a73d0aa1634b405c4fa57906cdff49670e1c051121ff33aa59be97f',
                LOBBY: '846a14580fe251136501fdc6a1b408bdca6c234a41658e80dee0e7c9a03169ec'}
PREFIX = ['2100 A 10', '3900 RSTICK 24000 0 36', '4550 LSTICK 0 28000 150',
          '5700 RSTICK 24000 0 6', '6050 LSTICK 0 28500 540', '6750 A 10']
EXTENSION = ['7760 LSTICK 0 28500 500', '8420 A 10']
EXACT_LOBBY = (1185, 7_511_800_992, PACK_WIDTH, 138_914)
DOOR_NAME = re.compile(r'arc/(?:world|field)[a-z0-9_/]{0,160}(?:entrance|door|map_?change|warp|transition|trigger)'
                       r'[a-z0-9_/]{0,48}\.(?:trscn|trwld|imap|trins|trsot|trtml|tranm|bin|bfbs)\.trpak')
REPORT_LIMIT = 16


def reviewed_pair():
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True), 'academy_lobby_stock_probe_changed')
    checkpoint_raw, _ = bounded(PROBE / 'qa' / CHECKPOINT / 'receipt.json', 64 * 1024)
    require(sha256(checkpoint_raw).hexdigest() == CHECKPOINT_SHA, 'academy_lobby_courtyard_seed_receipt_changed')
    exterior_root, exterior, held, _ = read_replay(OUTER, OUTER_SHA, PREFIX, probe, checkpoint=CHECKPOINT)
    lobby_root, lobby, entered, trace_stat = read_replay(INNER, INNER_SHA, PREFIX + EXTENSION, probe, checkpoint=CHECKPOINT)
    baseline = lobby['baseline']
    inputs = lobby['observed_inputs']
    require((baseline['run'], baseline['receipt_sha256'], baseline['frame'], baseline['frame_sha256'], baseline['checkpoint'])
            == (OUTER, OUTER_SHA, OUTSIDE, OUTER_FRAME, CHECKPOINT)
            and exterior['bound_sha256'] == lobby['bound_sha256']
            and inputs[:-2] == exterior['observed_inputs']
            and inputs[-2:] == [{'input': 'LSTICK 0 28500', 'tick': 7760, 'present': 7760},
                                 {'input': 'A', 'tick': 8420, 'present': 8420}]
            and OUTSIDE < inputs[-2]['present'] < BLACK < inputs[-1]['present'] < LOBBY,
            'academy_lobby_exact_input_or_seed_pair_changed')
    frame_stamp(exterior_root, exterior, (capture_name(OUTSIDE), OUTER_FRAME))
    stamps = {frame: frame_stamp(lobby_root, lobby, (capture_name(frame), digest)) for frame, digest in INNER_FRAMES.items()}
    birth = getattr(trace_stat, 'st_birthtime_ns', trace_stat.st_ctime_ns if os.name == 'nt' else None)
    cuts = select_cuts(list(INNER_FRAMES), stamps, birth, None, OUTSIDE)
    return exterior, lobby, held, entered, cuts


def counts_at_boundary(held, entered, starts, names, length, cuts):
    outside, black, visible = cuts
    inspect, trace_counts = named_owners(entered, starts, names, length, visible)
    require(all(start + width <= length for _, start, width, _ in held), 'academy_lobby_held_trace_extent_changed')
    exterior = [(i, start, width, ms) for i, (_, start, width, ms) in enumerate(held, 1)]
    early = [(i, start, width, ms) for i, (_, start, width, ms) in enumerate(entered, 1) if ms <= outside]
    list_rows = {'first_seen_after_outside': [], 'seen_before_entry': []}
    observed = None
    new_complete = 0
    for (name, start, stop), group in inspect.items():
        after = [row for row in group if row[2] > outside]
        window = extent(after, start, stop) if after else None
        full = window is not None and window['indexed_prefix_read_bytes'] == stop - start
        relevant = bool(name == OWNER or SCENE_NAME.fullmatch(name) or PART_NAME.fullmatch(name) or DOOR_NAME.fullmatch(name))
        if not (relevant or full):
            continue
        outer_hits = overlap_count(exterior, start, stop)
        inner_early_hits = overlap_count(early, start, stop)
        new = not (outer_hits or inner_early_hits)
        if full and new:
            new_complete += 1
        if not relevant:
            continue
        row = {'owner': name, 'archive_interval_start': start, 'archive_interval_bytes': stop - start,
               'outer_control_overlaps': outer_hits, 'inner_pre_entry_overlaps': inner_early_hits,
               'outdoor_to_lobby_complete_interval': full,
               'entry_window_coverage': window,
               'exact_whole_reads_before_black': [i for lo, hi, ms, i in after if (lo, hi) == (start, stop) and ms <= black]}
        if name == OWNER:
            ordinal, expected_start, width, ms = EXACT_LOBBY
            require((start, stop - start) == (expected_start, width) and full and new
                    and (start, stop, ms, ordinal) in after and outside < ms <= black,
                    'academy_lobby_known_100384_byte_owner_or_first_request_changed')
            observed = row
        if new and full:
            list_rows['first_seen_after_outside'].append(row)
        elif not new and (full or ROOM in name):
            list_rows['seen_before_entry'].append(row)
    require(observed is not None, 'academy_lobby_exact_preverified_owner_not_observed')
    for rows in list_rows.values():
        rows.sort(key=lambda row: (row['entry_window_coverage'] is None,
                                   row['entry_window_coverage']['first_read_ordinal'] if row['entry_window_coverage'] else 0,
                                   row['owner']))
    return {'exact_preverified_lobby_owner': observed, 'new_complete_named_owner_count': new_complete,
            'scene_map_or_door_owner_counts': {key: len(rows) for key, rows in list_rows.items()},
            'scene_map_or_door_owner_samples': {key: rows[:REPORT_LIMIT] for key, rows in list_rows.items()},
            'inner_trace_join_counts': trace_counts}


def main():
    exterior, lobby, held, entered, cuts = reviewed_pair()
    exact = known_members()
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == lobby['bound_sha256']['source_romfs_index'], 'academy_lobby_source_index_changed')
    before = source_stamp(IMAGE)
    starts, names, length, _ = load_archive_index(IMAGE)
    report = counts_at_boundary(held, entered, starts, names, length, cuts)
    require(source_stamp(IMAGE) == before, 'academy_lobby_original_romfs_changed')
    report.update(reviewed_input_and_frame_order=[OUTSIDE, 7760, BLACK, 8420, LOBBY],
                  coarse_capture_ms=cuts, time_basis='approximate trace creation to PNG write',
                  known_lobby_member_receipt_count=len(exact),
                  outer_trace_sha256=exterior['archive_trace']['trace_sha256'], inner_trace_sha256=lobby['archive_trace']['trace_sha256'],
                  active_room_variant_or_door_selector_verified=False, pack_payloads_opened=0)
    print(json.dumps(report, indent=2, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
