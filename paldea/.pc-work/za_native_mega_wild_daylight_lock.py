"""Add a single daylight ZL hold to the released stock dawn route."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import za_native_mega_plus_ring_readback as ring
import za_native_mega_request_grade_qa as qa
import za_native_mega_wild_dawn_hold as dawn
from za_native_station_profile_diff import HEX_SHA, bounded_bytes


LABEL = 'mega-wild-daylight-lock-01'
PRIOR_CONTROL = '2ad3f5e637ba44b1996c4f6b1cbefd7c73e9d5e08c2cb9fff424af82edbf2f41'
PRIOR_GRADE = '9027e1d5667ba60c3457b6769d84e2b9acf2b4df254461842b4d4d6a26849a4d'
PRIOR_REVIEW = '93d2543ba742b0ad641b766c305bc5368e3e1a2a6dd1badbaeb410c4b90c49e7'
STANDING_AT = 4700
STANDING_SHA = 'b9b4c76499469257c6846a4e18fceb674f5e8f2c99c7b51a03e6ced1fd4e2a30'
LOCK_AT, HOLD_FRAMES = 4750, 500
ADDED_CAPTURES = (4790, 4860)
LOCK_CAPTURES = (*ADDED_CAPTURES, 4950, 5210)
STANDING = 'daylight_same_standing_street_floette_selected'
NAMED_GAUGE = 'same_floette_named_daylight_wild_visible_gauge'


def make_control(reference):
    qa.require(reference['label'] == dawn.LABEL and sha256(qa.control_bytes(reference)).hexdigest() == PRIOR_CONTROL
               and STANDING_AT in reference['capture_frames'] and STANDING_AT < LOCK_AT < min(LOCK_CAPTURES)
               and max(LOCK_CAPTURES) < LOCK_AT + HOLD_FRAMES < reference['stop_frame'],
               'The exact released dawn route or daylight acquisition window changed')
    return reference | {'label': LABEL, 'input': reference['input'] + f',{LOCK_AT}:ZL:{HOLD_FRAMES}',
                        'capture_frames': sorted(set(reference['capture_frames']) | set(ADDED_CAPTURES))}


def prepare():
    _, fields, reference, source, helper = dawn.prepare()
    control = make_control(reference)
    root = qa.QA / dawn.LABEL
    qa.completed_run(root, f'paldea-unified-za-{dawn.LABEL}', reference['capture_frames'])
    grade = json.loads(ring.pinned(root / qa.REPORT, 16 << 10, PRIOR_GRADE))
    review_path = Path(__file__).resolve().parent / 'mega-wild-dawn-hold-review-01.json'
    review = json.loads(ring.pinned(review_path, 16 << 10, PRIOR_REVIEW))
    dawn.check_review(review)
    qa.require(grade['control_sha256'] == PRIOR_CONTROL and grade['replay_harness'] == dawn.FROZEN_HASHES
               and not review['post_dawn']
               and ring.capture_measurement(dawn.shot(root, dawn.PRE, review['pre_dawn']['sha256']))[0] == 219,
               'The prior dawn-hold control or its exact visible partial gauge changed')
    dawn.shot(root, dawn.DAWN, review['dawn']['sha256'])
    dawn.shot(root, STANDING_AT, STANDING_SHA)
    return fields, reference, control, source, helper


def run():
    fields, _, control, source, helper = prepare()
    host, library, build = qa.released_host(fields)
    namespace = {'__name__': 'private_mega_wild_daylight_lock', '_request_grade_control': qa.control_bytes(control),
                 '_request_grade_host': host, '_request_grade_helper': helper, '_request_grade_seed': qa.SEED,
                 '_request_grade_enable': qa.ENV, '_request_grade_harness': dawn.FROZEN_HASHES}
    exec(compile(source, str(dawn.FROZEN), 'exec'), namespace)
    qa.require(namespace['main']() == 0, 'The protected stock daylight acquisition failed')
    grade = qa.collect(control, host[1], library, build)
    with (qa.QA / LABEL / qa.REPORT).open('x', encoding='utf-8') as stream:
        json.dump(grade, stream, allow_nan=False, indent=2)
    print(json.dumps(grade | {'daylight_acquisition_input': f'{LOCK_AT}:ZL:{HOLD_FRAMES}'}, allow_nan=False), flush=True)


def check_review(review):
    qa.require(set(review) == {'label', 'pre_dawn', 'dawn', 'daylight_standing', 'post_lock'} and review['label'] == LABEL,
               'The exact reviewed daylight arm changed')
    expected = {'pre_dawn': (dawn.PRE, dawn.PREFILL), 'dawn': (dawn.DAWN, dawn.DAWN_SCENE),
                'daylight_standing': (STANDING_AT, STANDING)}
    qa.require(all(set(review[key]) == {'frame', 'observation', 'sha256'}
                   and (review[key]['frame'], review[key]['observation']) == pair
                   and HEX_SHA.fullmatch(review[key]['sha256']) for key, pair in expected.items()),
               'The fresh pre-dawn gauge, dawn, or stock daylight standing anchor changed')
    rows = review['post_lock']
    qa.require(all(set(row) == {'frame', 'observation', 'target_name', 'sha256'} and row['frame'] in LOCK_CAPTURES
                   and row['observation'] == NAMED_GAUGE and HEX_SHA.fullmatch(row['sha256'])
                   and isinstance(row['target_name'], str) and 0 < len(row['target_name'].strip()) <= 32
                   and row['target_name'].isprintable() for row in rows)
               and [row['frame'] for row in rows] == sorted({row['frame'] for row in rows}),
               'A post-lock capture lacks a named wild target and positively visible gauge')


def compare(path):
    fields, _, control, _, _ = prepare()
    raw = bounded_bytes(path, 16 << 10)
    review = json.loads(raw)
    check_review(review)
    root = qa.QA / LABEL
    qa.completed_run(root, f'paldea-unified-za-{LABEL}', control['capture_frames'])
    host, library, build = qa.released_host(fields)
    grade = qa.collect(control, host[1], library, build)
    phases = grade['request_descriptor_bands']
    qa.require(grade['replay_harness'] == dawn.FROZEN_HASHES and grade == json.loads(bounded_bytes(root / qa.REPORT, 16 << 10))
               and not (set(phases['before_input']) - {'outside_move_bands'})
               and {key: count for key, count in phases['at_or_after_input'].items() if key != 'outside_move_bands'} == {'ordinary': 1},
               'The exact initial ordinary action or released observer receipt changed')
    anchors = {key: dawn.shot(root, review[key]['frame'], review[key]['sha256'])
               for key in ('pre_dawn', 'dawn', 'daylight_standing')}
    before, _ = ring.capture_measurement(anchors['pre_dawn'])
    qa.require(before == 219, 'The fresh pre-dawn visible gauge is outside the matched partial-charge state')
    measured = [row | {'visible_filled_arc_samples': ring.capture_measurement(dawn.shot(root, row['frame'], row['sha256']))[0]}
                for row in review['post_lock']]
    return {'kind': 'za_stock_daylight_lock_visible_gauge', 'review_sha256': sha256(raw).hexdigest(),
            'prior_no_input_dawn_review_sha256': PRIOR_REVIEW, 'pre_dawn_visible_filled_arc_samples': before,
            'reviewed_daylight_targets_and_visible_gauges': measured,
            'same_visible_fill_as_pre_dawn': all(row['visible_filled_arc_samples'] == before for row in measured) if measured else None,
            'internal_charge_persistence_proved': False}


def self_test():
    _, reference, control, source, _ = prepare()
    compile(source, str(dawn.FROZEN), 'exec')
    assert control['input'] == reference['input'] + ',4750:ZL:500'
    assert control | {key: reference[key] for key in ('label', 'input', 'capture_frames')} == reference
    pin = {'sha256': 'a' * 64}
    review = {'label': LABEL, 'pre_dawn': pin | {'frame': dawn.PRE, 'observation': dawn.PREFILL},
              'dawn': pin | {'frame': dawn.DAWN, 'observation': dawn.DAWN_SCENE},
              'daylight_standing': pin | {'frame': STANDING_AT, 'observation': STANDING}, 'post_lock': []}
    check_review(review)
    valid = pin | {'frame': 4790, 'observation': NAMED_GAUGE, 'target_name': 'Fletchling'}
    check_review(review | {'post_lock': [valid]})
    for wrong in ({'frame': STANDING_AT}, {'target_name': ''}, {'observation': 'hud_absent'}):
        try:
            check_review(review | {'post_lock': [valid | wrong]})
        except ValueError:
            continue
        raise AssertionError('An unreviewed standing, unnamed, or gauge-hidden capture was admitted as a result')
    print('Exact dawn lineage, one ZL-only change, and named target/gauge review checks passed.')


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
