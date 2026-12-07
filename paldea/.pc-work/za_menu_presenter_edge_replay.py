"""Replay and verify one exact guest caller in the two existing menu-opening routes."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import za_academy_driver_menu_profile as driver
import za_station_menu_profile as station
from verify_violet_academy_walk_runtime import completed_run
from za_academy_independent_scene import ACTOR_DRIVER_MENU_EDGE_RUN as DRIVER_RUN
from za_menu_presenter_edge import CALLEE, EXPECTED_LR, VISIBLE_WINDOWS, require, sample_edge, self_test as sample_test
from za_native_station_profile_diff import MAX_LOG_BYTES, WORK, bounded_bytes, load_control, profile_identity, read_profile
from za_paldea_world_qa import sealed_receipt


STATION_RUN = 'za-station-menu-edge-01'
RUNS = {DRIVER_RUN: ('driver', driver, 'native_greeting_only', driver.AFTER_STATES[1]),
        STATION_RUN: ('station', station, station.BEFORE, station.AFTER[1])}
PROOF_SHA = '6563a3cfc89465746cb30db7d4c10dc95d180bdcd0171165e3dd7617bdbc05c2'
REVIEW = WORK / 'za-menu-presenter-edge-replay-review-01.json'
ENTRIES = (f'{CALLEE:x}',)


def check_control(control):
    raw = bounded_bytes(WORK / 'za-menu-presenter-edge-proof-01.json', 8 << 10)
    require(sha256(raw).hexdigest() == PROOF_SHA, 'The exact precomputed menu-edge proof changed')
    label = control.get('label')
    require(label in RUNS, 'Expected one of the two new scoped menu-edge labels')
    _, module, _, _ = RUNS[label]
    original, _ = load_control(WORK / f'unified-{module.RUNS[1]}.json' if module is station
                               else WORK / f'unified-za-{module.RUNS[1]}.json')
    expected = original | {'label': label, 'function_profile': {'frames': list(module.WINDOW), 'entries': list(ENTRIES)}}
    require(control == expected, 'The opening inputs or profile scope changed outside the one admitted entry')
    return module.check_control(original)


def control_file(label):
    return WORK / (f'unified-{label}.json' if label == STATION_RUN else f'unified-za-{label}.json')


def compare():
    review = json.loads(bounded_bytes(REVIEW, 16 << 10))
    require(set(review) == set(RUNS), 'Expected both reviewed one-entry opening replays')
    observations = {}
    identities = []
    for label, (menu, module, before, after) in RUNS.items():
        control, digest = load_control(control_file(label))
        registry_sha = check_control(control)
        run = module.QA / label
        job = f'paldea-unified-za-{label}' if menu == 'driver' else f'paldea-unified-{label}'
        completed_run(run, job, module.CAPTURES)
        driver.checked_review(run, review[label], after, captures=(module.CAPTURES[0], VISIBLE_WINDOWS[menu][1]), before=before)
        receipt = sealed_receipt(label, review[label]['receipt_sha256'])
        if menu == 'driver':
            require(driver.checked_registry(receipt)['sha256'] == registry_sha, 'The independent Academy registry changed')
        prior, old_identity = module.read_pair()
        identity = profile_identity(receipt, control, digest, module.WINDOW, entries=ENTRIES)
        require(identity == old_identity and prior[0].get(CALLEE, 0) == 0 and prior[1].get(CALLEE) == 1,
                'The exact seed and build or previous hold/open counts changed')
        identities.append(identity[1:])
        histogram = read_profile(run, module.WINDOW, allow_entry_samples=True)
        observations[menu] = sample_edge(bounded_bytes(run / 'game.log', MAX_LOG_BYTES), histogram, menu)
    require(identities[0] == identities[1], 'The sampled menus use different exact builds')
    return {'kind': 'za_shared_menu_opening_guest_edge_observed', 'static_proof_sha256': PROOF_SHA,
            'target_guest_entry': ENTRIES[0], 'matched_guest_link_register': f'{EXPECTED_LR:x}',
            'exclusive_opening_samples': observations, 'presenter_abi_or_selected_result_verified': False}


def preflight():
    for label in RUNS:
        control, _ = load_control(control_file(label))
        check_control(control)
    try:
        check_control(control | {'function_profile': control['function_profile'] | {'entries': [*ENTRIES, f'{EXPECTED_LR:x}']}})
    except ValueError:
        pass
    else:
        raise AssertionError('An extra profiler entry was admitted')
    sample_test()


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--run-control', type=Path)
    mode.add_argument('--preflight', action='store_true')
    args = parser.parse_args()
    if args.run_control:
        from run_unified_za_qa import main as run_hidden

        control, _ = load_control(args.run_control)
        check_control(control)
        require(args.run_control.resolve(strict=True) == control_file(control['label']), 'The controlled replay file path changed')
        raise SystemExit(run_hidden(args.run_control))
    if args.preflight:
        preflight()
        print('Both opening replays preserve the exact input and admit one entry. Sample negatives passed.')
    else:
        print(json.dumps(compare(), allow_nan=False), flush=True)
