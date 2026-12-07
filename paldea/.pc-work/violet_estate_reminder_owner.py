"""Resolve one terminal original Violet archive read, using only directory metadata."""

import json
import re

from violet_estate_road_owners import APPROACH, CAMERA, CHECKPOINT, LECHONK, PINS, ROAD
from violet_opening_yard_owners import (BATTLE, SUMMARY, YARD, checked_replay, checked_route, checked_rows,
                                        overlap_count, owner_result)
from violet_poco_path_owner_delta import frame_stamp
from violet_retained_field_owners import IMAGE, PROBE, READ_COUNT, RUN, TRACE_SHA, fingerprints, require
from violet_scene_bedroom_render_closure import verify_source_index
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


ENTRY = 'bedroom-route-rotom-estate-entry-01'
REMINDER = 'bedroom-route-rotom-estate-reminder-01'
ENTRY_PIN = ('13fbb0d80167d367a38428a480855f1c76b59ecfa9305ff4ec139f386ca9aea4',
             '8ab8338f786db0fcbd1d52f9ef4cd3fff48d474629c603819efe2eaec9001f38', 1303, CHECKPOINT)
REMINDER_PIN = ('ac445c5ef713507b5f7c968f415207f353b97be1f56ddc95e89d9028ba17db09',
                '629db9c66e6b0cd7cf8f862a31e866f3aa19d36c29ca2c75260a0b40b650cd56', 1316, CHECKPOINT)
ROAD_FRAME = ('f12420.png', '30575aec9d4afcb3a1d40d9d210ff63afc28044017cbe9b13c97a71abb5d3980')
ENTRY_POPUP = ('f13620.png', '3ca48e22d9b5800f85d28e61541ffa9b77491c4d804e19e06940d9fe27932e0b')
ENTRY_HOLD = ('f16020.png', '016eca49073caa4d5d840004173799982cd9d298d2c4ae95847652c45cc15a09')
REMINDER_CLEAR = ('f13500.png', '12424b94fa0604a72c6b9d759b68fb0d3548cd451a64a3d9dcefe4bf0722016e')
REMINDER_POPUP = ('f16020.png', 'e35b8217020e23b8e70e0da868d5c3f711834783230c8929476924fbbbfdc87b')
KEY = (5148486016, 2512)
ENTRY_LAST = (1303, *KEY, 231015)
REMINDER_LAST = (1316, *KEY, 231530)


def capture_cut(label, receipt, stat, frame):
    birth = getattr(stat, 'st_birthtime_ns', stat.st_ctime_ns)
    return (frame_stamp(PROBE / 'qa' / label, receipt, frame) - birth) // 1_000_000


def shared_route(prior_id, prior, current, pin, frame, tick):
    name, sha = frame
    baseline = {'run': prior_id, 'receipt_sha256': pin[0], 'frame': int(name[1:6]),
                'frame_sha256': sha, 'checkpoint': CHECKPOINT}
    prefix = prior['observed_inputs']
    require(current['baseline'] == baseline and current['bound_sha256'] == prior['bound_sha256']
            and current['observed_inputs'][:len(prefix)] == prefix
            and current['observed_inputs'][len(prefix)]['tick'] == tick,
            'estate_reminder_native_baseline_or_input_changed')


def exact_terminal_reads():
    retained = fingerprints()
    camera, camera_rows, _ = checked_replay(CAMERA, PINS[CAMERA], retained)
    entry, entry_rows, entry_stat = checked_replay(ENTRY, ENTRY_PIN, retained)
    reminder, reminder_rows, reminder_stat = checked_replay(REMINDER, REMINDER_PIN, retained)
    shared_route(CAMERA, camera, entry, PINS[CAMERA], ROAD_FRAME, 12600)
    shared_route(ENTRY, entry, reminder, ENTRY_PIN, ENTRY_HOLD, 16170)
    require(reminder['observed_inputs'][len(entry['observed_inputs'])]['input'] == 'A',
            'estate_reminder_a_confirm_changed')
    frame_stamp(PROBE / 'qa' / CAMERA, camera, ROAD_FRAME)
    frame_stamp(PROBE / 'qa' / ENTRY, entry, ENTRY_HOLD)
    entry_before_popup = capture_cut(ENTRY, entry, entry_stat, ENTRY_POPUP)
    clear = capture_cut(REMINDER, reminder, reminder_stat, REMINDER_CLEAR)
    popup = capture_cut(REMINDER, reminder, reminder_stat, REMINDER_POPUP)
    offset, width = KEY
    require(entry_rows[-1] == ENTRY_LAST and reminder_rows[-1] == REMINDER_LAST
            and 0 < entry_before_popup - ENTRY_LAST[3] <= 1000
            and 0 < clear < REMINDER_LAST[3] < popup < 300_000
            and all(overlap_count(rows, offset, offset + width) == 1 for rows in (entry_rows, reminder_rows)),
            'estate_reminder_exact_terminal_candidate_changed')
    _, road_rows, _ = checked_replay(ROAD, PINS[ROAD], retained)
    _, approach_rows, _ = checked_replay(APPROACH, PINS[APPROACH], retained)
    yards, _ = checked_route(YARD, retained)
    idle, _ = checked_rows(RUN, TRACE_SHA, READ_COUNT)
    battle, _ = checked_route(BATTLE, retained)
    sprig, _ = checked_route(SUMMARY, retained)
    summary, lechonk, _ = checked_replay(LECHONK, PINS[LECHONK], retained)
    require(summary['retained_seed_sha256'] == retained['retained_seed_sha256'], 'estate_reminder_lechonk_seed_changed')
    controls = {ROAD: road_rows, CAMERA: camera_rows, APPROACH: approach_rows, YARD: yards,
                'retained_poco_idle': idle, BATTLE: battle, SUMMARY: sprig, LECHONK: lechonk}
    require(all(overlap_count(rows, offset, offset + width) == 0 for rows in controls.values()),
            'estate_reminder_terminal_range_in_control')
    return controls, {'entry_first_popup_capture_cut_ms': entry_before_popup,
                      'reminder_no_popup_then_popup_capture_cuts_ms': [clear, popup]}


def main():
    controls, cuts = exact_terminal_reads()
    verify_source_index()
    before = source_stamp(IMAGE)
    starts, names, extent, _ = load_archive_index(IMAGE)
    owner = owner_result(KEY, starts, names, extent, [ENTRY_LAST], [REMINDER_LAST], controls)
    require(source_stamp(IMAGE) == before, 'estate_reminder_original_romfs_changed')
    name = owner['contained_owner']
    print(json.dumps({'exact_archive_range': KEY, 'exact_owner': name, 'owner_suffix': owner['owner_suffix'],
                      'whole_named_owner_in_both_replays': owner['whole_named_owner_in_both_replays'],
                      'owner_interval_untouched_in_eight_controls': owner['owner_interval_untouched_in_controls'],
                      'message_family_by_owner_name': bool(name and name.casefold().startswith('arc/message')),
                      'reviewed_clear_frame_sha256': REMINDER_CLEAR[1], 'coarse_capture_timing': cuts,
                      'pack_payloads_opened': 0, 'exact_message_or_scene_semantics_verified': False}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_estate_reminder_owner_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
