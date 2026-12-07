"""Check one already-verified encounter owner in the supplied-save road-out trace."""

from hashlib import sha256
import json
import os
import re
import sys

from story_violet_encounter_setting_member import AT, PACK, WIDTH, verified_read
from violet_mesagoza_arrival_owners import read_replay
from violet_poco_path_owner_delta import extent, frame_stamp
from violet_scene_enrollment_attribution import IMAGE, PACK_ARCHIVE, PRIVATE, PROBE, STOCK_BUILD_ID, bounded, capture_name, json_input, require, select_cuts
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


RUN = 'bedroom-route-open-world-road-out-01'
RECEIPT_SHA = '161d696a732ceb7e83b2db7c9e235c0ffc2b9f6090d1bc91a13d97b293f73af9'
TRACE_SHA = 'd6d1f0825b5c368334f2840701a1f4f21dc42764934696c366c2b6324266833d'
SUPPLIED_MAIN_SHA = 'e71cb9764f528332e5ee67bc81808abb9fbb3a687d386a9660238356768eea2a'
OLDER_ROW_SHA = '64d35849448a94ddcc808074484ac72d36e2b4214914f5238444d88e5e545472'
FRAMES = {4980: '564f2e6652fd779b9e2126df47f8d98bce80fdade8830fa4f96154e1f28a90ab',
          5280: 'c4781bf71693e5e37c659a51ac43f473a6b73676e92100edcdd610296f2fda9e',
          5580: '3330cb6d97b1ac40267b84bc6320e7e6e27bfc0cff5b36c8423a698e2a4ee624'}
SCRIPT = ['2100 A 10', '3900 LSTICK 0 -26000 60', '4450 L 10', '4820 PLUS 10',
          '5150 LSTICK 0 26000 340', '5950 PLUS 10', '6450 ZL 60']


def owner_reads(rows, start, length, cuts):
    stop = start + length
    matched = [(offset, offset + width, ms, i) for i, (_, offset, width, ms) in enumerate(rows, 1)
               if start <= offset < offset + width <= stop]
    exact = [{'trace_ordinal': i, 'observer_ms': ms,
              'coarse_capture_interval': sum(ms > cut for cut in cuts)}
             for a, b, ms, i in matched if (a, b) == (start, stop)]
    window = [row for row in matched if cuts[0] < row[2] <= cuts[-1]]
    return {'matching_complete_read_rows': exact, 'matching_contained_read_count': len(matched),
            'whole_owner_coverage_anywhere': bool(matched) and extent(matched, start, stop)['indexed_prefix_read_bytes'] == length,
            'complete_read_rows_within_boundary_bracket': [row['trace_ordinal'] for row in exact if 0 < row['coarse_capture_interval'] < len(cuts)],
            'matching_contained_reads_within_boundary_bracket': len(window)}


def main():
    old, (_, old_at, old_end, _) = verified_read()
    raw, _ = bounded(PRIVATE / 'runs/paldea-violet-lechonk-encounter-row-01/child.log', 16 * 1024)
    proof = json.loads(raw)
    require(sha256(raw).hexdigest() == OLDER_ROW_SHA and (old_at, old_end - old_at) == (AT, WIDTH)
            and proof['owner_bytes_opened'] == WIDTH and proof['native_full_owner_read_ordinal'] == 1018
            and len([row for row in proof['members'] if row['status'] == 'verified_encounter_row_shape' and row['target_numeric_rows'] == 1]) == 1,
            'supplied_road_previous_original_encounter_owner_changed')
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True), 'supplied_road_stock_probe_changed')
    root, receipt, rows, trace_stamp = read_replay(RUN, RECEIPT_SHA, SCRIPT, probe)
    trace = receipt['archive_trace']
    require(receipt['supplied_main_sha256'] == SUPPLIED_MAIN_SHA and old['checkpoint'] == 'retained-violet-profile'
            and (trace['trace_sha256'], len(rows)) == (TRACE_SHA, 2895), 'supplied_road_exact_saved_profile_or_trace_changed')
    stamps = {frame: frame_stamp(root, receipt, (capture_name(frame), digest)) for frame, digest in FRAMES.items()}
    birth = getattr(trace_stamp, 'st_birthtime_ns', trace_stamp.st_ctime_ns if os.name == 'nt' else None)
    cuts = select_cuts(list(FRAMES), stamps, birth, None, 4980)
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == old['bound_sha256']['source_romfs_index'] == receipt['bound_sha256']['source_romfs_index'],
            'supplied_road_exact_index_changed')
    before = source_stamp(IMAGE)
    starts, names, archive_width, _ = load_archive_index(IMAGE)
    position = starts.index(AT)
    require(names.count(PACK) == 1 and names[position] == PACK and starts[position + 1] == AT + WIDTH
            and all(offset + width <= archive_width for _, offset, width, _ in rows), 'supplied_road_exact_owner_interval_changed')
    answer = owner_reads(rows, AT, WIDTH, cuts)
    require(source_stamp(IMAGE) == before, 'supplied_road_original_romfs_changed')
    print(json.dumps({'kind': 'violet_supplied_road_exact_encounter_owner_delivery', 'owner': PACK,
                      'archive_interval_start': AT, 'archive_interval_bytes': WIDTH, 'readback': answer,
                      'road_trace_sha256': TRACE_SHA, 'reviewed_capture_coarse_observer_ms': dict(zip(FRAMES, cuts, strict=True)),
                      'interval_codes': ['through_f04980', 'f04980_to_f05280', 'f05280_to_f05580', 'after_f05580'],
                      'time_basis': 'coarse trace creation to capture write, with exact trace ordinals',
                      'visible_encounter_or_active_spawn_verified': False, 'pack_payloads_opened': 0}, allow_nan=False), flush=True)


def self_test():
    subject = PACK_ARCHIVE.encode('ascii')
    rows = [(subject, 100, 40, 10), (subject, 120, 20, 25), (subject, 100, 40, 35), (subject, 90, 60, 45)]
    result = owner_reads(rows, 100, 40, [20, 30, 40])
    assert result['whole_owner_coverage_anywhere'] and result['complete_read_rows_within_boundary_bracket'] == [3]
    assert result['matching_contained_reads_within_boundary_bracket'] == 2 and result['matching_contained_read_count'] == 3
    assert not owner_reads(rows[1:2], 100, 40, [20, 30, 40])['whole_owner_coverage_anywhere']


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--self-test']:
            self_test()
        else:
            require(not sys.argv[1:], 'supplied_road_no_arguments_expected')
            main()
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'supplied_road_encounter_owner_failed': type(error).__name__, 'reason': reason}), flush=True)
        sys.exit(1)
