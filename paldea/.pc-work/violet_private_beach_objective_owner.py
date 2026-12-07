"""Attribute only original packs newly read when the existing Private Beach card opens."""

from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
import json
import re

from violet_opening_yard_owners import checked_replay, overlap_count
from violet_poco_path_owner_delta import frame_stamp
from violet_retained_field_owners import IMAGE, PROBE, bounded, fingerprints, require
from violet_scene_bedroom_render_closure import verify_source_index
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


HOLD = 'bedroom-route-estate-quaxly-map-01'
CARD = 'bedroom-route-estate-quaxly-beach-marker-01'
CHECKPOINT = 'bedroom-route-estate-quaxly-save-02'
PINS = {HOLD: 'd98dcb48f3ecea56bc55095d6d1e02f252b50192474ba3dcf30647e8fd23f38e',
        CARD: 'dff22d08eddc623e5dc5511db56fa2ce9781d6d104ec37e1797eeb924beecf65'}
PRE, SHOWN = 'f07080.png', 'f07480.png'
PREFIX = ['2100 A 10', '4210 X 10', '4710 A 10', '5230 A 10', '5480 B 10', '5980 Y 10', '6500 RCLICK 10']
SELECT = ['7240 LSTICK 18000 5280 8', '7800 A 10']
TRACE_ROW_CAP, WINDOW_ROW_CAP, RESULT_CAP = 3000, 48, 8


def history(label, reference):
    raw, _ = bounded(PROBE / 'qa' / label / 'receipt.json', 64 << 10)
    require(sha256(raw).hexdigest() == PINS[label], 'private_beach_original_receipt_changed')
    trace = json.loads(raw)['archive_trace']
    digest, count = trace['trace_sha256'], trace['successful_reads']
    require(re.fullmatch(r'[0-9a-f]{64}', digest) and 0 < count <= TRACE_ROW_CAP, 'private_beach_trace_outside_bound')
    return checked_replay(label, (PINS[label], digest, count, CHECKPOINT), reference)


def window(held, card, card_stat):
    base = {'run': HOLD, 'receipt_sha256': PINS[HOLD], 'frame': 7080,
            'frame_sha256': held['frame_sha256'][PRE], 'checkpoint': CHECKPOINT}
    require(card['baseline'] == base and held['bound_sha256'] == card['bound_sha256']
            and held['scheduled_inputs'] == PREFIX and card['scheduled_inputs'] == PREFIX + SELECT
            and len(held['observed_inputs']) == len(PREFIX) and len(card['observed_inputs']) == len(PREFIX + SELECT)
            and held['observed_inputs'] == card['observed_inputs'][:len(PREFIX)],
            'private_beach_original_common_map_input_changed')
    nudge, choose = card['observed_inputs'][-2:]
    require(nudge['input'] == 'LSTICK 18000 5280' and 7240 <= nudge['tick'] < 7248 and 7080 < nudge['present'] < 7480
            and choose['input'] == 'A' and 7800 <= choose['tick'] < 7810 and 7480 < choose['present'],
            'private_beach_card_not_bracketed_before_confirmation')
    frame_stamp(PROBE / 'qa' / HOLD, held, (PRE, base['frame_sha256']))
    birth = getattr(card_stat, 'st_birthtime_ns', card_stat.st_ctime_ns)
    pre, shown = [(frame_stamp(PROBE / 'qa' / CARD, card, (name, card['frame_sha256'][name])) - birth) // 1_000_000
                  for name in (PRE, SHOWN)]
    require(0 < pre < shown <= 210_000 and shown - pre < 18_000, 'private_beach_capture_clock_outside_bound')
    return pre, shown


def named_role(name):
    name = name.casefold()
    if name.startswith('arc/messagedatenglish') and name.endswith(('.tbl.trpak', '.dat.trpak')):
        return 'english_display_text_candidate'
    if name.startswith(('arc/worlddata', 'arc/worldscene')) and name.endswith(('.bin.trpak', '.trscn.trpak')) and any(
            word in name for word in ('quest', 'mission', 'scenario', 'event', 'trainer')):
        return 'named_scenario_or_trainer_resource_candidate'
    return None


