"""Compare the reviewed stock Hotel exit pair and intersect the sealed ingress deltas."""

from hashlib import sha256
from heapq import nsmallest
import json

import za_native_hotel_door_profile_diff as ingress
from za_native_scene_delivery import QA
from za_native_station_profile_diff import MAX_PROFILE_BYTES, WORK, bounded_bytes, load_control, read_profile
from za_native_trace_packs import PRIVATE


BRANCHES = ('hold', 'leave')
WINDOW = (4440, 4470)
CAPTURES = (4440, 4470, 4800)
REVIEW = WORK / 'za-hotel-exit-clock-profile-review-01.json'
COMMON = ingress.COMMON + ',3660:A:10,4050:STICK_UP:48,4300:STICK_DOWN:112'
INGRESS_RUN = PRIVATE / 'runs/paldea-unified-za-hotel-door-clock-pre-read-diff-01/child.log'
INGRESS_PINS = {
    INGRESS_RUN: (16 << 10, 'd8cd6f9f6aa93f0090552233f0607656aa3fda1b2eb9e3cf3d3bc8c303b97cd5'),
    ingress.REVIEW: (16 << 10, '688e31fa19e0831c1c1aa62b487f46f7e79d41cbd0cc907d4cb7228dabf68829'),
    QA / 'za-hotel-door-clock-hold-01/receipt.json': (16 << 10, '210833cd73b77d329f4e8337946ae2aee06ee42c5c262d60084983f9d3046228'),
    QA / 'za-hotel-door-clock-enter-01/receipt.json': (16 << 10, '1e431b457c90dfb336dfc7fc1507104d541868d499d8df546c0d113bd91b64cb'),
    QA / 'za-hotel-door-clock-hold-01/fnprof.txt': (MAX_PROFILE_BYTES, 'd86082f8872eec62736b4f9fe7397f4d9b07e789ae776d9c1dd632aba57f2c2e'),
    QA / 'za-hotel-door-clock-enter-01/fnprof.txt': (MAX_PROFILE_BYTES, '5c6ab666fdf3bcd3ff22f4118c83f14b6af688aa9146d33a3c52a9a3f8a0f3d8'),
}


def check_controls(hold, leave):
    varied = {'label', 'input'}
    fixed = {'stop_frame', 'capture_frames', 'trace_reads', 'supplied_save_seed',
             'hotel_clock_probe', 'hotel_clock_expect_read', 'function_profile'}
    if (set(hold) - varied not in (fixed, fixed | {'render_at_1x'})
            or {k: v for k, v in hold.items() if k not in varied} != {k: v for k, v in leave.items() if k not in varied}
            or (hold['label'], leave['label']) != tuple(f'za-hotel-exit-clock-{branch}-01' for branch in BRANCHES)
            or (hold['input'], leave['input']) != (COMMON, COMMON + ',4450:A:10')
            or hold['stop_frame'] != 4860 or hold['capture_frames'] != list(CAPTURES)
            or hold['supplied_save_seed'] != 'lumiose-open-01'
            or any(hold[key] is not True for key in ('trace_reads', 'hotel_clock_probe', 'hotel_clock_expect_read'))):
        raise ValueError('Expected the exact stock exit pair with the common verified ingress and one added A')
    profile = hold['function_profile']
    if set(profile) - {'frames', 'entries'} or profile['frames'] != list(WINDOW) or profile.get('entries', []) != []:
        raise ValueError('Expected the exact bounded exit profile without X0 observations')


def check_prior_room_read(clock, exact_rows):
    before, after, _ = ingress.positive_read_bounds(clock, exact_rows, ingress.sample_ticks(clock))
    if after is None or after >= WINDOW[0]:
        raise ValueError('The original complete Hotel read lacks a same-run after-read sample before the exit profile')
    return [before, after]


