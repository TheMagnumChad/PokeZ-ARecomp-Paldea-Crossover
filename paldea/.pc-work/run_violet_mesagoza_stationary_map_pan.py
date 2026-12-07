"""Replay the same private short map pan from signed Mesagoza South."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

import run_violet_lighthouse_stationary_map_pan as pan
import run_violet_stationary_map_pair as pair
from violet_poco_field_present_trace import sealed


ARM, OPTION = 'mesagoza-south', 'resume-mesagoza-south-map-pan'
REVIEW = (4080, 4380, 4680, pan.PRE, *pan.AFTER)


def prepare():
    origin, pose = pair.admit(ARM)
    _, scope = pair.adapter(ARM, pose)
    scope.update(SHORT_RESUMES={OPTION: pair.ARMS[ARM][0]}, MAP_INPUTS=pan.INPUTS, MAP_FRAMES=pan.FRAMES)
    control = origin.parent / 'bedroom-route-supplied-main-academy-map-01'
    baseline = json.loads(sealed(control / 'receipt.json', 64 << 10, pan.wide.MESAGOZA_MAP_SHA))
    pair.stock.require(baseline['passed'] is True and baseline['observed_inputs'][7:] == [
        {'input': action, 'tick': tick, 'present': tick}
        for action, tick in (('Y', 9210), ('ZL', 9590), ('LSTICK 0 24000', 10050))],
        'Expected the reviewed Mesagoza wide-map control')
    return origin.parent, scope, control, baseline


def dry_check(scope, control, baseline):
    assert pair.dry_check() == 0
    assert scope['MAP_INPUTS'] == pan.INPUTS and scope['MAP_FRAMES'][-6:] == REVIEW
    path = Path('X:/synthetic/input.txt')
    events = ''.join(f'input: script frame {tick} tick {tick}: {action}\n' for tick, action, _ in pan.INPUTS)
    log = (f'input: script {path.as_posix()}, 4 events\n' + events).casefold()
    assert scope['progression_delivery'](log, path, pan.INPUTS, pan.FRAMES, 0, 1980) == [
        {'input': action, 'tick': tick, 'present': tick} for tick, action, _ in pan.INPUTS]
    frames = {f: pan.image(control, baseline, source) for f, source in zip(REVIEW[:4], (8980, 9380, 9380, 9780), strict=True)}
    reference = frames[pan.PRE]
    # Synthetic visible geography displacement, with the fixed map UI restored.
    shifted = pan.np.roll(reference, 33, axis=0)
    for x, y in pan.HUD:
        shifted[y:y + pan.SIDE, x:x + pan.SIDE] = pan.block(reference, x, y)
    frames.update(dict.fromkeys(pan.AFTER, shifted))
    assert pan.assess(reference, frames)['status'] == 'retained_map_pan'
    frames[pan.AFTER[-1]] = frames[4080]
    assert pan.assess(reference, frames)['status'] == 'discarded_map_rendering_state_not_established'
    print('The exact Mesagoza source guard, four stock deliveries and shared map readback passed without writes.')
    return 0


def run(root, scope, control, baseline):
    reference = pan.image(control, baseline, 9780)
    sys.argv = [pair.stock.__file__, '--' + OPTION, '--archive-trace']
    status = scope['main']()
    pair.admit(ARM)
    if status:
        return status
    output = root / f'{OPTION}-01'
    receipt_path = output / 'receipt.json'
    receipt = scope['read_json'](receipt_path)
    result = pan.assess(reference, {f: pan.image(output, receipt, f) for f in REVIEW})
    print(json.dumps({'kind': 'violet_mesagoza_private_map_pan_readback',
                      'baseline_wide_receipt_sha256': pan.wide.MESAGOZA_MAP_SHA,
                      'source_receipt_sha256': scope['sha256'](receipt_path),
                      'player_glyph_world_projection_verified': False, **result}, allow_nan=False), flush=True)
    return 0 if result['status'] == 'retained_map_pan' else 1


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--dry-check', action='store_true')
    args = parser.parse_args()
    root, scope, control, baseline = prepare()
    raise SystemExit(dry_check(scope, control, baseline) if args.dry_check else run(root, scope, control, baseline))
