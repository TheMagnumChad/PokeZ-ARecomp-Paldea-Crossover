"""Bracket the signed Poco pose markers with the exact host's post-flip log."""

from argparse import ArgumentParser
from bisect import bisect_left, bisect_right
from hashlib import sha256
import json
from math import dist
from pathlib import Path
import re
from types import FunctionType

import run_violet_poco_field_sample as base


RUN = 'poco-field-present-trace-01'
LABEL = f'paldea-violet-{RUN}'
HISTORICAL_LOG_SHA = '643fc667cb6a129750f37b26051f2290c61fdb48c92022494d68947574a7bfaf'
OBSERVER_SHA = 'b4150df21626f160d76962acf6f87dc36a096afecba673402388bd66d82fa7d7'
RUNNER_SHA = 'c0cb690f31f14402b6263d5c6757e48a332fb4155837c82da873efdac894441b'
CHECKPOINT = 'bedroom-route-supplied-poco-save-01'
CHECKPOINT_SHA = '7bb395b727846c3b935c203059449f97988d2c56220383b44899eeaf47edfa6e'
COMMITTED = (4_436_579, '826cf993cd1c1925a8525058631dc5362d607d11e874f383adeafdba34acc195')
PE_CHILD_SHA = '99daf2bbd1ae17bbc71f197ef7531210fa72d2cf1b57705ff1896f2b91f6af7e'
PE_PROFILE_SHA = '3fc5dfe19bb7f3ca2a996e568cafcaa47bf094b0f69324ed3092f5bbbeea63f1'
PE_LABEL = 'paldea-violet-karpur-present-trace-data-02'
CONTINUE = re.compile(r'\[host\] input: script frame ([0-9]{1,5}) tick (210[0-9]): A')
INSTALLED = '[host] lua mod:   PALDEA_POCO_FIELD installed'
PRESENT_PREFIX = '[host] present: frame '
MS = r'[0-9]+\.[0-9]{3}'
PRESENT = re.compile(rf'{re.escape(PRESENT_PREFIX)}([0-9]{{1,5}}) interval {MS} ms, game {MS} ms, '
                     rf'waited {MS} ms, {MS} ms past target')


def sealed(path, cap, digest):
    raw, _ = base.bounded(path, cap)
    base.require(sha256(raw).hexdigest() == digest, 'A pinned field-trace input changed.')
    return raw


def authority():
    base.require(sha256(Path(base.__file__).read_bytes()).hexdigest() == RUNNER_SHA,
                 'The private Poco field runner changed.')
    checkpoint = base.PROBE / 'qa' / CHECKPOINT / 'receipt.json'
    signed = json.loads(sealed(checkpoint, 64 * 1024, CHECKPOINT_SHA))
    base.require(base.POCO_PATH == CHECKPOINT and base.REVIEWED_COMMITS[CHECKPOINT] == (CHECKPOINT_SHA, COMMITTED)
                 and signed['passed'] is True and signed['source_checkpoint_unchanged'] is True
                 and signed['launcher_build'] == base.STOCK_BUILD_ID,
                 'The signed Poco checkpoint admission changed.')
    pe = base.PRIVATE / 'runs' / PE_LABEL
    slot = json.loads(sealed(pe / 'profile.json', 16 * 1024, PE_PROFILE_SHA))
    child = json.loads(sealed(pe / 'child.log', 16 * 1024, PE_CHILD_SHA))
    base.require(slot['label'] == PE_LABEL and slot['status'] == 'passed' and slot['exit_code'] == 0
                 and slot['lease_released'] is True and slot['all_children_exited'] is True
                 and child['host_sha256'] == base.HOST_SHA and child['host_bytes'] == 262_993_920
                 and child['format_and_present_option_readonly_data_complete'] is True
                 and child['exact_null_terminated_string_counts']['post_flip_format'] == 1,
                 'The exact post-flip format admission is unavailable.')
    old = base.PRIVATE / base.RUN
    observer = sealed(old / 'field-sample.lua', 16 * 1024, OBSERVER_SHA)
    historical = sealed(old / 'game.log', 16 * 1024**2, HISTORICAL_LOG_SHA)
    _, _, cohorts = pose_markers(historical.decode('utf-8', errors='replace').splitlines())
    base.require([len(rows) for rows in cohorts] == [6, 6], 'The exact historical pose cohorts changed.')
    return observer


def pose_markers(lines):
    input_edges, installs, detaches = [], [], []
    cohorts = [[], []]
    for position, line in enumerate(lines):
        if line.startswith('[host] input: script frame '):
            found = CONTINUE.fullmatch(line)
            base.require(found is not None, 'Unexpected scripted input in the field replay.')
            input_edges.append((position, *map(int, found.groups())))
        elif line == INSTALLED:
            installs.append(position)
        elif line.startswith('PALDEA_POCO_FIELD detached'):
            base.require(line == 'PALDEA_POCO_FIELD detached samples=2', 'Incomplete field observer detach.')
            detaches.append(position)
        elif line.startswith('PALDEA_POCO_FIELD sample='):
            found = base.PLAYER.fullmatch(line)
            base.require(found is not None, 'Malformed field pose marker.')
            sample, count, *coords = found.groups()
            xyz = tuple(map(float, coords))
            base.require(int(count) <= 128 and all(abs(value) <= 1_000_000 for value in xyz),
                         'Field pose marker exceeded the observer bounds.')
            cohorts[int(sample) - 1].append((position, count, xyz))
    first, second = cohorts
    base.require(len(input_edges) == 1 and len(first) == len(second) == len(installs)
                 and len(first) in (1, 6) and bool(detaches)
                 and input_edges[0][0] < first[0][0] and installs[-1] < first[0][0]
                 and first[-1][0] < second[0][0] <= detaches[0] and second[-1][0] < detaches[-1]
                 and all(len({row[1:] for row in cohort}) == 1 for cohort in cohorts)
                 and dist(first[0][2], second[0][2]) <= 0.1,
                 'Expected two ordered, stable field pose cohorts and the signed Continue edge.')
    return input_edges[0], len(detaches), cohorts