def read_control_run(branch, control, digest, review):
    run, receipt, exact_rows = ingress.read_context(control, digest, WINDOW)
    location = 'hotel_interior' if branch == 'hold' else 'outside_hotel'
    ingress.check_review(run, control, branch, review, frames=(CAPTURES[0], CAPTURES[-1]), location=location,
                         prompt_observed=False)
    bracket = check_prior_room_read(receipt['hotel_clock_probe'], exact_rows)
    return read_profile(run, WINDOW), bracket


def sealed_ingress():
    def exact(path, bound, expected):
        raw = bounded_bytes(path, bound)
        if sha256(raw).hexdigest() != expected:
            raise ValueError('A sealed ingress histogram, receipt or review changed')
        return raw

    prior = json.loads(exact(INGRESS_RUN, *INGRESS_PINS[INGRESS_RUN]))
    for path, pin in INGRESS_PINS.items():
        if path != INGRESS_RUN:
            exact(path, *pin)
    loaded = ingress.load_pair()
    if ingress.report(*loaded) != prior:
        raise ValueError('The exact pre-read ingress result did not reproduce')
    for path, pin in INGRESS_PINS.items():
        if path.suffix == '.txt':
            exact(path, *pin)
    return loaded[:2]


def cross_direction_counts(door_hold, door_enter, exit_hold, exit_leave):
    entry_delta = {at: count - door_hold.get(at, 0) for at, count in door_enter.items() if count > door_hold.get(at, 0)}
    exit_delta = {at: count - exit_hold.get(at, 0) for at, count in exit_leave.items() if count > exit_hold.get(at, 0)}
    entry_only = door_enter.keys() - door_hold.keys()
    exit_only = exit_leave.keys() - exit_hold.keys()
    both_positive = entry_delta.keys() & exit_delta.keys()
    both_only = entry_only & exit_only

    def samples(entries):
        ranks = nsmallest(ingress.SAMPLE_LIMIT, entries, key=lambda at: (max(entry_delta[at], exit_delta[at]),
                                                                      entry_delta[at] + exit_delta[at], at))
        return [{'entry': hex(at), 'ingress_positive_delta': entry_delta[at], 'egress_positive_delta': exit_delta[at]}
                for at in ranks]

    return {'ingress_positive_delta_count': len(entry_delta), 'egress_positive_delta_count': len(exit_delta),
            'egress_leave_only_count': len(exit_only), 'egress_hold_only_count': len(exit_hold.keys() - exit_leave.keys()),
            'positive_delta_in_both_directions_count': len(both_positive),
            'branch_only_in_both_directions_count': len(both_only),
            'ingress_positive_without_egress_positive_count': len(entry_delta) - len(both_positive),
            'low_positive_delta_in_both_directions': samples(both_positive),
            'low_branch_only_in_both_directions': samples(both_only)}


def main():
    controls = [load_control(WORK / f'unified-za-hotel-exit-clock-{branch}-01.json') for branch in BRANCHES]
    check_controls(*(control for control, _ in controls))
    review = json.loads(bounded_bytes(REVIEW, 16 << 10))
    if review['hold']['response']['sha256'] == review['leave']['response']['sha256']:
        raise ValueError('Expected separately reviewed interior and city response captures')
    (exit_hold, hold_bounds), (exit_leave, leave_bounds) = (read_control_run(branch, control, digest, review[branch])
        for branch, (control, digest) in zip(BRANCHES, controls, strict=True))
    counts = cross_direction_counts(*sealed_ingress(), exit_hold, exit_leave)
    print(json.dumps({'ingress_profile_window': ingress.WINDOW, 'egress_profile_window': WINDOW,
                      'reviewed_exit_approach_and_response_frames': [CAPTURES[0], CAPTURES[-1]],
                      'earlier_complete_hotel_read_brackets': {'hold': hold_bounds, 'leave': leave_bounds},
                      **counts, 'exterior_read_bracket_verified': False, 'destination_selector_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
