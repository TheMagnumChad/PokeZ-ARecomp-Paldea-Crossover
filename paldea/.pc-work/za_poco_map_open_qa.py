"""Profile one native PLUS map open against an A-only signed Poco Continue."""

from argparse import ArgumentParser
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
from unittest.mock import patch

from verify_violet_academy_walk_runtime import completed_run, scoped_readback
from violet_scene_station_assets import LAYER as SCENE_LAYER
from za_academy_area_registry import FILE as REGISTRY_FILE, SAVE_BYTES, SAVE_MAIN
from za_academy_jump_point import FILE as JUMP_FILE
from za_native_station_profile_diff import (
    FINISH, MAX_FRAME_BYTES, MAX_LOG_BYTES, MAX_PROFILE_BYTES, MAX_ROWS, PRIVATE, QA, START, WORK,
    bounded_bytes, load_control, profile_identity, read_profile,
)
from za_poco_gare_arrival import ARRIVAL_MAIN_SHA, ARRIVAL_RECEIPT_SHA, CONTINUE_RECEIPT_SHA, admitted_continue
import za_poco_independent_scene as scene
import za_poco_native_field_links as field_links
from za_poco_spawner_row import LOOSE as TABLE_LAYER
import za_poco_terrain_contact_qa as terrain


RUNS = {'hold': 'poco-map-hold-01', 'open': 'poco-map-open-01', 'late': 'poco-map-open-late-01',
        'late-hold': 'poco-map-hold-late-01', 'opening': 'poco-map-opening-01'}
PLUS_ARMS = ('open', 'late', 'opening')
ENTRY = WORK / 'run_unified_za_qa.py'
ENTRY_SHA = 'a54a9d07efdaea83f2b63c2c319b27a99891905df66bbd21cb72ef6a12ea9369'
BASE_SHA = '4b01438fc2f0dd1428c040c061c1aea615c44e11acc538d1d3b318b8220abbe4'
FAILED_HOLD_RECEIPT = 'aae8de52846395243b00d2c9781a825da6c94f47023adee9d5126d31cc74e38a'
FAILED_HOLD_RELEASE = '059d3723fbecd0b379cf30a8fd36b8a9db67b1274e3630496649b0b3acf6c21d'
HELD_TRACE_SHA = '4c049f6f658142280fb997256d6895eb1b421d32e8d35b5633c0029e5627f4aa'
OPEN_AT, HOLD = 2460, 10
WINDOW = (2420, 2780)
FRAMES = (2180, 2400, 2600, 3400, 4230)
LATE_OPEN_AT = 3600
LATE_WINDOW = (3560, 4100)
LATE_FRAMES = (2180, 2600, 3400, 3540, 3750, 4050, 4230)
LATE_OPEN_RECEIPT = 'cee4706fb663fa0418217cd9dae1f7889728979c6d4fea9ca690692c79c1c7a3'
LATE_OPEN_FRAME = 'fd55fea6e5850467dea180ae7cd423d1dcae2781ebc388091f4eb5ddffbdd675'
LATE_HOLD_RECEIPT = '2e2a24706f5bc428e1390062a1d6b98c6a14810194cbf79b4d308140a9ee5b23'
LATE_HISTOGRAMS = {'late-hold': '7d4cbf938d1a7a1b3149e721e0e85447f4d07cab12599bc77f3bcf2bc3eb368e',
                   'late': 'c0bad0dc179da68588ac2b7584bf81770dc37830ebaf41097340b5047068d25d'}
OPENING_WINDOW = (3598, 3630)
MICRO_FRAMES = (3599, 3604, 3612, 3628)
OPENING_FRAMES = tuple(sorted((*LATE_FRAMES, *MICRO_FRAMES)))
CONTROLLER = re.compile(r'^\[input\] id 0 buttons (0x[0-9a-f]+|0) \(sampling ([1-9][0-9]*), lr [0-9a-f]+\)\r?$', re.M)


def require(test, reason):
    if not test:
        raise ValueError(reason)


def control_path(arm):
    return WORK / f'unified-za-{RUNS[arm]}.json'


def timing(arm):
    if arm == 'opening':
        return LATE_OPEN_AT, OPENING_WINDOW, OPENING_FRAMES
    return (LATE_OPEN_AT, LATE_WINDOW, LATE_FRAMES) if arm in ('late', 'late-hold') else (OPEN_AT, WINDOW, FRAMES)


