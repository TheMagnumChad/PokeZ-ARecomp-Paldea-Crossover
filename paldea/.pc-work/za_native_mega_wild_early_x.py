"""Move the retained ordinary X earlier to the reviewed Wild Zone 1 lock."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import za_native_mega_plus_ring_readback as ring
import za_native_mega_request_grade_qa as qa
import za_native_mega_wild_dawn_hold as dawn
from za_native_mega_wild_second_cast import CONTROL_SHA, GRADE_SHA, REFERENCE, shot
from za_native_station_profile_diff import HEX_SHA, bounded_bytes, load_control


WORK = Path(__file__).resolve().parent
LABEL = 'mega-wild-early-x-01'
AIM = 'stock-wild-focus-aim-01'
AIM_CONTROL = '91b7a6785760bf1c5a06cd31d6bf1212579f9863970db774eda3db008ad02517'
AIM_NATIVE = 'dadbe1e51c41a84911918f3db0f2dbd761d7c612ab67d6229df111a211a4363f'
AIM_LOCK = '7f3b4cb035e75e23ec5e0c289b866e7af78762ede09f6e18aaa44c5e0424f80d'
LOCK, X_AT, FIRST_RESPONSE = 3360, 3368, 3410
RESPONSE_FRAMES, TIMER_FRAMES = (FIRST_RESPONSE, 3470, 3520), (3600, 3660, 3770)
WINDOW = (3460, 3670)
READY = 'same_floette_named_fletchling_and_undimmed_light_of_ruin'
CAST = 'same_floette_executed_ordinary_light_of_ruin'
GAUGE = 'same_floette_visible_power_gauge'
MOVE_READY = 'same_floette_visible_power_gauge_named_lock_and_undimmed_move'


def make_control(reference, aim):
    prefix, pulse = reference['input'].rsplit(',', 1)
    qa.require(reference['label'] == REFERENCE and sha256(qa.control_bytes(reference)).hexdigest() == CONTROL_SHA
               and pulse == '3478:X:10' and (aim['label'], aim['input'], aim['qa_save_seed']) == (
                   AIM, prefix, reference['qa_save_seed'])
               and prefix.endswith(',3340:ZL:650') and LOCK in aim['capture_frames']
               and reference['function_profile'] == {'frames': list(WINDOW), 'entries': []}
               and 3340 < LOCK < X_AT < X_AT + 10 < FIRST_RESPONSE < WINDOW[0]
               and set((*RESPONSE_FRAMES[1:], *TIMER_FRAMES)) <= set(reference['capture_frames']),
               'Expected the exact retained X and previously reviewed early lock controls')
    return reference | {'label': LABEL, 'input': f'{prefix},{X_AT}:X:10',
                        'capture_frames': sorted({*reference['capture_frames'], LOCK, FIRST_RESPONSE})}


def aim_control():
    aim, digest = load_control(WORK / f'unified-za-{AIM}.json')
    qa.require(digest == AIM_CONTROL, 'The exact stock early aim control changed')
    return aim


def prepare():
    reference, fields, _, source, helper = dawn.prepare()
    aim = aim_control()
    control = make_control(reference, aim)
    root = qa.QA / AIM
    qa.completed_run(root, f'paldea-unified-za-{AIM}', aim['capture_frames'])
    ring.pinned(root / 'receipt.json', 16 << 10, AIM_NATIVE)
    qa.require(ring.capture_measurement(shot(root, LOCK, AIM_LOCK))[0] == 186,
               'The reviewed early same-Floette partial gauge changed')
    return fields, control, source, helper


def run():
    fields, control, source, helper = prepare()
    host, _, _ = qa.released_host(fields)
    namespace = {'__name__': 'private_mega_wild_early_x', '_request_grade_control': qa.control_bytes(control),
                 '_request_grade_host': host, '_request_grade_helper': helper, '_request_grade_seed': qa.SEED,
                 '_request_grade_enable': qa.ENV, '_request_grade_harness': dawn.FROZEN_HASHES}
    exec(compile(source, str(dawn.FROZEN), 'exec'), namespace)
    qa.require(namespace['main']() == 0, 'The protected early ordinary-X replay failed')


def check_review(review):
    qa.require(set(review) == {'label', 'pre_x', 'execution', 'post_timer'} and review['label'] == LABEL,
               'Expected a fresh early-X review')
    pre, cast, timer = (review[key] for key in ('pre_x', 'execution', 'post_timer'))
    qa.require(all(set(row) == {'frame', 'observation', 'sha256'} and HEX_SHA.fullmatch(row['sha256'])
                   for row in (pre, cast, *timer))
               and (pre['frame'], pre['observation']) == (LOCK, READY)
               and cast['frame'] in RESPONSE_FRAMES and cast['observation'] == CAST
               and all(row['frame'] in TIMER_FRAMES and row['observation'] in (GAUGE, MOVE_READY) for row in timer)
               and [row['frame'] for row in timer] == sorted({row['frame'] for row in timer}),
               'Expected reviewed early readiness, ordinary attack execution, and only exact later gauge captures')


def compare(path):
    fields, control, _, _ = prepare()
    raw = bounded_bytes(path, 16 << 10)
    review = json.loads(raw)
    check_review(review)
    root = qa.QA / LABEL
    qa.completed_run(root, f'paldea-unified-za-{LABEL}', control['capture_frames'])
    host, library, _ = qa.released_host(fields)
    native_raw = bounded_bytes(root / 'receipt.json', 16 << 10)
    native = json.loads(native_raw)
    control_sha = sha256(qa.control_bytes(control)).hexdigest()
    qa.require(qa.profile_identity(native, control, control_sha, WINDOW) == (qa.SEED, host[1], library)
               and native['request_grade_harness'] == dawn.FROZEN_HASHES and not (root / 'data/mods').exists(),
               'The released early-X private replay did not preserve the exact controller, seed, and observer')
    pre, cast, timer = (review[key] for key in ('pre_x', 'execution', 'post_timer'))
    before, _ = ring.capture_measurement(shot(root, pre['frame'], pre['sha256']))
    qa.require(before == 186, 'The fresh early lock does not show the same starting visible fill')
    shot(root, cast['frame'], cast['sha256'])
    after = [row | {'visible_filled_arc_samples': ring.capture_measurement(shot(root, row['frame'], row['sha256']))[0]}
             for row in timer]
    return {'kind': 'za_wild_early_x_visual_charge', 'review_sha256': sha256(raw).hexdigest(),
            'native_receipt_sha256': sha256(native_raw).hexdigest(), 'control_sha256': control_sha,
            'prior_x_grade_receipt_sha256': GRADE_SHA, 'x_frame': X_AT, 'execution_frame': cast['frame'],
            'pre_x_visible_filled_arc_samples': before, 'reviewed_post_timer': after,
            'retained_observer_scope': list(WINDOW), 'retained_request_state_entries': qa.read_profile(root, WINDOW).get(qa.ENTRY, 0),
            'retained_observer_admits_early_attack': False, 'internal_charge_proved': False}


def self_test():
    reference, _ = load_control(WORK / 'unified-za-mega-stock-x-candidate-01.json')
    reference |= {'label': REFERENCE, 'function_profile': {'frames': list(WINDOW), 'entries': []}}
    control = make_control(reference, aim_control())
    assert control['input'].endswith(',3340:ZL:650,3368:X:10')
    assert control | {key: reference[key] for key in ('label', 'input', 'capture_frames')} == reference
    assert set(control['capture_frames']) - set(reference['capture_frames']) == {LOCK, FIRST_RESPONSE}
    row = lambda frame, observation: {'frame': frame, 'observation': observation, 'sha256': 'a' * 64}
    review = {'label': LABEL, 'pre_x': row(LOCK, READY), 'execution': row(FIRST_RESPONSE, CAST),
              'post_timer': [row(3600, GAUGE), row(3660, MOVE_READY)]}
    check_review(review)
    try:
        check_review(review | {'execution': row(LOCK, CAST)})
    except ValueError:
        print('Exact C-only early X derivation, observer scope, and visual evidence gates passed.')
        return
    raise AssertionError('A pre-input frame was admitted as the attack response')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--compare', type=Path)
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.run:
        run()
    elif args.compare:
        print(json.dumps(compare(args.compare.resolve(strict=True)), allow_nan=False), flush=True)
    else:
        self_test()
