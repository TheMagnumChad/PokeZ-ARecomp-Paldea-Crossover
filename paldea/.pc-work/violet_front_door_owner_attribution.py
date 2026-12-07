"""Name only the eight original reads new in the reviewed first Director scene."""

from hashlib import sha256
from io import BytesIO
import json
import os
import re

from violet_after_mother_owner_attribution import AFTER, archive_owner_rows
from violet_scene_bedroom_owner_probe import DATA, IMAGE, PROBE, bounded, source_stamp
from violet_scene_bedroom_render_closure import verify_source_index
from za_native_trace_packs import PACK_ARCHIVE, load_archive_index, trace_rows


HOLD, ENTRY = 'resume-after-mother-01', 'bedroom-route-front-door-01'
PINS = {
    HOLD: ('f9183a45b7034ffc80fc416a7ba1730169eef5dea5bce8bd75e19bd5ce022051',
           '2bdb438e1aaf2dc3f6f1bc1d4ec2bdd77971b3f5e93e67a38c799daa1cf55338', 340, 320),
    ENTRY: ('87fbf6aa0be595fc4f4f2695e8d54d4d23593de9ae8d07181773050202969101',
            'f30123cbede690df3ceac2004047b7d0156f6a895086da64ab55bf4df14ae45c', 351, 328),
}
HOLD_FRAME_SHA = '0ada70475fb365deab5945a1c3fb4952817b23a973074a59c8d1d8fb2a60cbee'
ENTRY_FRAMES = {
    4980: 'e608daeccee0e9d7bc0a2785e2fea3a0be14d1d52bcecfddfbf68d85321f445c',
    5280: 'ebb751449e6641e832a4b6c0bb79312f6dc99c3df8324c53721bcbb76361c0a1',
    5880: '44d9791309f1b63d79943d76f83f1f05cb7080b95e0c4961970806ed7ca0572d',
}
HELD_INPUT = (('A', 2100),)
ENTRY_INPUTS = (*HELD_INPUT, ('LSTICK 28000 0', 3900), ('LSTICK 0 28000', 4440), ('LSTICK 28000 0', 4920))
NEW = [
    (343, 7646998624, 2736, 87095), (344, 2459058832, 51392, 87163),
    (345, 3255815504, 242368, 87163), (346, 7237987424, 1352928, 87164),
    (347, 3191946592, 2595264, 87166), (348, 5163370960, 5104, 87218),
    (349, 3642224848, 4704, 87218), (350, 7649855648, 1760, 87218),
]
REPEAT = (351, 4584085488, 1965568, 87382)
ROLES = {'trscn': 'scene', 'trsot': 'object_template', 'trins': 'instance', 'trmdl': 'model',
         'trskl': 'skeleton', 'trcma': 'camera', 'tranm': 'animation', 'trmdt': 'motion_descriptor',
         'trspb': 'motion_pack', 'tracp': 'animation_container', 'blua': 'script', 'bntx': 'texture'}


def checked_run(label):
    directory = PROBE / 'qa' / label
    report_raw, _ = bounded(directory / 'receipt.json', 32 * 1024)
    trace, stat = bounded(directory / 'romfs-reads.log', 32 * 1024)
    receipt_sha, trace_sha, rows, unique = PINS[label]
    if (sha256(report_raw).hexdigest(), sha256(trace).hexdigest()) != (receipt_sha, trace_sha):
        raise ValueError('violet_front_door_exact_completed_receipt_or_trace_changed')
    report = json.loads(report_raw)
    kind = 'violet_native_reference_resume_after_mother' if label == HOLD else 'violet_native_reference_bedroom_route'
    inputs = HELD_INPUT if label == HOLD else ENTRY_INPUTS
    if (report['kind'] != kind or report['checkpoint'] != AFTER or not all(report[key] is True for key in (
            'passed', 'complete_capture_series', 'source_checkpoint_unchanged', 'script_unchanged', 'romfs_stamp_unchanged'))
            or report['global_input_or_desktop_switch'] is not False or report['archive_trace']['successful_reads'] != rows
            or report['archive_trace']['trace_sha256'] != trace_sha
            or tuple((row['input'], row['present']) for row in report['observed_inputs']) != inputs):
        raise ValueError('violet_front_door_checked_native_run_context_changed')
    records = []
    for ordinal, (subject, start, width, millis) in enumerate(trace_rows(BytesIO(trace)), 1):
        if subject != PACK_ARCHIVE.encode('ascii') or not width:
            raise ValueError('violet_front_door_observer_row_subject_changed')
        records.append((ordinal, start, width, millis))
    spans = {(start, width) for _, start, width, _ in records}
    if (len(records), len(spans)) != (rows, unique):
        raise ValueError('violet_front_door_native_read_counts_changed')
    return report, records, spans, stat


