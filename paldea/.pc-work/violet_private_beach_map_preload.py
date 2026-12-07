"""Attribute the fixed original Violet map-opening burst, without opening any pack."""

from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
import json
import re

from violet_opening_yard_owners import NAME, between, checked_rows, overlap_count, range_keys
from violet_poco_path_owner_delta import BASELINES, MAP, frame_stamp, read_control
from violet_private_beach_objective_owner import CARD, CHECKPOINT, HOLD, PINS, PREFIX, history
from violet_retained_field_owners import (IMAGE, PRIVATE, PROBE, READ_COUNT, RUN, TRACE_SHA, bounded,
                                          fingerprints, json_input, require)
from violet_scene_bedroom_render_closure import verify_source_index
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


CONTROL = 'resume-estate-quaxly-01'
CONTROL_SHA = '047fc9fdc3ce549d73e73a64e1475e8d0923681acdf35d9ba011f0ca78d3abed'
CONTROL_TRACE = 'bd40d0cbdd9147f605a7d3467ac50b2b14c830561559561723caf339386ab8df'
PRIOR = 'paldea-violet-private-beach-objective-owner-01'
PRIOR_SHA = 'b95e3bbdb90c70fd3588b7adbcce952552e696417e99656d65279b14521a9932'
FRAMES = {
    HOLD: (('f05880.png', '77399b7eef43cff54d6caac05780072b593ac46ba0ccd02a9bb99d1dd2218a1f'),
           ('f06180.png', '16e0631cfb367e8a3688820f04b342254703a248099bf8128909c8cb38b1f149')),
    CARD: (('f05880.png', '753716732771781a7356211a0858e50180216dd26a075e4855e6a1a2cff4ca38'),
           ('f06280.png', '7a8198f63abe9f1e392005eabf3c7bd5601dfc1401af6058c0231ecbc2cf5509')),
    MAP: (('f03780.png', '59ea499159f5dd8f3cb6cc396525f3684761696e70e53dfc87435a96be5913ce'),
          ('f04080.png', '46e5a5c4469fd8ff92bc8e60a3a015fb545ee1b1d1106f90cf0fee4401f97953')),
}
EXPECTED = frozenset(((5935496880, 85360), (5876273264, 464), (7548735472, 272), (2246055520, 688),
                      (6210631104, 2064), (6229149920, 1472), (4572701088, 608), (4532150176, 2656),
                      (571617424, 2160), (4117112608, 2224), (5336582416, 464), (3857395536, 23952),
                      (1094164672, 825296)))
DATA_MARKER = re.compile(r'fieldmap|map(?:point|pin|icon|marker)|(?:point|icon|marker)data|destination|scenario|quest|objective')
DATA_FORMATS = frozenset(('bin', 'tbl', 'dat', 'trscn', 'trwld'))


def prior_control():
    job = PRIVATE / 'runs' / PRIOR
    raw, _ = bounded(job / 'child.log', 16 * 1024)
    done, report = json_input(job / 'profile.json'), json.loads(raw)
    require(sha256(raw).hexdigest() == PRIOR_SHA
            and (done['label'], done['status'], done['exit_code']) == (PRIOR, 'passed', 0)
            and done['lease_released'] is True and done['all_children_exited'] is True
            and report['retained_qa_receipts_sha256'] == PINS and report['pack_payloads_opened'] == 0
            and report['status'] == 'no_new_whole_candidate_owner' and report['new_whole_named_candidates'] == [],
            'private_beach_previous_card_scope_changed')
    return report['coarse_archive_read_window_ms'][0]


def estate_no_map(retained, held):
    label = 'paldea-violet-reference-' + CONTROL
    done = json_input(PRIVATE / 'runs' / label / 'profile.json')
    run = PROBE / 'qa' / CONTROL
    body, _ = bounded(run / 'receipt.json', 64 * 1024)
    source = json.loads(body)
    require(sha256(body).hexdigest() == CONTROL_SHA
            and (done['label'], done['status'], done['exit_code']) == (label, 'passed', 0)
            and done['lease_released'] is True and done['all_children_exited'] is True
            and source['launcher_build'] == held['launcher_build'] == retained['launcher_build']
            and source['bound_sha256'] == held['bound_sha256'] and source['checkpoint'] == CHECKPOINT
            and source['scheduled_inputs'] == PREFIX[:4] and source['observed_inputs'] == held['observed_inputs'][:4]
            and source['source_checkpoint_unchanged'] is True and source['passed'] is True
            and source['archive_trace'] == dict(retained['archive_trace'], successful_reads=1279, trace_sha256=CONTROL_TRACE)
            and held['baseline'] == {'run': CONTROL, 'receipt_sha256': CONTROL_SHA, 'frame': 5280,
                                     'frame_sha256': source['frame_sha256']['f05280.png'], 'checkpoint': CHECKPOINT},
            'private_beach_premap_control_changed')
    return checked_rows(run, CONTROL_TRACE, 1279)[0]


