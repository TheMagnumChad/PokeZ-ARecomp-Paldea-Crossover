"""Verify callers of the three native preview entries during a stock lock-on."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
import re

from build_za_hotel_host_clock import STOCK, STOCK_RECEIPT_SHA, digest, require
from verify_violet_academy_walk_runtime import completed_run
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA
from za_native_station_profile_diff import (
    HEX_SHA, MAX_FRAME_BYTES, MAX_LOG_BYTES, WORK, bounded_bytes, load_control, profile_identity, read_profile,
)
from za_wild_focus_profile import ANCHORS, BEFORE, controls, validate_capture_anchors
from za_wild_load_stack import SEED


RUN = 'stock-wild-focus-callers-01'
WINDOW = (3340, 3365)
SHOW_LOCK = 3360
ENTRIES = tuple(f'{entry:010x}' for entry in ANCHORS.values())
ENTRY_ROW = re.compile(r'\[x0\] f([0-9]{1,5}) ([0-9a-f]{10}) x0 [0-9a-f]{1,16} lr ([0-9a-f]{10})')
PREVIEW_RETURN, OWN_RETURN = 0x7000446E04, 0x7000602798


def capture_callers(log, counts):
    roles = {entry: role for role, entry in ANCHORS.items()}
    calls = []
    for line in log.splitlines():
        if not line.startswith('[x0]'):
            continue
        row = ENTRY_ROW.fullmatch(line)
        require(row is not None, 'Malformed exact native preview marker')
        frame, entry, caller = int(row[1]), int(row[2], 16), int(row[3], 16)
        require(WINDOW[0] <= frame <= WINDOW[1] and entry in roles and caller % 4 == 0
                and 0x7000000000 <= caller < 0x700a000000, 'Unexpected function, caller module or frame')
        calls.append((frame, entry, caller))
    observed = Counter(entry for _, entry, _ in calls)
    require(set(observed) == set(roles) and all(observed[entry] == counts.get(entry, 0) for entry in roles)
            and 0 < len(calls) <= 192, 'The exact caller sample disagrees with the complete profile counters')
    result = {}
    for entry, role in roles.items():
        selected = [(frame, caller) for frame, hit, caller in calls if hit == entry]
        result[role] = {'observations': len(selected), 'first_present': min(frame for frame, _ in selected),
                        'last_present': max(frame for frame, _ in selected),
                        'caller_returns': {hex(address): count for address, count in sorted(Counter(lr for _, lr in selected).items())}}
    judge = result['capture_judge']['caller_returns']
    roles_by_frame = defaultdict(list)
    for frame, entry, _ in calls:
        roles_by_frame[frame].append(roles[entry])
    return {'calling_observations': result, 'legacy_preview_origin_calls': judge.get(hex(PREVIEW_RETURN), 0),
            'legacy_own_catch_origin_calls': judge.get(hex(OWN_RETURN), 0),
            'one_judge_getter_accessor_in_order_per_observed_present': all(
                observed == list(ANCHORS) for observed in roles_by_frame.values()), 'register_argument_values_exported': False,
            'native_actor_or_placement_verified': False}


def main():
    args = ArgumentParser(description=__doc__)
    args.add_argument('--before-sha256', required=True)
    args.add_argument('--lock-sha256', required=True)
    review = args.parse_args()
    require(all(HEX_SHA.fullmatch(value) for value in vars(review).values()), 'Expected reviewed exact native frames')
    pair = released_report('paldea-unified-za-stock-wild-focus-profile-01',
                           '36bce07ac51c8eadd37a75eba9f1f3234e992b5d963e9333a8459cd0561b3134')
    require(pair['same_stock_checkpoint_and_build'] is True and all(
        row == {'rest_count': 0, 'aim_count': 109} for row in pair['capture_preview_counts'].values()),
        'The exact matching stock aim and rest result changed')
    validate_capture_anchors()
    control, pin = load_control(WORK / f'unified-za-{RUN}.json')
    _, (aim, _) = controls()
    require(control == aim | {'label': RUN, 'stop_frame': 3420, 'capture_frames': [BEFORE, SHOW_LOCK, 3400],
                              'function_profile': {'frames': list(WINDOW), 'entries': list(ENTRIES)}},
            'Expected the same admitted aim with only three exact observations and a shorter run')
    raw = bounded_bytes(STOCK / 'build-receipt.json', 16 << 10)
    require(sha256(raw).hexdigest() == STOCK_RECEIPT_SHA, 'The exact stock host build evidence changed')
    stock = json.loads(raw)
    run = QA / RUN
    completed_run(run, f'paldea-unified-za-{RUN}', control['capture_frames'])
    receipt = json.loads(bounded_bytes(run / 'receipt.json', 16 << 10))
    require(profile_identity(receipt, control, pin, WINDOW, entries=ENTRIES) == (SEED, stock['host_sha256'], stock['library_sha256'])
            and digest(run / 'save/save_0/main') == SEED and not (run / 'data/mods').exists(),
            'Expected the exact unchanged native host and disposable save')
    for frame, expected in ((BEFORE, review.before_sha256), (SHOW_LOCK, review.lock_sha256)):
        frame_file = run / 'data/build/frames' / f'frame_{frame:05d}.png'
        require(sha256(bounded_bytes(frame_file, MAX_FRAME_BYTES)).hexdigest() == expected, 'Reviewed native aim frame changed')
    counts = read_profile(run, WINDOW, allow_entry_samples=True)
    log = bounded_bytes(run / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace')
    print(json.dumps({'profile_window': WINDOW, 'reviewed_aim_frame': SHOW_LOCK, **capture_callers(log, counts)}), flush=True)


if __name__ == '__main__':
    main()