def exact_difference(hold, entry):
    control, _, old, _ = hold
    route, rows, new, _ = entry
    baseline = route['baseline']
    if (control['frame_sha256']['f03780.png'] != HOLD_FRAME_SHA or baseline != {
            'run': HOLD, 'receipt_sha256': PINS[HOLD][0], 'frame': 3780, 'frame_sha256': HOLD_FRAME_SHA, 'checkpoint': AFTER}
            or control['bound_sha256']['source_romfs_index'] != route['bound_sha256']['source_romfs_index']
            or control['archive_trace']['probe_sha256'] != route['archive_trace']['probe_sha256']
            or any(route['frame_sha256'][f'f{frame:05}.png'] != digest for frame, digest in ENTRY_FRAMES.items())):
        raise ValueError('violet_front_door_matched_checkpoint_or_visual_anchors_changed')
    added = [row for row in rows if row[1:3] not in old]
    if added != NEW or not old <= new or rows[-1] != REPEAT or REPEAT[1:3] not in old:
        raise ValueError('violet_front_door_eight_new_exact_ranges_changed')
    return added


def time_cuts(trace_stat):
    birth = getattr(trace_stat, 'st_birthtime_ns', None)
    if birth is None and os.name == 'nt':
        birth = trace_stat.st_ctime_ns
    if birth is None:
        raise ValueError('violet_front_door_coarse_archive_clock_birth_seen_unavailable')
    results = {}
    for frame in (4980, 5280):
        path = PROBE / 'qa' / ENTRY / 'frames' / f'f{frame:05}.png'
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError('violet_front_door_expected_existing_frame_path_changed')
        results[frame] = (path.stat().st_mtime_ns - birth) // 1_000_000
    if not all(results[4980] < row[3] <= results[5280] for row in NEW):
        raise ValueError('violet_front_door_new_reads_outside_coarse_capture_window')
    return results


def candidate_role(owner):
    if not owner:
        return None
    name = owner.removesuffix('.trpak').casefold()
    if name.startswith('arc/messagedatenglish') and name.endswith(('.tbl', '.dat')):
        return 'english_message_resource'
    return ROLES.get(name.rsplit('.', 1)[-1])


def main():
    hold, entry = checked_run(HOLD), checked_run(ENTRY)
    delta = exact_difference(hold, entry)
    cuts = time_cuts(entry[3])
    verify_source_index()
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    candidates = archive_owner_rows(starts, names, width, delta)
    for row in candidates:
        row['candidate_role_from_owner_name'] = candidate_role(row['contained_owner'])
    repeat, = archive_owner_rows(starts, names, width, [REPEAT])
    if source_stamp(IMAGE) != before:
        raise ValueError('violet_front_door_source_image_changed')
    result = {'kind': 'violet_front_door_director_owner_attribution', 'original_checkpoint': AFTER,
              'held_capture_frame': 3780, 'held_capture_sha256': HOLD_FRAME_SHA, 'reviewed_entry_capture_sha256': ENTRY_FRAMES,
              'movement_trigger_last_input_present': 4920, 'additional_confirm_inputs_after_continue': 0,
              'archive_trace_sha256_by_run': {label: pin[1] for label, pin in PINS.items()},
              'coarse_frame_cuts_observer_ms': cuts, 'capture_timing_error_bounded': False,
              'movement_route_new_exact_range_owners': candidates, 'already_seen_followup_owner': repeat,
              'held_replay_ends_before_trigger_window': True, 'pack_payloads_opened': 0,
              'native_scene_member_callback_or_save_flag_verified': False, 'source_unchanged': True}
    with (DATA / 'violet-native-front-door-director-owners-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, separators=(',', ':'))
        out.write('\n')
    print(json.dumps({'new_exact_ranges': len(candidates), 'whole_named_owner_reads': sum(
        row['exact_whole_named_owner_read'] for row in candidates), 'pack_payloads_opened': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_front_door_owner_attribution_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
