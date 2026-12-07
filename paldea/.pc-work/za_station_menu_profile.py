"""Intersect exact menu-opening entry counts from the Driver and the native station."""

from argparse import ArgumentParser
from hashlib import sha256
import json

from verify_violet_academy_walk_runtime import completed_run
from za_academy_driver_menu_profile import checked_review, read_pair as driver_pair
from za_native_scene_delivery import QA
from za_native_station_bench_saved_pose import SOURCE, SOURCE_MAIN_SHA
from za_native_station_profile_diff import (
    MAX_PROFILE_BYTES, WORK, bounded_bytes, check_visual, load_control, owned_window, profile_identity, read_profile,
)
from za_native_station_third_consent_trace import CONSENT, HISTORIES, history
from za_paldea_world_qa import sealed_receipt
from za_academy_driver_decline_profile import frame_digest, read_pair as decline_pair


RUNS = ('za-station-menu-hold-01', 'za-station-menu-open-01')
WINDOW, CAPTURES, STOP = (8085, 8231), (8080, 8130, 8230), 8270
OPEN = ',8090:A:10'
EXPECTED_TAIL = ',8460:DOWN:10,8750:A:10'
REFERENCE_FRAMES = {7860: '5599524f042059709f91e5e764962a56d9c6c208223f4ed286d968928755e99d',
                    8230: '2b9c93ad49353f0039bc4f15f5c038005c47441202a7b7e59654a071e5f46dfd'}
SOURCE_RECEIPT_SHA = '881a14fdc925a16d01e176d5f33d3de33421bbbfecf9152bede852fe67850039'
BEFORE = 'station_prompt_only'
AFTER = (BEFORE, 'native_two_options_visible')
REVIEW = WORK / 'za-station-menu-review-01.json'
SETTLED_JOB = 'paldea-unified-za-academy-driver-decline-compare-01'
SETTLED_SHA = 'b740fdb466e73a1c76cb56c78c2c7c5ada4f37747779004797bdeb31451c6f28'
SETTLED_RECEIPT_SHA = '353e40a80416463e2518412d20f32efcc307d37734540047036902de4c103c0b'
SETTLED_PROFILE_SHA = '75192fd47a9ea432bcb9503848d5a497ec9965815b74d64ec9d60bb7f560fdc0'
CONFIRM_PINS = {
    'stay': 'd708461a816b9b70241dd46c439d29e35c18d57c7e9c3cb280d46afcd09a8c10',
    'leave': '3ecdab663b79e8db41bf5f26698f2e8510900fc05e7810dae9a77a9697a6aeac',
}
CONFIRM_REVIEW_SHA = '2f8b072c45483533f071358abc6c82494e9b03ece28b508c1bf40886d4d07469'


def check_control(control):
    label = control['label']
    prior, digest = load_control(WORK / f'unified-{CONSENT}.json')
    prefix, separator, tail = prior['input'].partition(OPEN)
    expected = dict(prior, label=label, input=prefix + (OPEN if label == RUNS[1] else ''), stop_frame=STOP,
                    capture_frames=list(CAPTURES), function_profile={'frames': list(WINDOW), 'entries': []})
    if (label not in RUNS or control != expected or digest != HISTORIES[CONSENT][0]
            or prior['qa_save_seed'] != SOURCE or separator != OPEN or tail != EXPECTED_TAIL):
        raise ValueError('Expected the exact original Station route with at most the one menu-opening press')
    history(CONSENT)
    seed = sealed_receipt(SOURCE, SOURCE_RECEIPT_SHA)
    if (seed['exit_code'] != 0 or not seed['known_host_and_game_library'] or not seed['source_romfs_unchanged']
            or any(frame_digest(QA / CONSENT, frame) != expected for frame, expected in REFERENCE_FRAMES.items())):
        raise ValueError('The exact Station save or reviewed prompt and open-menu frames changed')