def trace_receipt(log):
    lines = log.splitlines()
    (delivery, input_frame, input_tick), detaches, cohorts = pose_markers(lines)
    positions, frames = [], []
    for position, line in enumerate(lines):
        if line.startswith(PRESENT_PREFIX):
            found = PRESENT.fullmatch(line)
            base.require(found is not None, 'Malformed post-flip frame marker.')
            frame = int(found[1])
            base.require(not frames or frame > frames[-1], 'Post-flip frame counters must strictly increase.')
            positions.append(position)
            frames.append(frame)
    samples = []
    for sample, cohort in enumerate(cohorts, 1):
        before = bisect_left(positions, cohort[0][0]) - 1
        after = bisect_right(positions, cohort[-1][0])
        base.require(before >= 0 and positions[before] > delivery and after < len(frames),
                     'A field pose cohort lacks a post-Continue flip on either side.')
        samples.append({'sample': sample, 'marker_repeats': len(cohort),
                        'post_flip_before': frames[before], 'post_flip_after': frames[after],
                        'frame_counter_gap': frames[after] - frames[before]})
    return {'kind': 'violet_poco_field_present_trace', 'host_sha256': base.HOST_SHA,
            'pe_format_receipt_sha256': PE_CHILD_SHA, 'observer_sha256': OBSERVER_SHA,
            'scripted_continue_only': True, 'continue_delivery_render_counter': input_frame,
            'continue_delivery_game_tick': input_tick, 'post_flip_markers': len(frames),
            'first_post_flip_counter': frames[0], 'last_post_flip_counter': frames[-1],
            'unobserved_counters_between_first_and_last': frames[-1] - frames[0] + 1 - len(frames),
            'field_pose_brackets': samples, 'ordered_stable_pose_cohorts': True,
            'observer_detach_markers': detaches}


def run():
    observer = authority()
    out = base.PRIVATE / RUN

    def hold(command, destination, env, captures, deadline):
        base.require(destination == out and command[0] == str(base.HOST) and 'TOTK_TRACE' not in env,
                     'Expected the original isolated field runner and host.')
        return base.isolated_hold(command, destination, env | {'TOTK_TRACE': 'present'}, captures, deadline)

    def receipt(log):
        raw, _ = base.bounded(out / 'game.log', 16 * 1024**2)
        base.require(raw.decode('utf-8', errors='replace').replace('\r\n', '\n') == log
                     and sealed(out / 'field-sample.lua', 16 * 1024, OBSERVER_SHA) == observer
                     and base.bounded(out / 'input.txt', 64)[0] == base.CONTINUE,
                     'The private replay log, observer or Continue input changed.')
        return dict(trace_receipt(log), game_log_sha256=sha256(raw).hexdigest(),
                    checkpoint_receipt_sha256=CHECKPOINT_SHA)

    bindings = dict(base.main.__globals__, RUN=RUN, observer_source=lambda levels: observer,
                    isolated_hold=hold, field_receipt=receipt)
    FunctionType(base.main.__code__, bindings)(levels=False)


def self_test():
    def flip(frame):
        return f'{PRESENT_PREFIX}{frame} interval 1.000 ms, game 1.000 ms, waited 0.000 ms, 0.000 ms past target'

    detach = 'PALDEA_POCO_FIELD detached samples=2'
    first = 'PALDEA_POCO_FIELD sample=1 actors=0 player=1.00000000,2.00000000,3.00000000'
    second = first.replace('sample=1', 'sample=2')
    start = ['[host] input: script frame 1051 tick 2101: A', flip(1052)]
    tail = [flip(1062), second, detach, flip(1063)]
    single = [INSTALLED, *start, first, *tail]
    result = trace_receipt('\n'.join(single))
    assert result['field_pose_brackets'][0]['frame_counter_gap'] == 10
    assert result['unobserved_counters_between_first_and_last'] == 9
    assert result['continue_delivery_render_counter'] == 1051 and result['continue_delivery_game_tick'] == 2101
    six = [*[INSTALLED] * 6, *start, *[first] * 6, *tail[:1], *[second] * 6, *tail[-2:]]
    assert [row['marker_repeats'] for row in trace_receipt('\n'.join(six))['field_pose_brackets']] == [6, 6]
    for broken in (single[:-1], single + [flip(1063)], [*single, flip(1000)],
                   [*single, f'{PRESENT_PREFIX}1064 invalid'], [INSTALLED, first, *start, *tail],
                   [INSTALLED, *start, second, flip(1062), first, detach, flip(1063)],
                   [*six[:-3], second.replace('3.00000000', '4.00000000'), *six[-2:]]):
        try:
            trace_receipt('\n'.join(broken))
        except ValueError:
            continue
        raise AssertionError('Invalid trace passed.')
    print('Poco field present trace synthetic checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--run', action='store_true')
    args = parser.parse_args()
    if args.preflight:
        authority()
        print(json.dumps({'label': LABEL, 'host_sha256': base.HOST_SHA, 'pe_format_receipt_sha256': PE_CHILD_SHA,
                          'checkpoint_receipt_sha256': CHECKPOINT_SHA, 'observer_sha256': OBSERVER_SHA,
                          'historical_pose_cohort_repeats': [6, 6]}))
    elif args.self_test:
        self_test()
    else:
        run()