def control(arm):
    base, digest = load_control(WORK / f'unified-za-{scene.OUTDOOR_FIELD_TRAVEL_RELOAD}.json')
    require(digest == BASE_SHA and base == terrain.TRAVEL_RELOAD_CONTROL, 'The signed Poco Continue control changed.')
    at, window, frames = timing(arm)
    inputs = f"{base['input']},{at}:PLUS:{HOLD}" if arm in PLUS_ARMS else base['input']
    expected = base | {'label': RUNS[arm], 'input': inputs, 'capture_frames': list(frames),
                       'function_profile': {'frames': list(window), 'entries': []}}
    actual, raw_sha = load_control(control_path(arm))
    require(actual == expected, 'Expected only the exact Poco map-open profiling control.')
    return actual, raw_sha


@contextmanager
def route(arm):
    expected, _ = control(arm)
    active = expected['label']
    base = scene.OUTDOOR_FIELD_TRAVEL_RELOAD
    original_check = terrain.check_control

    def check(candidate):
        require(candidate == expected, 'The private runner selected another Poco map control.')
        original_check(terrain.TRAVEL_RELOAD_CONTROL)

    aliases = ((scene, 'OUTDOOR_ARRIVAL_RELOADS'), (scene, 'OUTDOOR_FIELD_RUNS'), (scene, 'OUTDOOR_RUNS'),
               (field_links, 'OUTDOOR_FIELD_RUNS'),
               (terrain, 'OUTDOOR_ARRIVAL_RELOADS'), (terrain, 'OUTDOOR_RUNS'))
    with ExitStack() as stack:
        for module, name in aliases:
            values = getattr(module, name)
            require(type(values) is tuple and base in values and active not in values, 'The exact Poco arrival allowlist changed.')
            stack.enter_context(patch.object(module, name, (*values, active)))
        require(all(active not in values for values in (scene.OUTDOOR_ZONE_WRAPPER_RUNS, scene.OUTDOOR_VISIBLE_RUNS,
                                                       scene.OUTDOOR_HOLDER_RUNS, scene.OUTDOOR_WILD_ZONE_RUNS)),
                'The map probe must mount the signed clean Poco fixture.')
        stack.enter_context(patch.object(terrain, 'check_control', check))
        yield


def entrypoint():
    source = bounded_bytes(ENTRY, 128 << 10)
    require(sha256(source).hexdigest() == ENTRY_SHA, 'The ordinary hidden Z-A runner changed.')
    namespace = {'__name__': 'isolated_poco_map_open', '__file__': str(ENTRY)}
    exec(compile(source, str(ENTRY), 'exec'), namespace)
    return namespace['main']


def controller(log, arm):
    edges = list(CONTROLLER.finditer(log))
    samples = [int(edge[2]) for edge in edges]
    expected = [1, 0, 0x400, 0] if arm in PLUS_ARMS else [1, 0]
    require(log.count('[input] scripted run: keyboard, mouse and controllers ignored') == 1
            and log.count('[input] id 0 buttons ') == len(edges)
            and [int(edge[1], 16) for edge in edges] == expected
            and samples == sorted(set(samples)),
            'The controlled inputs did not deliver only the exact A and selected PLUS edges.')
    if arm in PLUS_ARMS:
        _, window, _ = timing(arm)
        starts, finishes = list(START.finditer(log)), list(FINISH.finditer(log))
        require(len(starts) == len(finishes) == 1
                and int(starts[0][1]) == window[0]
                and tuple(map(int, finishes[0].groups()[2:])) == window
                and edges[1].end() < starts[0].start() < edges[2].start() < edges[3].end() < finishes[0].start(),
                'The delivered PLUS press and release did not fall inside the exact function profile.')