def read_pair():
    review = json.loads(bounded_bytes(REVIEW, 16 << 10))
    if set(review) != set(RUNS) or review[RUNS[0]]['after']['sha256'] == review[RUNS[1]]['after']['sha256']:
        raise ValueError('Expected distinct reviewed held and open Station menus')
    counts, identities = [], []
    for label, state in zip(RUNS, AFTER, strict=True):
        control, sha = load_control(WORK / f'unified-{label}.json')
        check_control(control)
        run = QA / label
        completed_run(run, f'paldea-unified-{label}', CAPTURES)
        checked_review(run, review[label], state, captures=CAPTURES, before=BEFORE)
        receipt = sealed_receipt(label, review[label]['receipt_sha256'])
        identities.append(profile_identity(receipt, control, sha, WINDOW))
        counts.append(read_profile(run, WINDOW))
    if identities[0] != identities[1] or identities[0][0] != SOURCE_MAIN_SHA:
        raise ValueError('The exact Station seed, host or guest library differs across menu-open controls')
    return counts, identities[0]


def intersection(driver, station):
    driver_hold, driver_open = driver
    station_hold, station_open = station
    driver_added = driver_open.keys() - driver_hold.keys()
    station_added = station_open.keys() - station_hold.keys()
    common = driver_added & station_added
    rising = {at for at in driver_open.keys() & station_open.keys()
              if driver_open[at] > driver_hold.get(at, 0) and station_open[at] > station_hold.get(at, 0)}
    ranked = sorted(common, key=lambda at: (driver_open[at] + station_open[at], at))
    return {'driver_menu_open_only_entries': len(driver_added), 'station_menu_open_only_entries': len(station_added),
            'open_only_in_both_menus_count': len(common), 'higher_in_both_menus_count': len(rising),
            'single_call_in_both_open_only_count': sum(driver_open[at] == station_open[at] == 1 for at in common),
            'bounded_common_open_only_entries': [{'entry': hex(at), 'driver_open_calls': driver_open[at],
                                                  'station_open_calls': station_open[at]} for at in ranked[:16]]}


def settled_driver_profile(driver_identity):
    import za_academy_driver_decline_profile as decline
    from za_native_hotel_saved_pose_compare import released_report

    prior = released_report(SETTLED_JOB, SETTLED_SHA)
    label = decline.RUNS[0]
    control, digest = load_control(WORK / f'unified-za-{label}.json')
    registry = decline.check_control(control)
    run = QA / label
    completed_run(run, f'paldea-unified-za-{label}', decline.CAPTURES)
    visual = json.loads(bounded_bytes(decline.REVIEW, 16 << 10))[label]
    decline.inspect_review(label, visual, decline.REVIEWS[0])
    native = sealed_receipt(label, SETTLED_RECEIPT_SHA)
    if (visual['receipt_sha256'] != SETTLED_RECEIPT_SHA
            or decline.checked_registry(native)['sha256'] != registry['sha256']
            or profile_identity(native, control, digest, decline.WINDOW) != driver_identity
            or prior['frames'] != list(decline.WINDOW) or prior['reviewed_decline_and_hold_verified'] is not True
            or prior['same_stock_build_and_signed_save'] is not True
            or sha256(bounded_bytes(run / 'fnprof.txt', MAX_PROFILE_BYTES)).hexdigest() != SETTLED_PROFILE_SHA):
        raise ValueError('The exact sealed settled Driver menu or its matched profile identity changed')
    counts = read_profile(run, decline.WINDOW)
    if len(counts) != prior['hold_entries']:
        raise ValueError('The exact settled Driver menu entry count changed')
    return counts


def settled_candidates(driver, station, late):
    driver_hold, driver_open = driver
    station_hold, station_open = station
    entries = (driver_open.keys() & station_open.keys()) - (driver_hold.keys() | station_hold.keys() | late.keys())
    return sorted(at for at in entries if driver_open[at] == station_open[at] == 1)


def confirm_candidates(decline, stay, leave, driver_open, station_open):
    held, confirmed = decline
    cohort = (confirmed.keys() & stay.keys() & leave.keys()) - (held.keys() | driver_open.keys() | station_open.keys())
    single = sorted(at for at in cohort if confirmed[at] == stay[at] == leave[at] == 1)
    return sorted(cohort), single


