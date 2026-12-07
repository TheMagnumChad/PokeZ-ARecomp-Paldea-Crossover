"""Attribute one fresh original Violet cinematic read without opening owner bodies."""

from bisect import bisect_right
from hashlib import sha256
import json

from violet_estate_reminder_owner import capture_cut
from violet_estate_stair_entry_owners import (CHECKPOINT, ENTRY, ENTRY_FRAMES, IMAGE, NAME, PINS,
                                             archive_owner_rows, bounded, checked_replay, overlap_count,
                                             require, role, source_stamp)
from violet_retained_field_owners import fingerprints
from za_native_trace_packs import load_archive_index


MID = 'bedroom-route-estate-starter-scene-01'
LATE = 'bedroom-route-estate-nemona-scene-01'
MID_PIN = ('4e6b6d23ed257719f8065841473a7f6bb7614c39b882c73f926e1a46f37f54a4',
           '3933a79d7ff89737650e1d79290674311acb5f27080e911e7744e6adc1ce7e83', 1353, CHECKPOINT)
LATE_PIN = ('3f3531b51c148b7e0d50dd72856f0841130a1032b138879616c6756b5027d68f',
            '6bb71d93f8e26383c40a645c1ba5cc87a89404c610b12ff6999f22976f7c8192', 1586, CHECKPOINT)
ENTRY_FRAME = ('f13280.png', ENTRY_FRAMES[13280])
MID_FRAME = ('f15080.png', 'e33866afcd1882b8a82baadf50d263941b91444ceea5da8f25358ce8503b2677')
LATE_FRAMES = (('f13280.png', '90ae66e2d93d9fd417e014a9858f1e9f778e114a947fa229c9cfa4009b70cb9c'),
               ('f15980.png', '86ef555a79a9cbd0582087a2aba877b01182248d52d365841b928f8850056a0d'),
               ('f16880.png', '61ab2f653a73d0aa1634b405c4fa57906cdff49670e1c051121ff33aa59be97f'))
INDEX_SHA = 'e5f24a618efe78c2ceb9baa1a9fb3a28ab4bcb731cb40a6f64d74af61536c3e2'
TARGET = (1580, 357232304, 2784, 286208)


def baseline(run, pin, frame):
    name, digest = frame
    return {'run': run, 'receipt_sha256': pin[0], 'frame': int(name[1:6]),
            'frame_sha256': digest, 'checkpoint': CHECKPOINT}


def checked_target():
    retained = fingerprints()
    entry, entry_rows, entry_stat = checked_replay(ENTRY, PINS[ENTRY], retained)
    mid, mid_rows, mid_stat = checked_replay(MID, MID_PIN, retained)
    late, rows, late_stat = checked_replay(LATE, LATE_PIN, retained)
    require(mid['baseline'] == baseline(ENTRY, PINS[ENTRY], ENTRY_FRAME)
            and late['baseline'] == baseline(MID, MID_PIN, MID_FRAME)
            and all(entry[key] == mid[key] == late[key] for key in ('bound_sha256', 'scheduled_inputs', 'observed_inputs'))
            and late['bound_sha256']['source_romfs_index'] == INDEX_SHA,
            'estate_cinematic_exact_replay_chain_changed')
    entry_cut = capture_cut(ENTRY, entry, entry_stat, ENTRY_FRAME)
    mid_cut = capture_cut(MID, mid, mid_stat, MID_FRAME)
    start, last_starters, stop = [capture_cut(LATE, late, late_stat, frame) for frame in LATE_FRAMES]
    require(all(row[3] <= entry_cut for row in entry_rows) and all(row[3] <= mid_cut for row in mid_rows)
            and 0 < start < last_starters < TARGET[3] <= stop < 360_000 and rows[TARGET[0] - 1] == TARGET,
            'estate_cinematic_exact_observer_witness_changed')
    before = entry_rows + [row for row in rows if row[3] <= start]
    window = [row for row in rows if start < row[3] <= stop]
    fresh = [row for row in window if not overlap_count(before, row[1], row[1] + row[2])]
    require(len(window) == 228 and fresh == [TARGET] and not overlap_count(mid_rows, TARGET[1], TARGET[1] + TARGET[2]),
            'estate_cinematic_exact_single_fresh_read_changed')
    return [entry_cut, mid_cut], [start, last_starters, stop]


def one_owner(starts, names, width, target):
    row, = archive_owner_rows(starts, names, width, [target])
    start, stop = row['read_start'], row['read_start'] + row['read_width']
    index = bisect_right(starts, start) - 1
    name = row['contained_owner']
    if row['exact_whole_named_owner_read']:
        detected = NAME.fullmatch(name)
        story_role = 'message' if (detected and detected['suffix'] in ('tbl', 'dat')
                                   and name.casefold().startswith('arc/messagedat')) else role(name)
        if story_role is not None:
            return {'coverage': 'whole_named_story_owner', 'owner': name, 'role_from_owner_name': story_role}
        return {'coverage': 'whole_named_owner_outside_story_roles'}
    if stop <= starts[0] or start >= starts[-1]:
        return {'coverage': 'outside_indexed_pack_intervals'}
    if index < 0 or stop > starts[index + 1]:
        return {'coverage': 'crossing_indexed_pack_boundary'}
    if name is not None:
        return {'coverage': 'contained_partial_named_owner'}
    whole = (start, stop) == (starts[index], starts[index + 1])
    return {'coverage': 'whole_unnamed_owner' if whole else 'contained_partial_unnamed_owner'}


def main():
    control_cuts, cinematic_cuts = checked_target()
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == INDEX_SHA, 'estate_cinematic_mounted_source_index_changed')
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    result = one_owner(starts, names, width, TARGET)
    require(source_stamp(IMAGE) == before, 'estate_cinematic_original_source_changed')
    print(json.dumps({'kind': 'violet_estate_cinematic_one_read_owner', 'fixed_read': TARGET,
                      'source_index_sha256': INDEX_SHA, 'control_final_frame_cuts_ms': control_cuts,
                      'cinematic_frame_cuts_ms': cinematic_cuts, 'role_is_filename_evidence_only': True,
                      'pack_payloads_opened': 0, **result}), flush=True)


if __name__ == '__main__':
    main()