def recover_hold(path, native):
    job = f'paldea-unified-za-{RUNS["hold"]}'
    raw = bounded_bytes(PRIVATE / 'runs' / job / 'profile.json', 16 << 10)
    release = json.loads(raw)
    require(sha256(raw).hexdigest() == FAILED_HOLD_RELEASE and path == QA / RUNS['hold']
            and (release['label'], release['status'], release['exit_code']) == (job, 'failed', 1)
            and release['all_children_exited'] is release['lease_released'] is True
            and (native['exit_code'], native['screenshots'], native['poco_terrain_contact_error'])
                == (0, len(FRAMES), 'Expected the exact private independent field dependency run')
            and native['staged_romfs_mounted'] is True,
            'The exact released hold and its isolated wrapper failure changed.')
    reference = admitted_continue()
    area, reload = reference['poco_terrain_scene'], reference['poco_terrain_reload']
    scene_rows = area['files']
    children = area['native_field_dependencies']['files']
    tables = reload['native_spawn_table_delivery']['files']
    require(area['area'] == scene.AREA and tuple(row['logical_path'] for row in scene_rows)
            == (scene.REGISTRY, scene.SCENE, scene.NUMBERED, scene.COLLIDER)
            and len(children) == 2 and len(tables) == 3,
            'The clean released Poco receipt changed its exact scene, child or table inventory.')

    rows = []
    for source, layer in ((scene_rows, SCENE_LAYER), (children, SCENE_LAYER), (tables, TABLE_LAYER)):
        for item in source:
            name = item['logical_path']
            relative = REGISTRY_FILE if name == scene.REGISTRY else layer / name
            require(relative.is_relative_to(Path('mods')) and '..' not in relative.parts,
                    'A sealed hold mount path escaped its private layer.')
            rows.append({'logical_path': name, 'relative_file': relative.as_posix(), 'size': item['expected_bytes'],
                         'sha256': item['mounted_sha256']})
    data = path / 'data'
    mods = data / 'mods'
    require(mods.resolve(strict=True) == mods and not (data / JUMP_FILE).exists()
            and {item.relative_to(data).as_posix() for item in mods.rglob('*') if item.is_file()}
            == {row['relative_file'] for row in rows}, 'The held private mount inventory differs from its signed reference.')
    original = QA / scene.OUTDOOR_FIELD_TRAVEL_RUN / SAVE_MAIN
    copied = path / SAVE_MAIN
    require(not copied.samefile(original) and all(sha256(bounded_bytes(item, SAVE_BYTES)).hexdigest() == ARRIVAL_MAIN_SHA
                                                  for item in (original, copied)),
            'The private held main differs from its authenticated native Poco source.')
    readback = scoped_readback(path, rows)
    complete = {row['logical_path'] for row in readback['files'] if row['complete_native_read_range']}
    require(readback['trace_sha256'] == HELD_TRACE_SHA
            and complete == {row['logical_path'] for row in rows if row['logical_path'] != scene.SCENE},
            'The held run did not fully read all eight required numbered scene and table files.')
    return {'original_wrapper_status': 'failed', 'failed_release_sha256': FAILED_HOLD_RELEASE,
            'reference_continue_receipt_sha256': CONTINUE_RECEIPT_SHA, 'native_exit_code': 0,
            'trace_sha256': HELD_TRACE_SHA, 'exact_private_mount_files': len(rows), 'complete_native_read_files': len(complete),
            'byte_identical_signed_main_verified': True, 'jump_override_absent': True}


