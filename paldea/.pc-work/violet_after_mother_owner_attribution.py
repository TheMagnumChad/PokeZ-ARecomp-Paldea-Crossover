"""Name only the three exact archive ranges observed while the source dialogue advanced."""

from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
from posixpath import dirname, join, normpath
import re

from violet_scene_bedroom_event_paths import CHILDREN_SHA
from violet_scene_bedroom_owner_probe import DATA, IMAGE, PROBE, bounded, source_stamp
from violet_scene_bedroom_render_closure import verify_source_index
from za_native_trace_packs import PACK_ARCHIVE, load_archive_index, trace_rows


ADVANCE, END, AFTER = 'bedroom-route-mother-advance-01', 'bedroom-route-mother-end-01', 'bedroom-route-after-mother-01'
PINNED = {
    ADVANCE: ('9d31443f751187af77845f296b44aa789c1146ecad9c18ffdadc2ecc0f8a1f17',
              '4b9eb8eebd14208afc63d4ef016788ade0ff9001ce567e360bd7829a23c01602', 343, 321),
    END: ('64e5d77403bbf454a2ced4648d24a4028fab7309d023fa41fd4e3d422b2487aa',
          '15196ab7d84b2e1e7814e8658cfc71b989d4a18af7d25ad93e8f0563ff6bd64e', 348, 324),
    AFTER: ('f4d25b4aafb7250c2888148d54f69e653b7ce6723b293aeaed4dd065e98046cc',
            '6d94a56161ea225ab8f9cbc8b544f70016930110cd45a3bab79944b61dcba490', 347, 324),
}
AFTER_FRAME_SHA = '122b8c1b744ebb905dc513ced64acc3e8cc9685140c896ca7fa812b5f2ee03c2'
EXPECTED = [(344, 1622594272, 1031568, 172419), (345, 2729898640, 13264, 178269), (347, 419290608, 2368, 178581)]
ENTRANCE = 'a_t01_i01_entrance'
MAP_CHANGE = '../../../../../../obj_template/parts/event/event_map_change_/event_map_change.trsot'


def checked_trace(label):
    pinned_receipt, pinned_trace, row_count, range_count = PINNED[label]
    directory = PROBE / 'qa' / label
    receipt_raw, _ = bounded(directory / 'receipt.json', 32 * 1024)
    trace, _ = bounded(directory / 'romfs-reads.log', 32 * 1024)
    if (sha256(receipt_raw).hexdigest(), sha256(trace).hexdigest()) != (pinned_receipt, pinned_trace):
        raise ValueError('violet_after_mother_original_receipt_or_trace_changed')
    receipt = json.loads(receipt_raw)
    if (receipt['kind'] != 'violet_native_reference_bedroom_route' or not all(receipt[key] is True for key in (
            'passed', 'complete_capture_series', 'source_checkpoint_unchanged', 'script_unchanged', 'romfs_stamp_unchanged'))
            or receipt['checkpoint'] != 'bedroom-route-first-family-01'
            or receipt['archive_trace']['trace_sha256'] != pinned_trace or receipt['archive_trace']['successful_reads'] != row_count):
        raise ValueError('violet_after_mother_completed_reference_proof_refused')
    if label == AFTER and (receipt['frame_sha256']['f14280.png'] != AFTER_FRAME_SHA
                           or receipt['baseline']['receipt_sha256'] != PINNED[END][0] or receipt['baseline']['run'] != END):
        raise ValueError('violet_after_mother_verified_checkpoint_frame_changed')
    records = []
    for ordinal, (subject, start, width, millis) in enumerate(trace_rows(BytesIO(trace)), 1):
        if subject != PACK_ARCHIVE.encode('ascii') or not width:
            raise ValueError('violet_after_mother_exact_observer_subject_changed')
        records.append((ordinal, start, width, millis))
    ranges = {(start, width) for _, start, width, _ in records}
    if (len(records), len(ranges)) != (row_count, range_count):
        raise ValueError('violet_after_mother_archive_read_counts_changed')
    return records, ranges


def exact_delta(advance, end, after):
    early_ranges, end_ranges, (after_rows, after_ranges) = advance[1], end[1], after
    result = [row for row in after_rows if row[1:3] not in early_ranges]
    if result != EXPECTED or after_ranges != end_ranges or not early_ranges <= after_ranges:
        raise ValueError('violet_after_mother_three_late_reads_changed')
    return result


def archive_owner_rows(starts, names, archive_size, rows):
    result = []
    for ordinal, start, width, millis in rows:
        if not 0 <= start < start + width <= archive_size:
            raise ValueError('violet_after_mother_observed_range_outside_archive')
        index = bisect_right(starts, start) - 1
        bounded_owner = 0 <= index < len(names) and start + width <= starts[index + 1]
        result.append({'ordinal': ordinal, 'observer_millis': millis, 'read_start': start, 'read_width': width,
                       'contained_owner': names[index] if bounded_owner else None,
                       'exact_whole_named_owner_read': bool(bounded_owner and names[index]
                                                           and start == starts[index] and start + width == starts[index + 1])})
    return result


def static_entrance_context():
    raw, _ = bounded(DATA / 'violet-native-bedroom-children-witness-01.json', 32 * 1024)
    if sha256(raw).hexdigest() != CHILDREN_SHA:
        raise ValueError('violet_after_mother_accepted_static_entrance_source_changed')
    report = json.loads(raw)
    scene = report['children']['event']
    names = {row['literal'] for row in scene['static_event_witnesses']['length_prefixed_witnesses']}
    if report['source_unchanged'] is not True or not {ENTRANCE, MAP_CHANGE, 'event_category_map_change'} <= names:
        raise ValueError('violet_after_mother_exact_entrance_literals_changed')
    return {'verified_source_member_path': scene['logical_path'], 'source_member_sha256': scene['member']['decoded_sha256'],
            'coexisting_entrance_literal': ENTRANCE, 'coexisting_map_change_template_literal': MAP_CHANGE,
            'normalized_template_path_candidate': normpath(join(dirname(scene['logical_path']), MAP_CHANGE)),
            'same_node_binding_or_director_event_verified': False}


def main():
    verified = [checked_trace(label) for label in (ADVANCE, END, AFTER)]
    rows = exact_delta(*verified)
    context = static_entrance_context()
    verify_source_index()
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    candidates = archive_owner_rows(starts, names, width, rows)
    if source_stamp(IMAGE) != before:
        raise ValueError('violet_after_mother_source_image_changed')
    result = {'kind': 'violet_after_mother_exact_late_owner_attribution',
              'accepted_archive_trace_sha256_by_run': {label: row[1] for label, row in PINNED.items()},
              'after_mother_end_frame': 14280, 'after_mother_end_frame_sha256': AFTER_FRAME_SHA,
              'distinct_ranges_added_vs_mother_end': 0, 'late_ranges_absent_on_first_advance': candidates,
              'separate_static_entrance_context': context, 'pack_payloads_opened': 0,
              'director_callback_save_flag_or_front_exit_verified': False, 'source_unchanged': True}
    with (DATA / 'violet-native-after-mother-late-owners-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'late_exact_ranges': len(candidates), 'whole_named_owner_reads': sum(
        row['exact_whole_named_owner_read'] for row in candidates), 'pack_payloads_opened': 0}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,100}', str(error)) else None
        print(json.dumps({'violet_after_mother_exact_owner_attribution_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
