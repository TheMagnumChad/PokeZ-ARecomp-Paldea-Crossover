"""Join repeated Violet Uva Academy courtyard arrival reads against the archive index."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_mesagoza_arrival_owners import PART_NAME, SCENE_NAME, read_replay
from violet_opening_yard_owners import overlap_count
from violet_poco_path_owner_delta import extent, frame_stamp, named_owners
from violet_scene_enrollment_attribution import (HEX, IMAGE, PACK_ARCHIVE, PROBE, STOCK_BUILD_ID,
                                                 bounded, capture_name, json_input, require, select_cuts)
from violet_scene_stage import source_stamp
from za_native_trace_packs import load_archive_index


DIRECT = 'bedroom-route-supplied-main-academy-direct-01'
REPEAT = 'bedroom-route-supplied-main-courtyard-save-01'
PREVIEW, ARRIVAL, REPEAT_BASELINE = 6580, 6980, 8180
CONFIRM_TICK = 6670
FLIGHT = ['2100 A 10', '4210 Y 10', '4600 RCLICK 10', '4950 ZL 10', '5400 LSTICK -4000 24000 20',
          '5810 A 10', '6240 A 10', '6670 A 10']
SAVE_SUFFIX = ['8410 RSTICK -24000 0 48', '9000 X 10', '9340 R 10', '9720 A 10']
GRAPHICS_NAME = re.compile(r'arc/field(?:_graphic)?/?(?:common_model|model|terrain)[a-z0-9_/]{1,160}'
                           r'\.(?:trmdl|trtrr|trcol|tracm|tranm|trmsh|trmbf)\.trpak')
REPORT_LIMIT = 12


def checked_flight(label, pin, script, probe):
    receipt_sha, preview_sha, arrival_sha = pin
    directory, replay, rows, trace_stat = read_replay(label, receipt_sha, script, probe)
    observed = replay['observed_inputs']
    require(len(observed) == len(script) and sum(row['present'] < ARRIVAL for row in observed) == len(FLIGHT),
            'academy_courtyard_exact_delivered_flight_changed')
    press = observed[len(FLIGHT) - 1]
    require(press['input'] == 'A' and CONFIRM_TICK <= press['tick'] < CONFIRM_TICK + 10
            and PREVIEW < press['present'] < ARRIVAL, 'academy_courtyard_affirmative_not_in_window')
    stamps = {frame: frame_stamp(directory, replay, (capture_name(frame), digest))
              for frame, digest in ((PREVIEW, preview_sha), (ARRIVAL, arrival_sha))}
    birth = getattr(trace_stat, 'st_birthtime_ns', trace_stat.st_ctime_ns if os.name == 'nt' else None)
    return replay, rows, select_cuts([PREVIEW, ARRIVAL], stamps, birth, None, PREVIEW)


def complete_owners(trace, starts, names, width, cuts):
    lower, upper = cuts
    groups, counts = named_owners(trace, starts, names, width, upper)
    before = [(n, start, size, ms) for n, (_, start, size, ms) in enumerate(trace, 1) if ms <= lower]
    complete = {}
    for (name, start, end), group in groups.items():
        window = [row for row in group if lower < row[2] <= upper]
        if not window or overlap_count(before, start, end):
            continue
        observed = extent(window, start, end)
        if observed['indexed_prefix_read_bytes'] == end - start:
            complete[(name, start, end)] = observed
    return complete, counts


def repeated_owners(direct, repeat):
    repeated = direct.keys() & repeat.keys()
    roles = {'world_scene_or_map_name': [], 'field_scene_part_name': [], 'field_graphics_owner_name': []}
    suffixes = Counter()
    for name, start, end in sorted(repeated, key=lambda key: direct[key]['first_read_ordinal']):
        stem, dot, suffix = name.removesuffix('.trpak').rpartition('.')
        suffixes[suffix if stem and dot and re.fullmatch(r'[a-z0-9]{1,12}', suffix) else 'other'] += 1
        if PART_NAME.fullmatch(name):
            role = 'field_scene_part_name'
        elif SCENE_NAME.fullmatch(name):
            role = 'world_scene_or_map_name'
        elif GRAPHICS_NAME.fullmatch(name):
            role = 'field_graphics_owner_name'
        else:
            continue
        key = (name, start, end)
        roles[role].append({'owner': name, 'archive_interval_start': start, 'archive_interval_bytes': end - start,
                            'direct': direct[key], 'repeat': repeat[key]})
    return {'complete_new_owner_counts': {'direct': len(direct), 'repeat': len(repeat), 'both': len(repeated)},
            'repeated_owner_suffix_counts': dict(suffixes),
            'candidate_counts': {role: len(rows) for role, rows in roles.items()},
            'candidate_owners': {role: rows[:REPORT_LIMIT] for role, rows in roles.items()}}


def main():
    parser = ArgumentParser(description=__doc__)
    for route in ('direct', 'repeat'):
        parser.add_argument('--' + route, nargs=3, required=True, metavar=('RECEIPT_SHA', 'YES_FRAME_SHA', 'ARRIVAL_FRAME_SHA'))
    args = parser.parse_args()
    require(args.direct[0] != args.repeat[0] and all(HEX.fullmatch(value) for value in args.direct + args.repeat),
            'academy_courtyard_two_reviewed_run_pins_required')
    probe = json_input(PROBE / 'receipt.json')
    require((probe['kind'], probe['stock_build'], probe['trace_subject'], probe['stock_inputs_unchanged'])
            == ('violet_reference_pack_trace_relink', STOCK_BUILD_ID, PACK_ARCHIVE, True), 'academy_courtyard_stock_probe_changed')
    direct, direct_rows, direct_cuts = checked_flight(DIRECT, args.direct, FLIGHT, probe)
    repeat, repeat_rows, repeat_cuts = checked_flight(REPEAT, args.repeat, FLIGHT + SAVE_SUFFIX, probe)
    baseline = repeat['baseline']
    require((baseline['run'], baseline['receipt_sha256'], baseline['frame'], baseline['frame_sha256'])
            == (DIRECT, args.direct[0], REPEAT_BASELINE, direct['frame_sha256'][capture_name(REPEAT_BASELINE)])
            and direct['bound_sha256'] == repeat['bound_sha256']
            and all(direct[key] == repeat[key] for key in ('supplied_seed_receipt_sha256', 'supplied_main_sha256'))
            and direct['observed_inputs'] == repeat['observed_inputs'][:len(FLIGHT)],
            'academy_courtyard_replayed_flight_or_shared_seed_changed')
    index, _ = bounded(IMAGE.parent / 'index.json', 64 * 1024**2)
    require(sha256(index).hexdigest() == direct['bound_sha256']['source_romfs_index'], 'academy_courtyard_source_index_changed')
    before = source_stamp(IMAGE)
    starts, names, width, _ = load_archive_index(IMAGE)
    first, first_counts = complete_owners(direct_rows, starts, names, width, direct_cuts)
    second, second_counts = complete_owners(repeat_rows, starts, names, width, repeat_cuts)
    report = repeated_owners(first, second)
    require(source_stamp(IMAGE) == before, 'academy_courtyard_original_romfs_changed')
    report.update(reviewed_scope='the outdoor Uva Academy arrival in Mesagoza',
                  coarse_yes_to_arrival_ms={'direct': direct_cuts, 'repeat': repeat_cuts},
                  time_basis='approximate alignment from trace creation to PNG write', reviewed_frame_numbers=[PREVIEW, ARRIVAL],
                  reviewed_arrival_frame_sha256={'direct': args.direct[2], 'repeat': args.repeat[2]},
                  trace_sha256={'direct': direct['archive_trace']['trace_sha256'], 'repeat': repeat['archive_trace']['trace_sha256']},
                  trace_join_counts={'direct': first_counts, 'repeat': second_counts},
                  exact_open_area_root_verified=False, pack_payloads_opened=0)
    print(json.dumps(report, allow_nan=False), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(json.dumps({'academy_courtyard_owner_join_failed': type(error).__name__,
                          'reason': str(error) if isinstance(error, ValueError) else None}), flush=True)
        sys.exit(1)