def clock_cut(label, receipt, stamp):
    birth = getattr(stamp, 'st_birthtime_ns', stamp.st_ctime_ns)
    times = tuple((frame_stamp(PROBE / 'qa' / label, receipt, pin) - birth) // 1_000_000 for pin in FRAMES[label])
    require(0 < times[0] < times[1] < 150_000 and times[1] - times[0] < 8_000, 'violet_map_capture_bracket_changed')
    return times


def opening_burst(traces, controls, *, expected=EXPECTED):
    windows = [between(rows, cuts) for rows, cuts in traces]
    require(all(0 < len(rows) <= 48 for rows in windows), 'violet_map_read_bracket_bound')
    forbidden = tuple(row for rows in controls for row in rows) + tuple(
        row for rows, cuts in traces for row in rows if row[3] <= cuts[0])
    shared = set.intersection(*(range_keys(rows) for rows in windows))
    candidates = {key for key in shared if not overlap_count(forbidden, key[0], sum(key))}
    require(candidates == expected, 'violet_map_exact_shared_preload_ranges_changed')
    bursts = [[row for row in rows if row[1:3] in candidates] for rows in windows]
    require(all(len(rows) == len(expected) and rows[-1][3] - rows[0][3] <= 7
                for rows in bursts), 'violet_map_exact_preload_burst_changed')
    return {str(i): [rows[0][0], rows[-1][0]] for i, rows in enumerate(bursts, 1)}


def retained_burst():
    old_card_at = prior_control()
    retained = fingerprints()
    held, held_rows, held_stamp = history(HOLD, retained)
    card, card_rows, card_stamp = history(CARD, retained)
    coarse_held = clock_cut(HOLD, held, held_stamp)
    coarse_card = clock_cut(CARD, card, card_stamp)
    require(coarse_card[1] < old_card_at and card['baseline']['run'] == HOLD
            and card['baseline']['receipt_sha256'] == PINS[HOLD]
            and card['observed_inputs'][:len(PREFIX)] == held['observed_inputs']
            and all(row['input'] == 'Y' and row['tick'] == row['present'] == 5980
                    for row in (held['observed_inputs'][5], card['observed_inputs'][5])),
            'violet_map_open_does_not_precede_card_focus')
    map_rows, _ = read_control(MAP, retained)
    raw, _ = bounded(PROBE / 'qa' / MAP / 'receipt.json', 64 * 1024)
    require(sha256(raw).hexdigest() == BASELINES[MAP][4], 'violet_map_second_context_receipt_changed')
    _, map_stamp = checked_rows(PROBE / 'qa' / MAP, BASELINES[MAP][5], BASELINES[MAP][3])
    coarse_map = clock_cut(MAP, json.loads(raw), map_stamp)
    control_rows, _ = checked_rows(RUN, TRACE_SHA, READ_COUNT)
    traces = ((held_rows, coarse_held), (card_rows, coarse_card),
              ([(i, at, width, ms) for i, (_, at, width, ms) in enumerate(map_rows, 1)], coarse_map))
    return opening_burst(traces, (estate_no_map(retained, held), control_rows))


def exact_owners(starts, names, extent):
    suffixes = Counter()
    candidates = []
    for start, width in sorted(EXPECTED):
        stop = start + width
        require(0 < start < stop <= extent, 'violet_map_exact_preload_range_outside_archive')
        index = bisect_right(starts, start) - 1
        name = names[index] if 0 <= index < len(names) and (starts[index], starts[index + 1]) == (start, stop) else None
        match = NAME.fullmatch(name) if name else None
        suffix = match['suffix'] if match else 'unresolved_whole_named_owner'
        suffixes[suffix] += 1
        if suffix in DATA_FORMATS and DATA_MARKER.search(name.casefold()):
            candidates.append({'owner': name, 'exact_complete_indexed_bytes': width})
    return {'exact_whole_owner_kinds': dict(sorted(suffixes.items())), 'named_data_candidates': candidates}


def main():
    burst = retained_burst()
    verify_source_index()
    before = source_stamp(IMAGE)
    starts, names, extent, _ = load_archive_index(IMAGE)
    result = exact_owners(starts, names, extent)
    require(source_stamp(IMAGE) == before, 'violet_map_original_index_image_changed')
    print(json.dumps({'kind': 'violet_private_beach_original_map_preload', 'prior_card_scope_sha256': PRIOR_SHA,
                      'scoped_read_count': len(EXPECTED), 'whole_burst_ordinal_bounds_by_context': burst, **result,
                      'data_roles_by_filename_only': True, 'pack_payloads_opened': 0,
                      'original_quest_key_or_marker_position_verified': False}, allow_nan=False), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--retained-only', action='store_true')
    if parser.parse_args().retained_only:
        print(json.dumps({'shared_preload_ranges': len(EXPECTED), 'burst_ordinals': retained_burst()}), flush=True)
    else:
        main()
