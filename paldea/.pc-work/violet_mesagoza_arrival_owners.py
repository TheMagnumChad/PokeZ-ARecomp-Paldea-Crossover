"""Compare Violet Fly hold and the South Province outdoor arrival using index metadata."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_opening_yard_owners import overlap_count
from violet_poco_path_owner_delta import extent, frame_stamp, named_owners
from violet_scene_enrollment_attribution import (HEX, IMAGE, PACK_ARCHIVE, PRIVATE, PROBE, STOCK_BUILD_ID, VIOLET,
                                                 bounded, capture_name, json_input, require, select_cuts, trace_rows)
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


HOLD = 'bedroom-route-supplied-main-mesagoza-01'
ARRIVAL = 'bedroom-route-supplied-main-mesagoza-arrive-01'
CHECKPOINT = 'violet-reference-supplied-main-01'
PREVIEW = 7380
CONFIRM_TICK = 7540
PREFIX = ['2100 A 10', '4210 Y 10', '4600 RCLICK 10', '5250 LSTICK -4000 24000 17', '5880 A 10', '6810 A 10']
TRACE_LIMIT = 256 * 1024
OWNER_LIMIT = 12
SCENE_NAME = re.compile(r'arc/(?:world/?scene|world/?map)[a-z0-9_/]{1,160}\.(?:trscn|trwld|imap)\.trpak')
PART_NAME = re.compile(r'arc/world/?scene/?parts/?field[a-z0-9_/]{1,160}\.trscn\.trpak')


def read_replay(label, digest, script, probe, *, checkpoint=CHECKPOINT):
    root = PROBE / 'qa' / label
    raw, _ = bounded(root / 'receipt.json', 64 * 1024)
    require(sha256(raw).hexdigest() == digest, 'mesagoza_reviewed_native_receipt_changed')
    replay = json.loads(raw)
    job = 'paldea-violet-reference-' + label.removeprefix('bedroom-route-')
    slot = json_input(PRIVATE / 'runs' / job / 'profile.json')
    seed_confirmed = (replay.get('fresh_copy_of_supplied_main') is True if checkpoint == CHECKPOINT
                      else replay.get('fresh_private_profile') is False)
    require((slot['label'], slot['status'], slot['exit_code']) == (job, 'passed', 0)
            and slot['lease_released'] is True and slot['all_children_exited'] is True
            and (replay['kind'], replay['checkpoint'], replay['launcher_build'])
            == ('violet_native_reference_bedroom_route', checkpoint, STOCK_BUILD_ID)
            and seed_confirmed
            and replay['global_input_or_desktop_switch'] is False
            and all(replay.get(key) is True for key in ('passed', 'complete_capture_series', 'script_unchanged',
                    'hardware_input_disabled', 'source_checkpoint_unchanged', 'romfs_index_verified',
                    'romfs_mounted', 'romfs_stamp_unchanged', 'bound_files_unchanged'))
            and tuple(map(Path, replay['launch_command'][::2])) == (PROBE / 'totk.exe', VIOLET / 'exefs', IMAGE.parent, root / 'profile')
            and replay['launch_command'][1::2] == ['--exefs', '--romfs', '--profile']
            and replay['scheduled_inputs'] == script, 'mesagoza_native_completion_or_script_changed')
    trace = replay['archive_trace']
    data, stat = bounded(root / 'romfs-reads.log', TRACE_LIMIT)
    rows = list(trace_rows(BytesIO(data)))
    require(sha256(data).hexdigest() == trace['trace_sha256'] and trace['probe_sha256'] == probe['probe_sha256']
            and 0 < len(rows) == trace['successful_reads'] <= 4096 and len(rows) < probe['max_rows']
            and all(subject == PACK_ARCHIVE.encode('ascii') and width > 0 for subject, _, width, _ in rows),
            'mesagoza_exact_archive_trace_changed')
    return root, replay, rows, stat


def arrival_owners(arrival, held, starts, names, width, lower, upper):
    owners, counts = named_owners(arrival, starts, names, width, upper)
    require(all(start + size <= width for _, start, size, _ in held), 'mesagoza_held_extent_outside_indexed_archive')
    control = [(ordinal, start, size, ms) for ordinal, (_, start, size, ms)
               in enumerate(held + [row for row in arrival if row[3] <= lower], 1)]
    roots, parts, complete = [], [], 0
    for (owner, start, end), group in owners.items():
        window = [row for row in group if row[2] > lower]
        if not window or overlap_count(control, start, end):
            continue
        observed = extent(window, start, end)
        if observed['indexed_prefix_read_bytes'] != end - start:
            continue
        complete += 1
        if PART_NAME.fullmatch(owner):
            parts.append({'owner': owner, 'archive_interval_start': start, **observed})
        elif SCENE_NAME.fullmatch(owner):
            roots.append({'owner': owner, 'archive_interval_start': start, **observed})
    for rows in (roots, parts):
        rows.sort(key=lambda row: (row['first_read_ordinal'], row['owner']))
    return {'arrival_only_complete_owner_count': complete, 'arrived_window_join_counts': counts,
            'world_scene_or_map_name_count': len(roots), 'world_scene_or_map_names': roots[:OWNER_LIMIT],
            'field_scene_part_name_count': len(parts), 'field_scene_part_names': parts[:OWNER_LIMIT]}


def main():
    parser = ArgumentParser(description=__doc__)
    for key in ('hold-receipt-sha256', 'arrival-receipt-sha256', 'reviewed-fly-menu-sha256', 'reviewed-arrival-sha256'):
        parser.add_argument('--' + key, required=True)
    parser.add_argument('--reviewed-arrival-frame', required=True, type=int)
    args = parser.parse_args()
    reviewed = args.reviewed_arrival_frame
    require(reviewed in range(7780, 10181, 400) and all(HEX.fullmatch(value) for key, value in vars(args).items()
            if key.endswith('sha256')), 'mesagoza_reviewed_flight_and_arrival_witness_required')
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True), 'mesagoza_stock_probe_changed')
    held_root, held, held_rows, _ = read_replay(HOLD, args.hold_receipt_sha256, PREFIX, probe)
    arrived_root, arrived, arrived_rows, trace_stat = read_replay(
        ARRIVAL, args.arrival_receipt_sha256, PREFIX + [f'{CONFIRM_TICK} A 10'], probe)
    baseline = arrived['baseline']
    last_press = arrived['observed_inputs'][-1]
    require((baseline['run'], baseline['receipt_sha256'], baseline['frame'], baseline['frame_sha256'])
            == (HOLD, args.hold_receipt_sha256, PREVIEW, args.reviewed_fly_menu_sha256)
            and arrived['bound_sha256'] == held['bound_sha256']
            and {key: arrived[key] for key in ('supplied_seed_receipt_sha256', 'supplied_main_sha256')}
            == {key: held[key] for key in ('supplied_seed_receipt_sha256', 'supplied_main_sha256')}
            and len(arrived['observed_inputs']) == len(held['observed_inputs']) + 1 == len(PREFIX) + 1
            and arrived['observed_inputs'][:-1] == held['observed_inputs']
            and last_press['input'] == 'A' and CONFIRM_TICK <= last_press['tick'] < CONFIRM_TICK + 10
            and PREVIEW < last_press['present'] < reviewed,
            'mesagoza_matched_fly_branch_or_shared_seed_changed')
    menu, landing = capture_name(PREVIEW), capture_name(reviewed)
    frame_stamp(held_root, held, (menu, args.reviewed_fly_menu_sha256))
    stamps = {PREVIEW: frame_stamp(arrived_root, arrived, (menu, arrived['frame_sha256'][menu])),
              reviewed: frame_stamp(arrived_root, arrived, (landing, args.reviewed_arrival_sha256))}
    birth = getattr(trace_stat, 'st_birthtime_ns', trace_stat.st_ctime_ns if os.name == 'nt' else None)
    lower, upper = select_cuts([PREVIEW, reviewed], stamps, birth, None, PREVIEW)
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == arrived['bound_sha256']['source_romfs_index'], 'mesagoza_source_index_changed')
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    report = arrival_owners(arrived_rows, held_rows, starts, names, width, lower, upper)
    require(source_stamp(IMAGE) == before, 'mesagoza_original_romfs_changed')
    report.update(reviewed_arrival_frame=landing, reviewed_arrival_frame_sha256=args.reviewed_arrival_sha256,
                  reviewed_arrival_scope='outdoor Pokemon Center, South Province (Area One)',
                  coarse_menu_to_arrival_ms=[lower, upper], time_basis='trace creation to PNG write; coarse',
                  hold_trace_sha256=held['archive_trace']['trace_sha256'], arrival_trace_sha256=arrived['archive_trace']['trace_sha256'],
                  title_input_tick=CONFIRM_TICK, active_city_scene_root_verified=False, pack_payloads_opened=0)
    print(json.dumps(report, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(json.dumps({'mesagoza_arrival_owner_join_failed': type(error).__name__,
                          'reason': str(error) if isinstance(error, ValueError) else None}), flush=True)
        sys.exit(1)
