"""Extend the exact ordinary-X Wild Zone 1 replay through dawn without new input."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import za_native_mega_plus_ring_readback as ring
import za_native_mega_request_grade_qa as qa
from za_native_mega_request_grade_recovery import FROZEN, FROZEN_HASHES, frozen_preparation
from za_native_mega_wild_second_cast import CONTROL_SHA, GRADE_SHA, REFERENCE, REFERENCE_FRAMES, shot
from za_native_station_profile_diff import HEX_SHA, bounded_bytes


LABEL = 'mega-wild-dawn-hold-01'
PRE, DAWN = 3770, 4030
DAWN_PIN = '8ea12c8e9166cfef7dc5d45b8889e50a76900e637c56b0dc7bc7fb85cf97c5bd'
POST, STOP = (4220, 4450, 4700, 4950, 5210), 5310
PREFILL = 'same_floette_visible_gauge_before_dawn'
DAWN_SCENE = 'stock_lumiose_dawn_cutscene'
POSTFILL = 'same_wild_zone_floette_visible_gauge_after_dawn'


def make_control(reference):
    qa.require(reference['label'] == REFERENCE and sha256(qa.control_bytes(reference)).hexdigest() == CONTROL_SHA
               and {PRE, DAWN} <= set(reference['capture_frames']) and DAWN < reference['stop_frame'] < min(POST) < max(POST) < STOP
               and reference['input'].endswith(',3478:X:10') and ':RSTICK:' not in reference['input'],
               'The exact no-new-input route or captured dawn bracket changed')
    return reference | {'label': LABEL, 'stop_frame': STOP, 'capture_frames': [*reference['capture_frames'], *POST]}


def prepare():
    fields, scopes, source, helper = frozen_preparation()
    reference = scopes['x']
    control = make_control(reference)
    root = qa.QA / REFERENCE
    qa.completed_run(root, f'paldea-unified-za-{REFERENCE}', reference['capture_frames'])
    grade = json.loads(ring.pinned(root / qa.REPORT, 16 << 10, GRADE_SHA))
    pin, expected = REFERENCE_FRAMES[PRE]
    qa.require(grade['control_sha256'] == CONTROL_SHA and grade['replay_harness'] == FROZEN_HASHES
               and grade['request_descriptor_bands']['at_or_after_input'].get('ordinary') == 1
               and ring.capture_measurement(shot(root, PRE, pin))[0] == expected == 219,
               'The original one-cast replay or partial pre-dawn ring changed')
    shot(root, DAWN, DAWN_PIN)
    return reference, fields, control, source, helper


def run():
    _, fields, control, source, helper = prepare()
    host, library, build = qa.released_host(fields)
    namespace = {'__name__': 'private_mega_wild_dawn_hold', '_request_grade_control': qa.control_bytes(control),
                 '_request_grade_host': host, '_request_grade_helper': helper, '_request_grade_seed': qa.SEED,
                 '_request_grade_enable': qa.ENV, '_request_grade_harness': FROZEN_HASHES}
    exec(compile(source, str(FROZEN), 'exec'), namespace)
    qa.require(namespace['main']() == 0, 'The exact hidden stock hold through dawn failed')
    grade = qa.collect(control, host[1], library, build)
    with (qa.QA / LABEL / qa.REPORT).open('x', encoding='utf-8') as stream:
        json.dump(grade, stream, allow_nan=False, indent=2)
    print(json.dumps(grade | {'added_input_actions': 0, 'extended_capture_frames': POST}, allow_nan=False), flush=True)


def check_review(review):
    qa.require(set(review) == {'label', 'pre_dawn', 'dawn', 'post_dawn'} and review['label'] == LABEL,
               'The exact reviewed no-action arm changed')
    pre, dawn, post = (review[key] for key in ('pre_dawn', 'dawn', 'post_dawn'))
    qa.require((pre['frame'], pre['observation']) == (PRE, PREFILL)
               and (dawn['frame'], dawn['observation']) == (DAWN, DAWN_SCENE)
               and all(frame in POST for frame in (row['frame'] for row in post))
               and [row['frame'] for row in post] == sorted({row['frame'] for row in post})
               and all(row['observation'] == POSTFILL for row in post)
               and all(set(row) == {'frame', 'observation', 'sha256'} and HEX_SHA.fullmatch(row['sha256'])
                       for row in [pre, dawn, *post]), 'The exact pre-dawn, dawn and post-dawn visual attestations changed')


def compare(path):
    _, fields, control, _, _ = prepare()
    review_raw = bounded_bytes(path, 16 << 10)
    review = json.loads(review_raw)
    check_review(review)
    root = qa.QA / LABEL
    qa.completed_run(root, f'paldea-unified-za-{LABEL}', control['capture_frames'])
    host, library, build = qa.released_host(fields)
    grade = qa.collect(control, host[1], library, build)
    phases = grade['request_descriptor_bands']
    qa.require(grade['replay_harness'] == FROZEN_HASHES and grade == json.loads(bounded_bytes(root / qa.REPORT, 16 << 10))
               and not (set(phases['before_input']) - {'outside_move_bands'})
               and {kind: count for kind, count in phases['at_or_after_input'].items() if kind != 'outside_move_bands'} == {'ordinary': 1},
               'The exact protected hold did not reproduce its initial ordinary action')
    pre = review['pre_dawn']
    before_count, _ = ring.capture_measurement(shot(root, pre['frame'], pre['sha256']))
    qa.require(before_count == 219, 'The extended replay did not present the expected partial gauge before dawn')
    dawn = review['dawn']
    shot(root, dawn['frame'], dawn['sha256'])
    after = {row['frame']: ring.capture_measurement(shot(root, row['frame'], row['sha256']))[0] for row in review['post_dawn']}
    survives = all(count == before_count for count in after.values()) if after else None
    return {'kind': 'za_stock_visible_gauge_hold_through_dawn', 'review_sha256': sha256(review_raw).hexdigest(),
            'initial_action_receipt': grade, 'added_input_actions': 0, 'pre_dawn_filled_arc_samples': before_count,
            'reviewed_post_dawn_filled_arc_samples': after, 'post_dawn_gauge_visible': bool(after),
            'same_visible_fill_as_pre_dawn': survives, 'internal_charge_persistence_proved': False}


def self_test():
    reference, _, control, source, _ = prepare()
    compile(source, str(FROZEN), 'exec')
    assert control | {key: reference[key] for key in ('label', 'stop_frame', 'capture_frames')} == reference
    assert control['capture_frames'] == [*reference['capture_frames'], *POST]
    proof = {'label': LABEL, 'pre_dawn': {'frame': PRE, 'observation': PREFILL, 'sha256': 'a' * 64},
             'dawn': {'frame': DAWN, 'observation': DAWN_SCENE, 'sha256': 'b' * 64}, 'post_dawn': []}
    check_review(proof)
    valid = {'frame': POST[-1], 'observation': POSTFILL, 'sha256': 'c' * 64}
    check_review(proof | {'post_dawn': [valid]})
    try:
        check_review(proof | {'post_dawn': [valid | {'observation': 'hud_missing'}]})
    except ValueError:
        print('Exact input preservation and visible post-dawn requirements passed.')
        return
    raise AssertionError('A missing post-dawn gauge was admitted as a measurement')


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
