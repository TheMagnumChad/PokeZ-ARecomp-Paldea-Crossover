"""Keep both signed Lighthouse map views, then take one stock map zoom-out step."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

import run_violet_stationary_map_pair as pair
from violet_poco_field_present_trace import sealed


OPTION = 'resume-lighthouse-map-wide'
INPUTS = pair.INPUTS + ((4750, 'ZL', 10),)
FRAMES = (*pair.FRAMES, 4980)
MESAGOZA_MAP_SHA = '5dbb0ae1ce0a7aac032083deab51d1701deca574219277f9f2c79b668d73ad50'
REVIEWED = {'f09380.png': 'f7a4a9009969efb9d2532b30bee2a6f6432ad0b15f2ae69c745997b018d04f7d',
            'f09780.png': '8dc6161d5b57bbc9329aea3bb64ccbe1e90d7d2ae01938ba315d128ba5b0032a'}


def prepare():
    origin, pose_sha = pair.admit('lighthouse')
    control = origin.parent / 'bedroom-route-supplied-main-academy-map-01'
    prior = json.loads(sealed(control / 'receipt.json', 64 << 10, MESAGOZA_MAP_SHA))
    pair.stock.require(prior['passed'] is True and prior['observed_inputs'][7:9] == [
        {'input': 'Y', 'tick': 9210, 'present': 9210}, {'input': 'ZL', 'tick': 9590, 'present': 9590}]
        and all(prior['frame_sha256'][frame] == digest for frame, digest in REVIEWED.items()),
        'The exact reviewed stock map zoom step changed')
    _, scope = pair.adapter('lighthouse', pose_sha)
    scope.update(SHORT_RESUMES={OPTION: pair.lighthouse.CHECKPOINT}, MAP_INPUTS=INPUTS, MAP_FRAMES=FRAMES)
    return scope


def dry_check(scope):
    assert pair.dry_check() == 0
    assert scope['MAP_INPUTS'][:-1] == pair.INPUTS and FRAMES[-4:] == (4080, 4380, 4680, 4980)
    assert 4680 < INPUTS[-1][0] < 4980 and 200 <= 4980 - INPUTS[-1][0] <= 300
    path = Path('X:/synthetic/input.txt')
    events = ''.join(f'input: script frame {tick} tick {tick}: {control}\n' for tick, control, _ in INPUTS)
    log = (f'input: script {path.as_posix()}, 3 events\n' + events).casefold()
    assert scope['progression_delivery'](log, path, INPUTS, FRAMES, 0, 1980) == [
        {'input': action, 'tick': tick, 'present': tick} for tick, action, _ in INPUTS]
    print('Exact stock zoom reference, baseline captures and the A/Y/ZL delivery guard passed.')
    return 0


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--dry-check', action='store_true')
    args = parser.parse_args()
    scope = prepare()
    if args.dry_check:
        raise SystemExit(dry_check(scope))
    sys.argv = [pair.stock.__file__, '--' + OPTION, '--archive-trace']
    result = scope['main']()
    pair.admit('lighthouse')
    raise SystemExit(result)
