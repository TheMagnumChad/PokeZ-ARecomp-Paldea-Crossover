"""Compare sealed Violet Poco Fly traces without opening any pack payload."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re

from violet_mesagoza_arrival_owners import (
    HEX, IMAGE, PACK_ARCHIVE, PROBE, STOCK_BUILD_ID, bounded, capture_name, frame_stamp,
    json_input, load_archive_index, read_replay, require, select_cuts, source_stamp,
)
from violet_opening_yard_owners import overlap_count
from violet_poco_path_owner_delta import extent, named_owners


WORK = Path(__file__).resolve().parent
HOLD = 'bedroom-route-supplied-poco-fly-hold-01'
COMMIT = 'bedroom-route-supplied-poco-fly-01'
COMMIT_SHA = '539dbb1c5fc0554af726f85695fd24f79bbd0e9249bf4bb8e5fd922c770128a7'
PLAN_SHA = {HOLD: '781b3639a4afe88a829367f8b5819b00c865d89fb8070adf4200c2b6f57f1e3f',
            COMMIT: 'df4eb69bc8d1ba2e377198fadffe0a5e1bc2e0fc5b3333af0d15f9bb05c2d663'}
SEED_SHA = '6afc8111c773d6e9bd747436867074e8c3f11fa42db6de89ab5bec826956e010'
MAIN_SHA = 'e71cb9764f528332e5ee67bc81808abb9fbb3a687d386a9660238356768eea2a'
BASELINE_SHA = 'c1b5affde514ba30ccb122670eaaf429bb2aa5a69fea2f6f1b2939ebda6eaf73'
PREFIX = ['2100 A 10', '4210 Y 10', '4600 RCLICK 10', '5250 LSTICK 14500 -25500 13', '5880 A 10', '6810 A 10']
CONFIRM = '7540 A 10'
# The stock reference shows the map at 5580, the affirmative prompt by 7080, and the lighthouse by 7680.
FRAMES = [3780, 4380, 5580, 7380, 7680, 8580]
OWNER_LIMIT = 18
NAVIGATION_ORDINALS = (2759, 2760, 2761)
FILENAME_HINTS = {
    'map_interface': re.compile(r'^arc/ymap\.trpak$|(?:^|/)ui/|layout|\.truis\.trpak$', re.I),
    'map_destination': re.compile(r'field.?map|map.?(?:view|menu|point|pin|icon|marker|jump)|point.?name|'
                                  r'destin|fly|fast.?travel|jump.?point', re.I),
    'arrival_scene': re.compile(r'lighthouse|world/?scene|world/?map|encount', re.I),
    'arrival_terrain': re.compile(r'terrain|height.?map|landmark|cliff|\.tr(?:trr|col|terrain)\.trpak$', re.I),
    'arrival_navigation': re.compile(r'nav(?:igation|mesh)|influence.?map|\.(?:trnav|trnvm|imap)\.trpak$', re.I),
}


def filename_hints(name):
    return [role for role, pattern in FILENAME_HINTS.items() if pattern.search(name)]


def plan(label, expected):
    path = WORK / f'story-violet-reference-{label.removeprefix("bedroom-route-")}.json'
    raw, _ = bounded(path, 8 << 10)
    record = json.loads(raw)
    require(sha256(raw).hexdigest() == PLAN_SHA[label] and record['script'] == expected
            and record['baseline'] == 'resume-supplied-main-01' and record['baseline_frame'] == FRAMES[0]
            and record['capture'] == [1680, FRAMES[-1], 300]
            and record['supplied_seed'] == {'receipt_sha256': SEED_SHA, 'main_sha256': MAIN_SHA},
            'The exact private Poco Fly plan changed.')


def capture_cuts(root, receipt, trace_stat):
    names = {frame: capture_name(frame) for frame in FRAMES}
    stamps = {frame: frame_stamp(root, receipt, (name, receipt['frame_sha256'][name]))
              for frame, name in names.items()}
    birth = getattr(trace_stat, 'st_birthtime_ns', trace_stat.st_ctime_ns)
    return select_cuts(FRAMES, stamps, birth, None, FRAMES[0])


def navigation_crosscheck(held, committed, held_named, commit_named, cuts, ordinals):
    owner_by_ordinal = {row[3]: key for key, group in commit_named.items() for row in group if row[3] in ordinals}
    reports = []
    for ordinal in ordinals:
        require(1 <= ordinal <= len(committed), 'An exact navigation trace ordinal is missing.')
        _, at, size, millis = committed[ordinal - 1]
        lower, upper = cuts
        require(lower < millis <= upper, 'An exact navigation trace ordinal left its capture bracket.')
        exact_held = [i for i, (_, offset, read, _) in enumerate(held, 1) if (offset, read) == (at, size)]
        report = {'commit_read_ordinal': ordinal, 'commit_observer_ms': millis,
                  'archive_read_start': at, 'read_bytes': size,
                  'held_exact_read_count': len(exact_held), 'held_exact_read_ordinals': exact_held[:OWNER_LIMIT],
                  'held_candidate_range_overlap_count': overlap_count(held, at, at + size), 'named_owner': None}
        key = owner_by_ordinal.get(ordinal)
        if key is not None:
            name, start, end = key
            commit_window = [row for row in commit_named[key] if lower < row[2] <= upper]
            held_matches = held_named.get(key, ())
            report['named_owner'] = {
                'owner': name, 'archive_interval_start': start, 'indexed_bytes': end - start,
                'filename_hints': filename_hints(name),
                'commit_read_is_entire_indexed_owner': (at, at + size) == (start, end),
                'commit_navigation_window_covers_entire_owner': extent(commit_window, start, end)['indexed_prefix_read_bytes'] == end - start,
                'held_owner_overlap_count': overlap_count(held, start, end),
                'held_contained_read_count': len(held_matches),
                'held_contained_read_ordinals': [row[3] for row in held_matches[:OWNER_LIMIT]],
                'held_trace_covers_entire_owner': extent(held_matches, start, end)['indexed_prefix_read_bytes'] == end - start
                if held_matches else False,
            }
        reports.append(report)
    return reports


def compare(held, committed, held_cuts, commit_cuts, index, *, navigation_ordinals=NAVIGATION_ORDINALS):
    held_named, held_coverage = named_owners(held, *index)
    commit_named, commit_coverage = named_owners(committed, *index)

    def new_owners(named, full_trace, lower, upper):
        earlier = [row for row in full_trace if row[3] <= lower]
        complete = {}
        for key, group in named.items():
            _, start, end = key
            window = [row for row in group if lower < row[2] <= upper]
            if not window or overlap_count(earlier, start, end):
                continue
            proof = extent(window, start, end)
            if proof['indexed_prefix_read_bytes'] == end - start:
                complete[key] = proof
        return complete

    def summarize(left, right, *, immediate=None):
        keys = (left.keys() & right.keys()) if immediate is None else right.keys()
        hints = {key: filename_hints(key[0]) for key in keys}
        ordered = sorted(keys, key=lambda key: (not hints[key], right[key]['first_read_ordinal'], key))
        owners = []
        for key in ordered[:OWNER_LIMIT]:
            name, start, end = key
            row = dict(owner=name, archive_interval_start=start, indexed_bytes=end - start,
                       map_or_scene_filename_hint=bool(hints[key]), filename_hints=hints[key],
                       commit_first_read_ordinal=right[key]['first_read_ordinal'])
            if immediate is None:
                row['held_first_read_ordinal'] = left[key]['first_read_ordinal']
            else:
                row['complete_by_first_arrival_capture'] = key in immediate
            owners.append(row)
        return {'complete_owner_count': len(ordered), 'omitted_from_shortlist': max(0, len(ordered) - OWNER_LIMIT),
                'owners': owners}

    phases = {}
    for i, label in enumerate(('map_open_before_navigation', 'destination_navigation', 'confirmation_prompt_before_commit')):
        phases[label] = summarize(new_owners(held_named, held, *held_cuts[i:i + 2]),
                                  new_owners(commit_named, committed, *commit_cuts[i:i + 2]))
    late = new_owners(commit_named, committed, commit_cuts[3], commit_cuts[5])
    immediate = new_owners(commit_named, committed, commit_cuts[3], commit_cuts[4])
    commit_only = {key: value for key, value in late.items() if not overlap_count(held, *key[1:])}
    phases['commit_through_arrival_absent_entire_hold'] = summarize({}, commit_only, immediate=immediate)
    return {'phases': phases, 'named_read_join_counts': {'held': held_coverage, 'committed': commit_coverage},
            'navigation_candidate_crosscheck': navigation_crosscheck(held, committed, held_named, commit_named,
                                                                    commit_cuts[1:3], navigation_ordinals)}


def run(hold_sha, reviewed_hold_sha):
    require(HEX.fullmatch(hold_sha) and (reviewed_hold_sha is None or HEX.fullmatch(reviewed_hold_sha)),
            'Expected the released hold receipt SHA and optional reviewed terminal prompt SHA.')
    plan(HOLD, PREFIX)
    plan(COMMIT, PREFIX + [CONFIRM])
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True),
            'The sealed stock Violet archive observer changed.')
    held_root, held, held_rows, held_stat = read_replay(HOLD, hold_sha, PREFIX, probe)
    commit_root, committed, commit_rows, commit_stat = read_replay(COMMIT, COMMIT_SHA, PREFIX + [CONFIRM], probe)
    require(held['baseline'] == committed['baseline'] and held['bound_sha256'] == committed['bound_sha256']
            and held['baseline']['receipt_sha256'] == BASELINE_SHA
            and all((receipt['supplied_seed_receipt_sha256'], receipt['supplied_main_sha256']) == (SEED_SHA, MAIN_SHA)
                    for receipt in (held, committed)), 'Expected the same baseline, game and authenticated Violet seed.')
    expected = []
    for row in PREFIX + [CONFIRM]:
        tick, rest = row.split(' ', 1)
        expected.append({'input': rest.rsplit(' ', 1)[0], 'tick': int(tick), 'present': int(tick)})
    require(held['observed_inputs'] == expected[:-1] and committed['observed_inputs'] == expected,
            'The exact six-input hold and seven-input commitment diverged before the final A.')
    if reviewed_hold_sha is not None:
        frame_stamp(held_root, held, (capture_name(FRAMES[-1]), reviewed_hold_sha))
    held_cuts = capture_cuts(held_root, held, held_stat)
    commit_cuts = capture_cuts(commit_root, committed, commit_stat)
    source_index, _ = bounded(IMAGE.parent / 'index.json', 64 << 20)
    require(sha256(source_index).hexdigest() == committed['bound_sha256']['source_romfs_index'],
            'The pinned Violet source index changed.')
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    report = compare(held_rows, commit_rows, held_cuts, commit_cuts, (starts, names, width))
    require(source_stamp(IMAGE) == before, 'The original Violet RomFS stamp changed.')
    return report | {'kind': 'violet_poco_fly_confirm_vs_hold_owner_metadata', 'held_receipt_sha256': hold_sha,
                     'commit_receipt_sha256': COMMIT_SHA, 'held_trace_sha256': held['archive_trace']['trace_sha256'],
                     'commit_trace_sha256': committed['archive_trace']['trace_sha256'],
                     'capture_frames': FRAMES, 'coarse_capture_to_trace_ms': {'held': held_cuts, 'commit': commit_cuts},
                     'held_end_prompt_reviewed': reviewed_hold_sha is not None,
                     'held_end_frame_sha256': held['frame_sha256'][capture_name(FRAMES[-1])],
                     'pack_payloads_opened': 0, 'runtime_callers_or_combined_region_switch_verified': False}


def self_test():
    subject = PACK_ARCHIVE.encode('ascii')
    index = ((16, 26, 36, 46, 56, 66, 76), ('boot', 'map', 'destination', 'prompt', 'arrival', 'overlap'), 76)
    held = [(subject, at, size, ms) for at, size, ms in (
        (16, 10, 1), (26, 4, 15), (30, 6, 16), (36, 10, 22), (46, 10, 32), (67, 1, 52))]
    committed = [(subject, at, size, ms) for at, size, ms in (
        (16, 10, 1), (26, 10, 15), (36, 10, 22), (46, 10, 32), (56, 7, 44), (63, 3, 49), (66, 10, 51))]
    cuts = (10, 20, 30, 40, 50, 60)
    phases = compare(held, committed, cuts, cuts, index, navigation_ordinals=())['phases']
    assert [[row['owner'] for row in phase['owners']] for phase in phases.values()] == [
        ['map'], ['destination'], ['prompt'], ['arrival']]
    assert phases['commit_through_arrival_absent_entire_hold']['owners'][0]['complete_by_first_arrival_capture'] is True
    shifted = compare(held, committed[:-2] + [(subject, 63, 3, 53)], cuts, cuts, index, navigation_ordinals=())['phases']
    assert shifted['commit_through_arrival_absent_entire_hold']['owners'][0]['complete_by_first_arrival_capture'] is False
    assert filename_hints('arc/ymap.trpak') == ['map_interface']
    assert filename_hints('arc/lang/en/point_name.trmsg.trpak') == ['map_destination']
    assert filename_hints('arc/field/05_01.trtrr.trpak') == ['arrival_terrain']
    assert filename_hints('arc/field/05_01.trnvm.trpak') == ['arrival_navigation']

    index = ((16, 26, 36, 46), ('arc/ymap.trpak', 'arc/field/a.trnvm.trpak', None), 46)
    held = [(subject, 16, 10, 21), (subject, 27, 3, 22), (subject, 44, 2, 23)]
    committed = [(subject, 16, 10, 22), (subject, 26, 4, 23), (subject, 30, 6, 24), (subject, 36, 10, 25)]
    rows = compare(held, committed, cuts, cuts, index, navigation_ordinals=(1, 2, 4))['navigation_candidate_crosscheck']
    assert rows[0]['held_exact_read_ordinals'] == [1] and rows[0]['named_owner']['held_trace_covers_entire_owner']
    assert rows[1]['held_exact_read_count'] == 0 and rows[1]['held_candidate_range_overlap_count'] == 1
    assert rows[1]['named_owner']['commit_navigation_window_covers_entire_owner']
    assert not rows[1]['named_owner']['commit_read_is_entire_indexed_owner']
    assert rows[1]['named_owner']['held_contained_read_ordinals'] == [2]
    assert rows[2]['named_owner'] is None and rows[2]['held_candidate_range_overlap_count'] == 1


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--hold-receipt-sha256')
    parser.add_argument('--reviewed-held-prompt-sha256')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps(run(args.hold_receipt_sha256, args.reviewed_held_prompt_sha256), allow_nan=False), flush=True)
