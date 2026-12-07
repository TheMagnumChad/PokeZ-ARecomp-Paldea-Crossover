"""Verify the matched native 2F final choice against its exact lobby read."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json

from za_hotel_2f_dispatch_clock import (
    ENTRY_SAMPLE_LIMIT, ENV, FRAMES, KIND, LOADER, OUT, PAIRS, PROFILE, READ_BYTES, READ_OFFSET, check_control, observation,
)
from za_native_hotel_elevator_2f_saved_token import RUN as SEED, SOURCE_2F_MAIN_SHA
from za_native_hotel_saved_pose_compare import SAVE_SIZE, checked_pose_run, released_report, sealed_mains
from za_native_instance_owner_inventory import pinned
from za_native_scene_delivery import QA, contiguous_coverage
from za_native_station_profile_diff import HEX_SHA, MAX_FRAME_BYTES, MAX_LOG_BYTES, WORK, bounded_bytes, load_control
from za_native_trace_packs import PACK_ARCHIVE, PRIVATE, trace_rows


CAUSAL_JOB = 'paldea-unified-za-hotel-elevator-2f-causal-owner-02'
CAUSAL_SHA = '58bd12c4f959bdd53c95c8614554d41c500cf4784ba74dcf7ae4ad9642239c41'
CHOICE_FRAME, RESPONSE_FRAME = 5850, 6180
TRACE_CAP = 1 << 20
LEGACY_RUN = 'hotel-2f-clock-lobby-01'
LEGACY_ERROR = 'Incomplete scoped 2F clock or exact scene read'
LEGACY_TIMING = (146867872521600, 146867872546000, 6000, 6040, 6017, 146867872599500)


def require_clock_host(report):
    if (report['kind'] != KIND or report['enabled_by'] != ENV + '=1' or report['loader_entry'] != LOADER
            or tuple(report['entry_window']) != PROFILE or tuple(report['game_thread_frame_samples']) != FRAMES
            or (report['read_range_offset_hex'], report['read_range_bytes']) != (f'{READ_OFFSET:x}', READ_BYTES)
            or not all(report[key] is True for key in ('passed', 'offline', 'stock_import_symbol_set_matched', 'stock_inputs_unchanged'))
            or not all(HEX_SHA.fullmatch(report[key]) for key in ('host_sha256', 'stock_host_sha256',
                                                                 'expected_unchanged_library_sha256'))
            or report['host_sha256'] == report['stock_host_sha256']):
        raise ValueError('The authenticated isolated 2F choice clock build changed')
    return report['host_sha256'], report['expected_unchanged_library_sha256']


def require_causal_owner(report):
    control = report['control_projection']
    if (report['matched_prompt_and_first_dialogue_frames_checked'] is not True
            or (control['causally_selected_owner_index'], control['display_point_path']) != (4, [4, 3])
            or control['runtime_region_request_verified'] is not False):
        raise ValueError('The already verified active 2F elevator object changed')


def require_identity(receipt, control_sha, clock_identity):
    expected = dict(control_sha256=control_sha, qa_save_seed=SEED, seed_main_sha256=SOURCE_2F_MAIN_SHA,
                    seed_main_bytes=SAVE_SIZE, host_sha256=clock_identity[0], library_sha256=clock_identity[1])
    if receipt['hotel_2f_choice_identity'] != expected:
        raise ValueError('The actual launch identity is outside the matched host, library and copied 2F seed')


def complete_lobby_range(raw):
    exact = PACK_ARCHIVE.encode('ascii')
    end = READ_OFFSET + READ_BYTES
    ranges = [(max(at, READ_OFFSET) - READ_OFFSET, min(at + size, end) - READ_OFFSET)
              for path, at, size, _ in trace_rows(BytesIO(raw)) if path == exact and size and at < end and READ_OFFSET < at + size]
    return contiguous_coverage(ranges) == READ_BYTES


def compare_observation(receipt, raw_log, raw_trace, expect_read, *, legacy=False):
    log = raw_log.decode('utf-8', errors='replace')
    if '[fs] storage read failed' in log:
        raise ValueError('A captured choice encountered a storage read failure')
    verified = observation(log, raw_trace.decode('ascii').splitlines(), expect_read)
    if not legacy and json.loads(json.dumps(verified)) != receipt['hotel_2f_choice_clock']:
        raise ValueError('The retained clock does not reproduce the sealed native observation')
    if (verified['guest_data_read'] is not False or verified['region_dispatch_verified'] is not False
            or complete_lobby_range(raw_trace) is not expect_read):
        raise ValueError('The retained exact clock and physical destination coverage do not agree')
    report = {'game_log_sha256': sha256(raw_log).hexdigest(), 'archive_trace_sha256': sha256(raw_trace).hexdigest(),
              'exact_whole_lobby_read': verified['exact_destination_read'],
              'sampled_known_archive_loader_entries': verified['archive_entry_count'],
              'archive_entry_sample_reached_cap': verified['archive_entry_sample_reached_cap']}
    if expect_read:
        before, after = verified['last_present_before_read'], verified['first_present_after_read']
        if not 5960 <= before < after <= PROFILE[1]:
            raise ValueError('The verified whole lobby read is not bracketed after the shared confirmation tick')
        preceding = verified['closest_preceding_archive_entry']
        first = verified['first_sampled_archive_entry']
        if legacy and (verified['archive_entry_count'] != ENTRY_SAMPLE_LIMIT
                       or not verified['archive_entry_sample_reached_cap'] or first is None
                       or (verified['read_start_ns'], verified['read_end_ns'], before, after, *first[:2]) != LEGACY_TIMING):
            raise ValueError('The one exact capped legacy native observation did not reproduce')
        report.update(lobby_read_archive_ordinal=verified['trace_ordinal'], lobby_read_between_present_frames=[before, after],
                      first_sampled_loader_entry_frame=first[0] if first is not None else None,
                      first_sampled_loader_entry_after_complete_read=first[1] > verified['read_end_ns'] if first else None,
                      closest_preceding_loader_entry_frame=preceding[0] if preceding is not None else None)
    if legacy:
        report['retained_native_exit_zero_reparsed_after_legacy_sample_cap'] = True
    return report


def checked_legacy_run(label, run, receipt, control_sha, frames):
    if label != LEGACY_RUN or receipt['hotel_2f_choice_clock_error'] != LEGACY_ERROR:
        raise ValueError('Only the one archived legacy positive with the exact cap refusal is admitted')
    control, digest = load_control(WORK / f'unified-za-{label}.json')
    job = 'paldea-unified-za-' + label
    outer = json.loads(bounded_bytes(PRIVATE / 'runs' / job / 'profile.json', 16 << 10))
    if (digest != control_sha or control['label'] != label or (run / 'data/mods').exists()
            or (outer['label'], outer['status'], outer['exit_code']) != (job, 'failed', 1)
            or not all(outer[field] is True for field in ('lease_released', 'all_children_exited'))
            or receipt['exit_code'] != 0 or receipt['screenshots'] != len(control['capture_frames'])
            or receipt['global_input_or_desktop_switch'] is not False
            or set(key for key in receipt if key.endswith('_error')) != {'hotel_2f_choice_clock_error'}
            or 'hotel_2f_choice_clock' in receipt
            or not all(receipt[key] is True for key in ('known_host_and_game_library', 'staged_romfs_mounted',
                'seeded_qa_save', 'fresh_private_save', 'game_render_series_complete', 'source_romfs_unchanged',
                'explicit_private_desktop_requested'))):
        raise ValueError('The retained legacy run had a failure beyond the original clock cap rejection')
    for frame, expected in frames:
        picture = run / 'data/build/frames' / f'frame_{frame:05}.png'
        if frame not in control['capture_frames'] or sha256(bounded_bytes(picture, MAX_FRAME_BYTES)).hexdigest() != expected:
            raise ValueError('A reviewed legacy lobby still or selection screenshot changed')
    return control


def verify_branch(label, control_sha, receipt_sha, choice_sha, response_sha, clock_identity):
    mark = ((CHOICE_FRAME, choice_sha), (RESPONSE_FRAME, response_sha))
    run = QA / label
    receipt = pinned(run / 'receipt.json', receipt_sha)
    legacy = 'hotel_2f_choice_clock_error' in receipt
    control = (checked_legacy_run(label, run, receipt, control_sha, mark) if legacy
               else checked_pose_run(label, control_sha, receipt_sha, mark)[0])
    expect_read = check_control(control)
    require_identity(receipt, control_sha, clock_identity)
    return compare_observation(receipt, bounded_bytes(run / 'game.log', MAX_LOG_BYTES),
                               bounded_bytes(run / 'romfs-reads.log', TRACE_CAP), expect_read, legacy=legacy), run


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--clock-host-receipt-sha256', required=True)
    for branch in ('lobby', 'stay'):
        for value in ('control', 'receipt', 'choice-frame', 'response-frame'):
            parser.add_argument(f'--{branch}-{value}-sha256', required=True)
    args = parser.parse_args()
    values = vars(args)
    if (any(not HEX_SHA.fullmatch(value) for value in values.values())
            or args.lobby_choice_frame_sha256 == args.stay_choice_frame_sha256
            or args.lobby_response_frame_sha256 == args.stay_response_frame_sha256):
        raise ValueError('Fill distinct visually reviewed 1F and Never mind frame pins and exact launch receipts')
    require_causal_owner(released_report(CAUSAL_JOB, CAUSAL_SHA))
    clock_identity = require_clock_host(pinned(OUT / 'receipt.json', args.clock_host_receipt_sha256))
    runs, evidence = [], {}
    for label in PAIRS:
        branch = 'lobby' if PAIRS[label] else 'stay'
        stamps = [values[f'{branch}_{role}_sha256'] for role in ('control', 'receipt', 'choice_frame', 'response_frame')]
        evidence[branch], run = verify_branch(label, *stamps, clock_identity)
        runs.append(run)
    stock, lobby, stay = sealed_mains(((run / 'save/save_0/main', SOURCE_2F_MAIN_SHA) for run in (QA / SEED, *runs)),
                                     expected_size=SAVE_SIZE)
    if not stock == lobby == stay:
        raise ValueError('The two completed native controls no longer have the identical original seed bytes')
    print(json.dumps({'clock_host_receipt_sha256': args.clock_host_receipt_sha256, 'common_host_sha256': clock_identity[0],
                      'unchanged_library_sha256': clock_identity[1], 'same_private_seed_main_sha256': SOURCE_2F_MAIN_SHA,
                      'reviewed_menu_and_response_frames': [CHOICE_FRAME, RESPONSE_FRAME], 'branches': evidence,
                      'known_archive_loader_entry': LOADER, 'entry_observations_are_temporal_only': True,
                      'typed_dispatcher_or_region_request_verified': False}), flush=True)


if __name__ == '__main__':
    main()