def read_window(held, card, cuts):
    pre, shown = cuts
    before = [row for row in card if row[3] <= pre]
    relevant = [row for row in card if pre < row[3] <= shown]
    if len(relevant) > WINDOW_ROW_CAP:
        return 'capture_window_above_bound', len(relevant), []
    new = [row for row in relevant if not overlap_count(held, row[1], row[1] + row[2])
           and not overlap_count(before, row[1], row[1] + row[2])]
    return ('new_ranges_to_attribute' if new else 'no_new_whole_candidate_owner'), len(relevant), new


def candidates(rows, starts, names, size):
    found = {}
    for ordinal, at, width, millis in rows:
        require(0 <= at < at + width <= size, 'private_beach_storage_range_outside_archive')
        i = bisect_right(starts, at) - 1
        if not (0 <= i < len(names) and names[i] and (starts[i], starts[i + 1]) == (at, at + width)):
            continue
        name = names[i]
        role = named_role(name)
        if role:
            found.setdefault(name, {'owner': name, 'candidate_filename_role': role, 'first_read_ordinal': ordinal,
                                    'observer_millis': millis, 'archive_offset': at, 'whole_owner_bytes': width})
    if len(found) > RESULT_CAP:
        return 'exact_owner_count_above_bound', []
    return ('bounded_candidate_owners' if found else 'no_new_whole_candidate_owner'), list(found.values())


def probe():
    reference = fingerprints()
    held, held_rows, _ = history(HOLD, reference)
    card, card_rows, stat = history(CARD, reference)
    cuts = window(held, card, stat)
    status, count, rows = read_window(held_rows, card_rows, cuts)
    owners = []
    if rows:
        verify_source_index()
        stamp = source_stamp(IMAGE)
        starts, names, size, _ = load_archive_index(IMAGE)
        status, owners = candidates(rows, starts, names, size)
        require(source_stamp(IMAGE) == stamp, 'private_beach_original_archive_changed')
    return {'kind': 'violet_private_beach_objective_owner', 'retained_qa_receipts_sha256': PINS,
            'status': status, 'coarse_archive_read_window_ms': cuts, 'exact_reviewed_card_frame': 7480,
            'rows_in_coarse_window': count, 'new_nonoverlapping_ranges_to_attribute': len(rows),
            'new_whole_named_candidates': owners, 'pack_payloads_opened': 0,
            'native_trace_clock_joined_to_presents': False, 'objective_event_identity_verified': False,
            'placed_trainer_or_roster_key_verified': False}


def self_test():
    holds = [(1, 210, 4, 8)]
    trace = [(1, 300, 4, 5), (2, 100, 100, 12), (3, 200, 100, 13), (4, 300, 100, 14),
             (5, 410, 90, 15), (6, 500, 100, 16), (7, 600, 100, 35)]
    starts = tuple(range(100, 801, 100))
    names = ('arc/messagedatEnglishscriptmission.tbl.trpak', 'arc/worlddataeventfirst.bin.trpak',
             'arc/worlddataeventsecond.bin.trpak', 'arc/worlddataeventthird.bin.trpak',
             'arc/uiicons.bntx.trpak', 'arc/worlddataeventfourth.bin.trpak', None)
    _, count, rows = read_window(holds, trace, (10, 20))
    status, found = candidates(rows, starts, names, 800)
    assert status == 'bounded_candidate_owners' and count == 5 and [row['owner'] for row in found] == [names[0]]
    assert candidates(read_window(holds + [(2, 100, 1, 8)], trace, (10, 20))[2], starts, names, 800)[0] == 'no_new_whole_candidate_owner'
    assert read_window(holds, trace * 10, (10, 20))[0] == 'capture_window_above_bound'
    print('Whole-owner, partial control overlap, preloaded, unrelated, and row cap checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
