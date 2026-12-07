"""Add one stock forward pulse before the exact daylight ZL hold."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from types import FunctionType

import za_native_mega_plus_ring_readback as ring
import za_native_mega_request_grade_qa as qa
import za_native_mega_wild_daylight_lock as lock


WORK = Path(__file__).resolve().parent
LABEL = 'mega-wild-daylight-approach-01'
PRIOR_SOURCE = 'a2d3973d282fd0d2eb5a51a1157cec9824ae084e3efcf61a1bdd30703b1424e9'
PRIOR_CONTROL = '5310f853278f195484270102d1dc1bb681b6e1409a58fd5f099a83f537f5795f'
PRIOR_GRADE = '5d5f77f2d2d227969727007b9395567462b075cfa125c84f16b9acda7fb5165d'
PRIOR_REVIEW = '6548b0cbe5816c425448a502239e8843dda444f3718144b7672ac6b39154372f'
MOVEMENT_CONTROL = 'b2d77f27e91f2be036dc943d63cfba992cb3a97240f4964d6413f59fa4738318'
VISIBLE_TARGET_FRAMES = {4700: '5c842abf09a35ebe121ef24884ddf1374140aedacfa9bbfa49e99c7548732392',
                         4790: 'f0af9090545662016c4bef5a8ef0514c34bedae7111bdc14a9fb356fe74be4aa',
                         4860: '9d13c52dc5663feb4e1801c4f2d6e1fc73107c2c9ccb0399647d1bebb87d5428'}
MOVE_AT, MOVE_FRAMES, APPROACH_FRAME = 4710, 38, 4749
MOVE = f'{MOVE_AT}:STICK_UP:{MOVE_FRAMES}'


def prepare():
    ring.pinned(WORK / 'za_native_mega_wild_daylight_lock.py', 128 << 10, PRIOR_SOURCE)
    fields, _, previous, source, helper = lock.prepare()
    root = qa.QA / lock.LABEL
    qa.completed_run(root, f'paldea-unified-za-{lock.LABEL}', previous['capture_frames'])
    grade = json.loads(ring.pinned(root / qa.REPORT, 16 << 10, PRIOR_GRADE))
    review = json.loads(ring.pinned(WORK / 'mega-wild-daylight-lock-review-01.json', 16 << 10, PRIOR_REVIEW))
    lock.check_review(review)
    movement = json.loads(ring.pinned(WORK / 'unified-za-stock-wild-field-lock-01.json', 16 << 10, MOVEMENT_CONTROL))
    qa.require(grade['control_sha256'] == sha256(qa.control_bytes(previous)).hexdigest() == PRIOR_CONTROL
               and grade['replay_harness'] == lock.dawn.FROZEN_HASHES and not review['post_lock']
               and movement['qa_save_seed'] == previous['qa_save_seed'] and '2840:STICK_UP:38' in movement['input'].split(',')
               and lock.STANDING_AT < MOVE_AT < MOVE_AT + MOVE_FRAMES < APPROACH_FRAME < lock.LOCK_AT,
               'The exact stationary release, prior stock movement, or insertion window changed')
    for frame, pin in VISIBLE_TARGET_FRAMES.items():
        lock.dawn.shot(root, frame, pin)
    prefix, zl = previous['input'].rsplit(',', 1)
    qa.require(zl == f'{lock.LOCK_AT}:ZL:{lock.HOLD_FRAMES}', 'The exact daylight ZL hold changed')
    control = previous | {'label': LABEL, 'input': f'{prefix},{MOVE},{zl}',
                          'capture_frames': sorted([*previous['capture_frames'], APPROACH_FRAME])}
    return fields, previous, control, source, helper


def inherited(action):
    # Use the exact lock runner and visual gate with the new authored control and label.
    scope = vars(lock) | {'LABEL': LABEL, 'prepare': prepare}
    scope['check_review'] = FunctionType(lock.check_review.__code__, scope)
    return FunctionType(action.__code__, scope)


def self_test():
    _, previous, control, source, _ = prepare()
    assert control | {'label': previous['label'], 'input': control['input'].replace(f',{MOVE}', ''),
                      'capture_frames': [frame for frame in control['capture_frames'] if frame != APPROACH_FRAME]} == previous
    assert control['input'].endswith(',4710:STICK_UP:38,4750:ZL:500')
    compile(source, str(lock.dawn.FROZEN), 'exec')
    pin = {'sha256': 'a' * 64}
    proof = {'label': LABEL, 'pre_dawn': pin | {'frame': lock.dawn.PRE, 'observation': lock.dawn.PREFILL},
             'dawn': pin | {'frame': lock.dawn.DAWN, 'observation': lock.dawn.DAWN_SCENE},
             'daylight_standing': pin | {'frame': lock.STANDING_AT, 'observation': lock.STANDING},
             'post_lock': [pin | {'frame': 4790, 'observation': lock.NAMED_GAUGE, 'target_name': 'Fletchling'}]}
    inherited(lock.check_review)(proof)
    try:
        inherited(lock.check_review)(proof | {'label': lock.LABEL})
    except ValueError:
        print('Exact one-pulse derivation, reviewed daylight source, and reused visual identity gates passed.')
        return
    raise AssertionError('An old stationary result passed the new approach label gate')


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
        inherited(lock.run)()
    else:
        report = inherited(lock.compare)(args.compare.resolve(strict=True))
        print(json.dumps(report | {'prior_stationary_lock_review_sha256': PRIOR_REVIEW, 'added_forward_input': MOVE},
                         allow_nan=False), flush=True)