def compare_confirmations():
    review_raw = bounded_bytes(QA / 'station-branch-review-05.json', 16 << 10)
    if sha256(review_raw).hexdigest() != CONFIRM_REVIEW_SHA:
        raise ValueError('The released Station choice review changed')
    reviews = json.loads(review_raw)
    controls = [load_control(WORK / f'unified-za-supplied-station-{role}-05.json') for role in CONFIRM_PINS]
    window, selected, pressed, released = owned_window(*(control for control, _ in controls))
    confirmations, identities = [], []
    for (role, pin), (control, digest) in zip(CONFIRM_PINS.items(), controls, strict=True):
        run = QA / control['label']
        completed_run(run, f'paldea-unified-za-{control["label"]}', control['capture_frames'])
        check_visual(run, control, reviews[role], role, selected, pressed, released, window[1])
        identities.append(profile_identity(sealed_receipt(control['label'], pin), control, digest, window))
        confirmations.append(read_profile(run, window))
    if identities[0] != identities[1] or reviews['stay']['response']['sha256'] == reviews['leave']['response']['sha256']:
        raise ValueError('The Station confirmation pair lost its common seed/build or distinct outcomes')

    decline, decline_id = decline_pair()
    driver, driver_id = driver_pair()
    station, station_id = read_pair()
    if decline_id != driver_id or any(identity[1:] != decline_id[1:] for identity in (*identities, station_id)):
        raise ValueError('The comparison requires the same exact native build and the same Academy setup')
    cohort, single = confirm_candidates(decline, *confirmations, driver[1], station[1])
    return {'station_confirmation_window': window, 'station_confirm_frame': pressed,
            'academy_decline_hold_and_both_station_choices_verified': True,
            'same_native_build_verified': True, 'profile_build_sha256': list(decline_id[1:]),
            'excluded_academy_hold_and_both_menu_open_windows': True,
            'remaining_confirmation_entry_candidates': len(cohort), 'confirmation_candidates': [hex(at) for at in cohort],
            'single_entry_in_all_three_windows': len(single),
            'single_entry_candidates': [hex(at) for at in single], 'selection_callback_verified': False}


def compare(*, settled_negative=False):
    driver, driver_identity = driver_pair()
    station, station_identity = read_pair()
    if driver_identity[1:] != station_identity[1:]:
        raise ValueError('The station and Driver profiles must use the identical host and guest library')
    result = {'station_profile_frames': WINDOW, 'exact_build_and_independent_signed_seeds_verified': True,
              **intersection(driver, station), 'native_presenter_or_return_binding_verified': False}
    if settled_negative:
        late = settled_driver_profile(driver_identity)
        entries = settled_candidates(driver, station, late)
        result['settled_driver_menu_negative'] = {'receipt_sha256': SETTLED_RECEIPT_SHA, 'settled_profile_entry_count': len(late),
                                                  'single_call_in_both_opens_absent_in_all_three_holds': len(entries),
                                                  'bounded_entry_sample': [hex(at) for at in entries[:16]]}
    return result


def preflight():
    for label in RUNS:
        control, _ = load_control(WORK / f'unified-{label}.json')
        check_control(control)
    try:
        check_control(dict(control, input=control['input'] + ',8240:A:10'))
    except ValueError:
        pass
    else:
        raise AssertionError('A second press was admitted to the Station menu profile')
    observed = intersection(({1: 1}, {1: 2, 2: 1, 3: 3}), ({1: 1}, {1: 2, 2: 1, 4: 4}))
    assert observed['open_only_in_both_menus_count'] == observed['single_call_in_both_open_only_count'] == 1
    assert observed['higher_in_both_menus_count'] == 2
    tracked = settled_candidates(({4: 1}, {1: 1, 2: 1, 3: 2, 4: 1, 5: 1}),
                                 ({5: 1}, {1: 1, 2: 1, 3: 1, 4: 1, 5: 1}), {2: 3})
    assert tracked == [1]
    assert settled_candidates(({}, {1: 1}), ({}, {1: 1}), {1: 1}) == []
    assert confirm_candidates(({3: 1}, {1: 1, 2: 2, 3: 1, 4: 1, 5: 1, 6: 1}),
                              {k: 1 for k in range(1, 7)}, {k: 1 for k in range(1, 6)}, {4: 1}, {5: 1}) == ([1, 2], [1])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--settled-driver-negative', action='store_true')
    mode.add_argument('--confirmations', action='store_true')
    args = parser.parse_args()
    if args.preflight:
        preflight()
        print('Both Station opening controls and cross-menu count comparison passed preflight.')
    elif args.confirmations:
        print(json.dumps(compare_confirmations(), allow_nan=False), flush=True)
    else:
        print(json.dumps(compare(settled_negative=args.settled_driver_negative), allow_nan=False), flush=True)
