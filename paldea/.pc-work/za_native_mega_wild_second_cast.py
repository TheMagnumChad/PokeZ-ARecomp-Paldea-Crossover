"""Replay the ordinary X route and try one stationary ZL re-lock and ordinary Y."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import za_native_mega_plus_ring_readback as ring
import za_native_mega_request_grade_qa as qa
from za_native_mega_request_grade_recovery import FROZEN, FROZEN_HASHES, frozen_preparation
from za_native_station_profile_diff import HEX_SHA, MAX_FRAME_BYTES, bounded_bytes


LABEL = 'mega-wild-second-cast-01'
REFERENCE = 'mega-request-grade-x-01'
CONTROL_SHA = 'bcfa7912a0497b19129620cc3456205a19a0cb5f948a9576a0cd593618cb796b'
GRADE_SHA = '25f43f94e910b9df1fe914226552b3c6c4aa092afd536e7d612e11524821f642'
REFERENCE_FRAMES = {3470: ('0e5770b794f09654d70f91a0ccb444cf1be27fe878adc05ce8fd78a8dcebc088', 186),
                    3520: ('13fc55a962964e7cb1033f91d13eb4724a371eb9b2f112976a7847d293357c7e', 219),
                    3770: ('08d3f9d606e7192ca382cbe4f6699ee236d97c5343e666de1ba26354c4c12350', 219)}
RELEASE_AT, RELOCK_AT, ZL_END = 3782, 3800, 3990
LOCK_AT, Y_AT = 3820, 3848
Y_OBSERVATIONS, READY_FRAMES = (3890, 3915, 3960), (3960, 3980)
NATIVE_LOCK = 'named_wild_lock_giga_drain_hud_same_floette'
ORDINARY_Y = 'ordinary_giga_drain_executed_same_floette'
READY = 'full_gauge_enabled_rstick_prompt_same_floette'


def control_for(reference):
    old, new = '3340:ZL:650', f'3340:ZL:{RELEASE_AT - 3340}'
    inputs = reference['input']
    qa.require(reference['label'] == REFERENCE and sha256(qa.control_bytes(reference)).hexdigest() == CONTROL_SHA
               and inputs.count(old) == 1 and inputs.endswith(',3478:X:10') and ':RSTICK:' not in inputs
               and max(REFERENCE_FRAMES) < RELEASE_AT < RELOCK_AT < LOCK_AT < Y_AT < min(Y_OBSERVATIONS)
               and max(READY_FRAMES) < ZL_END < reference['stop_frame'], 'The exact pre-dawn route or relock schedule changed')
    extended = inputs.replace(old, new, 1) + f',{RELOCK_AT}:ZL:{ZL_END - RELOCK_AT},{Y_AT}:Y:10'
    return reference | {'label': LABEL, 'input': extended,
                        'capture_frames': sorted(set(reference['capture_frames']) | {LOCK_AT, *Y_OBSERVATIONS, *READY_FRAMES})}


def shot(run, frame, digest):
    return ring.pinned(run / 'data/build/frames' / f'frame_{frame:05d}.png', MAX_FRAME_BYTES, digest)


def prepare():
    fields, scopes, source, helper = frozen_preparation()
    qa.require(scopes['y']['input'].endswith(',3478:Y:10'), 'The exact ordinary Giga Drain input reference changed')
    reference = scopes['x']
    control = control_for(reference)
    root = qa.QA / REFERENCE
    qa.completed_run(root, f'paldea-unified-za-{REFERENCE}', reference['capture_frames'])
    grade = json.loads(ring.pinned(root / qa.REPORT, 16 << 10, GRADE_SHA))
    qa.require(grade['replay_harness'] == FROZEN_HASHES and grade['control_sha256'] == CONTROL_SHA
               and grade['request_descriptor_bands']['at_or_after_input'].get('ordinary') == 1
               and all(ring.capture_measurement(shot(root, frame, digest))[0] == fill
                       for frame, (digest, fill) in REFERENCE_FRAMES.items()), 'The one-cast reference or visible charge trace changed')
    return fields, control, source, helper


def run():
    fields, control, source, helper = prepare()
    host, lib, build = qa.released_host(fields)
    namespace = {'__name__': 'private_mega_wild_second_cast', '_request_grade_control': qa.control_bytes(control),
                 '_request_grade_host': host, '_request_grade_helper': helper, '_request_grade_seed': qa.SEED,
                 '_request_grade_enable': qa.ENV, '_request_grade_harness': FROZEN_HASHES}
    exec(compile(source, str(FROZEN), 'exec'), namespace)
    qa.require(namespace['main']() == 0, 'The protected stock continuation did not pass')
    report = qa.collect(control, host[1], lib, build)
    with (qa.QA / LABEL / qa.REPORT).open('x', encoding='utf-8') as stream:
        json.dump(report, stream, allow_nan=False, indent=2)
    print(json.dumps(report | {'is_non_movement': True, 'mega_activation_attempted': False}, allow_nan=False), flush=True)


def check_review(review):
    qa.require(set(review) == {'label', 'second_lock', 'second_cast', 'full_ready'} and review['label'] == LABEL,
               'The exact reviewed continuation label changed')
    lock, cast, ready = (review[key] for key in ('second_lock', 'second_cast', 'full_ready'))
    qa.require(len(ready) == len(READY_FRAMES)
               and all(set(row) == {'frame', 'observation', 'sha256'} and HEX_SHA.fullmatch(row['sha256'])
                       for row in [lock, cast, *ready])
               and (lock['frame'], lock['observation']) == (LOCK_AT, NATIVE_LOCK)
               and cast['frame'] in Y_OBSERVATIONS and cast['observation'] == ORDINARY_Y
               and [(row['frame'], row['observation']) for row in ready] == [(frame, READY) for frame in READY_FRAMES],
               'The replay lacks the reviewed second lock, ordinary Giga Drain, or both full-ready observations')


def compare(path):
    fields, control, _, _ = prepare()
    raw = bounded_bytes(path, 16 << 10)
    review = json.loads(raw)
    check_review(review)
    root = qa.QA / LABEL
    qa.completed_run(root, f'paldea-unified-za-{LABEL}', control['capture_frames'])
    host, lib, build = qa.released_host(fields)
    grade = qa.collect(control, host[1], lib, build)
    phases = grade['request_descriptor_bands']
    qa.require(grade['replay_harness'] == FROZEN_HASHES and grade == json.loads(bounded_bytes(root / qa.REPORT, 16 << 10))
               and not (set(phases['before_input']) - {'outside_move_bands'})
               and {kind: count for kind, count in phases['at_or_after_input'].items() if kind != 'outside_move_bands'} == {'ordinary': 1},
               'The first ordinary action or its exact unchanged observer identity was not reproduced')
    lock = review['second_lock']
    pre_y, _ = ring.capture_measurement(shot(root, lock['frame'], lock['sha256']))
    qa.require(pre_y == 219, 'The renewed lock did not preserve the expected partial visible gauge before Y')
    cast = review['second_cast']
    shot(root, cast['frame'], cast['sha256'])
    ready = [ring.capture_measurement(shot(root, row['frame'], row['sha256']))[0] for row in review['full_ready']]
    qa.require(ready == [len(ring.ANGLES)] * len(READY_FRAMES), 'The bounded continuation did not reproduce both full visible ring measurements')
    return {'kind': 'za_wild_route_second_ordinary_cast_full_ready', 'review_sha256': sha256(raw).hexdigest(),
            'first_action_observer_receipt': grade, 'is_non_movement': True, 'second_cast_visually_verified': True,
            'tested_relock_and_y_frames': [RELOCK_AT, Y_AT], 'pre_y_filled_arc_samples': pre_y,
            'full_ready_frames': dict(zip(READY_FRAMES, ready, strict=True)), 'mega_activation_attempted': False}


def self_test():
    _, control, source, _ = prepare()
    compile(source, str(FROZEN), 'exec')
    assert control['input'].endswith(',3478:X:10,3800:ZL:190,3848:Y:10')
    assert ':RSTICK:' not in control['input'] and set((3820, 3890, 3915, 3960, 3980)) <= set(control['capture_frames'])
    marker = {'sha256': 'a' * 64}
    review = {'label': LABEL, 'second_lock': marker | {'frame': LOCK_AT, 'observation': NATIVE_LOCK},
              'second_cast': marker | {'frame': 3890, 'observation': ORDINARY_Y},
              'full_ready': [marker | {'frame': frame, 'observation': READY} for frame in READY_FRAMES]}
    check_review(review)
    for invalid in ({'second_lock': review['second_lock'] | {'observation': 'target_brackets_only'}},
                    {'second_cast': review['second_cast'] | {'observation': 'no_cast'}},
                    {'full_ready': review['full_ready'][:1]}):
        try:
            check_review(review | invalid)
        except ValueError:
            continue
        raise AssertionError('An unverified lock, cast, or readiness review was admitted')
    print('Retained X and bracketed-target baseline, bounded Y continuation, and two ready-frame gates passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--compare', type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.run:
        run()
    else:
        print(json.dumps(compare(args.compare.resolve(strict=True)), allow_nan=False), flush=True)