def readback(arm, *, released):
    expected, control_sha = control(arm)
    _, window, capture_frames = timing(arm)
    label = expected['label']
    path = QA / label
    raw = bounded_bytes(path / 'receipt.json', 64 << 10)
    native = json.loads(raw)
    digest = sha256(raw).hexdigest()
    recovered = released and arm == 'hold' and digest == FAILED_HOLD_RECEIPT
    if released and not recovered:
        completed_run(path, f'paldea-unified-za-{label}', capture_frames)
    identity = profile_identity(native, expected, control_sha, window)
    require(identity[0] == ARRIVAL_MAIN_SHA, 'The held or opened run used a different native Poco Seed.')
    if recovered:
        recovery = recover_hold(path, native)
    else:
        saved = native['poco_terrain_reload']
        require(saved['fresh_resume_main_sha256'] == ARRIVAL_MAIN_SHA
                and saved['native_arrival_receipt_sha256'] == ARRIVAL_RECEIPT_SHA
                and native['poco_terrain_scene']['area'] == scene.AREA
                and all(saved[key] is True for key in ('passed', 'byte_identical_independent_main_verified',
                        'saved_native_area_preserved', 'same_ordered_complete_party_records', 'no_jump_point_override',
                        'both_exact_numbered_child_reads_verified')), 'The native signed Poco field or its private save changed.')
    controller(bounded_bytes(path / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace'), arm)
    counts = read_profile(path, window)
    require(0 < len(counts) < MAX_ROWS, 'The owned native function histogram is empty or saturated.')
    frames = {str(frame): sha256(bounded_bytes(path / 'data' / 'build' / 'frames' / f'frame_{frame:05}.png',
                                               MAX_FRAME_BYTES)).hexdigest() for frame in capture_frames}
    report = {'run': label, 'native_receipt_sha256': digest, 'profile_frames': list(window), 'profile_entry_count': len(counts),
              'capture_sha256': frames, 'native_saved_area': scene.AREA, 'plus_delivered': arm in PLUS_ARMS,
              'map_visual_review_pending': True}
    if recovered:
        report['recovered_closed_hold_readback'] = recovery
    return counts, identity, report


def run(arm):
    main = entrypoint()
    with route(arm):
        status = main(control_path(arm))
    if status == 0:
        _, _, report = readback(arm, released=False)
        print(json.dumps(report), flush=True)
    return status


def compare(*, late=False):
    hold_arm, open_arm, post = ('late-hold', 'late', '3750') if late else ('hold', 'open', '2600')
    hold, hold_identity, hold_report = readback(hold_arm, released=True)
    opened, open_identity, open_report = readback(open_arm, released=True)
    require(hold_identity == open_identity, 'The hold and map-open used different private main, host or game library.')
    require(hold_report['capture_sha256'][post] != open_report['capture_sha256'][post],
            'The exact paired post-PLUS captures do not distinguish the two images.')
    if late:
        require(open_report['native_receipt_sha256'] == LATE_OPEN_RECEIPT
                and open_report['capture_sha256'][post] == LATE_OPEN_FRAME,
                'The exact positively reviewed late map receipt or capture changed.')
        open_report['map_visual_review_pending'] = False
        open_report['readable_map_observed_at_frame'] = int(post)
    candidates = sorted(opened.keys() - hold.keys(), key=lambda address: (opened[address], address))
    return {'kind': 'za_poco_map_open_vs_hold_profile', 'hold': hold_report, 'open': open_report,
            'same_private_seed_host_library': True, 'open_only_count': len(candidates),
            'open_only_low_count_candidates': [{'entry': hex(address), 'open_calls': opened[address]}
                                               for address in candidates[:24]],
            'map_open_dispatch_confirmed': False}


def opening_shortlist(narrow, wide, held):
    narrow_exclusive = narrow.keys() - held.keys()
    repeated = narrow_exclusive & wide.keys()
    ordered = sorted(repeated, key=lambda address: (narrow[address], wide[address], address))
    return {'narrow_absent_from_wide_hold_count': len(narrow_exclusive), 'also_in_wide_open_count': len(repeated),
            'retained_once_in_narrow_count': sum(narrow[address] == 1 for address in repeated),
            'low_count_candidates': [{'entry': hex(address), 'narrow_calls': narrow[address], 'wide_open_calls': wide[address]}
                                     for address in ordered[:24]]}


def compare_opening():
    narrow, identity, narrow_report = readback('opening', released=True)
    held, hold_identity, hold_report = readback('late-hold', released=True)
    wide, wide_identity, wide_report = readback('late', released=True)
    require(identity == hold_identity == wide_identity, 'The three opening comparisons used different save, host or library.')
    require((hold_report['native_receipt_sha256'], wide_report['native_receipt_sha256'], wide_report['capture_sha256']['3750'])
            == (LATE_HOLD_RECEIPT, LATE_OPEN_RECEIPT, LATE_OPEN_FRAME)
            and all(sha256(bounded_bytes(QA / RUNS[arm] / 'fnprof.txt', MAX_PROFILE_BYTES)).hexdigest() == pin
                    for arm, pin in LATE_HISTOGRAMS.items()),
            'The released wide opening or A-only reference changed.')
    wide_report['map_visual_review_pending'] = False
    wide_report['readable_map_observed_at_frame'] = 3750
    return {'kind': 'za_poco_map_conservative_opening_shortlist', 'narrow_open': narrow_report, 'wide_hold': hold_report,
            'wide_open': wide_report, 'same_private_seed_host_library': True, 'exact_narrow_hold_available': False,
            **opening_shortlist(narrow, wide, held), 'map_open_dispatch_confirmed': False}


def self_test():
    left, _ = control('hold')
    right, _ = control('open')
    late, _ = control('late')
    late_hold, _ = control('late-hold')
    opening, _ = control('opening')
    assert left | {'label': right['label'], 'input': left['input'] + ',2460:PLUS:10'} == right
    assert FRAMES[1] < WINDOW[0] < OPEN_AT < OPEN_AT + HOLD < FRAMES[2] <= WINDOW[1] < left['stop_frame']
    assert set(terrain.RELOAD_CONTROL['capture_frames']).issubset(FRAMES)
    assert late['input'] == '900:A:10,3600:PLUS:10'
    assert late_hold | {'label': late['label'], 'input': late_hold['input'] + ',3600:PLUS:10'} == late
    assert 3400 < 3540 < LATE_WINDOW[0] < LATE_OPEN_AT < LATE_OPEN_AT + HOLD < 3750 < 4050 < LATE_WINDOW[1] < 4230
    assert set(terrain.RELOAD_CONTROL['capture_frames']).issubset(LATE_FRAMES)
    assert opening == late | {'label': RUNS['opening'], 'capture_frames': list(OPENING_FRAMES),
                              'function_profile': {'frames': list(OPENING_WINDOW), 'entries': []}}
    assert OPENING_WINDOW[0] < MICRO_FRAMES[0] < LATE_OPEN_AT < LATE_OPEN_AT + HOLD < MICRO_FRAMES[-1] < OPENING_WINDOW[1]
    assert len(OPENING_FRAMES) <= 18 and set(LATE_FRAMES).issubset(OPENING_FRAMES)
    projection = opening_shortlist({1: 1, 2: 1, 3: 2, 4: 1}, {1: 7, 2: 2, 3: 3}, {2: 1})
    assert projection == {'narrow_absent_from_wide_hold_count': 3, 'also_in_wide_open_count': 2,
                          'retained_once_in_narrow_count': 1, 'low_count_candidates': [
                              {'entry': '0x1', 'narrow_calls': 1, 'wide_open_calls': 7},
                              {'entry': '0x3', 'narrow_calls': 2, 'wide_open_calls': 3}]}
    main = entrypoint()

    class DryRun(Exception):
        pass

    for arm in RUNS:
        active = RUNS[arm]
        with route(arm):
            scoped_check = terrain.check_control

            def dry(candidate):
                scoped_check(candidate)
                raise DryRun

            with patch.object(terrain, 'check_control', dry):
                try:
                    main(control_path(arm))
                except DryRun:
                    pass
                else:
                    raise AssertionError('The normal runner did not hit the exact Poco gate.')
            assert active in scene.OUTDOOR_FIELD_RUNS and active in terrain.OUTDOOR_ARRIVAL_RELOADS
            path = QA / active
            with patch.object(type(path), 'resolve', autospec=True, side_effect=lambda path, **_: path), \
                    patch.object(field_links, 'released_report', side_effect=DryRun) as preflight:
                try:
                    field_links.read_child_files(path, {'proof': {}, 'rows': []})
                except DryRun:
                    preflight.assert_called_once_with(field_links.PREFLIGHT_JOB, field_links.FIELD_PREFLIGHT_SHA)
                else:
                    raise AssertionError('The actual child dependency readback did not reach its clean preflight.')
        assert active not in scene.OUTDOOR_RUNS and active not in terrain.OUTDOOR_ARRIVAL_RELOADS
        assert active not in field_links.OUTDOOR_FIELD_RUNS

    def line(bits, sample):
        return f'[input] id 0 buttons {bits:#x} (sampling {sample}, lr 70012d59fc)'

    first = ['[input] scripted run: keyboard, mouse and controllers ignored', line(1, 1803), line(0, 1823)]
    controller('\n'.join(first), 'hold')
    start = f'[fnprof] on at frame {WINDOW[0]}'
    end = f'[fnprof] 3 functions, written fnprof.txt (frames {WINDOW[0]}-{WINDOW[1]})'
    press, release = line(0x400, 4923), line(0, 4943)
    controller('\n'.join([*first, start, press, release, end]), 'open')
    late_start = f'[fnprof] on at frame {LATE_WINDOW[0]}'
    late_end = f'[fnprof] 3 functions, written fnprof.txt (frames {LATE_WINDOW[0]}-{LATE_WINDOW[1]})'
    controller('\n'.join([*first, late_start, line(0x400, 7203), line(0, 7223), late_end]), 'late')
    controller('\n'.join([*first, late_start, late_end]), 'late-hold')
    opening_start = f'[fnprof] on at frame {OPENING_WINDOW[0]}'
    opening_end = f'[fnprof] 3 functions, written fnprof.txt (frames {OPENING_WINDOW[0]}-{OPENING_WINDOW[1]})'
    controller('\n'.join([*first, opening_start, line(0x400, 7203), line(0, 7223), opening_end]), 'opening')
    for wrong in ([start, line(0x8, 4923), release, end], [press, start, release, end]):
        try:
            controller('\n'.join([*first, *wrong]), 'open')
        except ValueError:
            continue
        raise AssertionError('A travel-menu input or out-of-window PLUS passed.')
    print('Exact controls, scoped aliases, normal runner gate and synthetic controller edges passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', choices=tuple(RUNS))
    mode.add_argument('--compare', action='store_true')
    mode.add_argument('--compare-late', action='store_true')
    mode.add_argument('--compare-opening', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.compare_opening:
        print(json.dumps(compare_opening(), allow_nan=False), flush=True)
    elif args.compare or args.compare_late:
        print(json.dumps(compare(late=args.compare_late), allow_nan=False), flush=True)
    else:
        raise SystemExit(run(args.run))
