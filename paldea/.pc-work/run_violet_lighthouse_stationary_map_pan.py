"""Replay the signed wide Lighthouse map and admit only a consistent map pan."""

from argparse import ArgumentParser
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

import run_violet_lighthouse_stationary_map_wide as wide
from violet_poco_field_present_trace import sealed


OPTION = 'resume-lighthouse-map-pan'
PRE, AFTER = 4980, (5280, 5580)
INPUTS = (*wide.INPUTS, (5050, 'LSTICK 0 24000', 6))
FRAMES = (*wide.FRAMES, *AFTER)
WIDE_JOB = 'paldea-violet-reference-lighthouse-stationary-map-wide-01'
WIDE_PROFILE = '822ab4534d1a0681a059b6efc8d9a2ab164b42f117438d352e3da04ad8daffb6'
WIDE_RECEIPT = 'ee31c67ac6186450f2c184bee4de98020658f812caa2f2a46cc280c7f8e0e2f5'
WIDE_FRAME = '51a7c4106c0a93df261b3b229ff6ddf1338323dbc491687c023fea65e4e2ea09'
HUD = ((39, 36), (213, 36), (358, 36), (68, 86), (68, 111), (68, 136))
SIDE = 29
TERRAIN = tuple((x, y) for y in range(36, 187, 25) for x in range(126, 389, 29))


def evidence():
    scope = wide.prepare()
    _, pose = wide.pair.admit('lighthouse')
    root = wide.pair.lighthouse.BASE.PROBE / 'qa'
    run = root / 'resume-lighthouse-map-wide-01'
    private = wide.pair.lighthouse.BASE.PRIVATE
    closed = json.loads(sealed(private / 'runs' / WIDE_JOB / 'profile.json', 16 << 10, WIDE_PROFILE))
    baseline = json.loads(sealed(run / 'receipt.json', 64 << 10, WIDE_RECEIPT))
    old = root / 'bedroom-route-supplied-main-academy-map-01'
    prior = json.loads(sealed(old / 'receipt.json', 64 << 10, wide.MESAGOZA_MAP_SHA))
    require = wide.pair.stock.require
    require((closed['label'], closed['status'], closed['exit_code']) == (WIDE_JOB, 'passed', 0)
            and closed['all_children_exited'] is closed['lease_released'] is True
            and baseline['passed'] is True and baseline['prior_stationary_pose_receipt_sha256'] == pose
            and baseline['signed_landing_main_sha256'] == wide.pair.LIGHTHOUSE_MAIN[1]
            and baseline['observed_inputs'] == [{'input': action, 'present': tick, 'tick': tick} for tick, action, _ in wide.INPUTS]
            and baseline['frame_sha256']['f04980.png'] == WIDE_FRAME
            and prior['observed_inputs'][9:] == [{'input': 'LSTICK 0 24000', 'tick': 10050, 'present': 10050}]
            and prior['scheduled_inputs'][-1] == '10050 LSTICK 0 24000 20', 'The released Lighthouse map or stock pan control changed')
    scope.update(SHORT_RESUMES={OPTION: wide.pair.lighthouse.CHECKPOINT}, MAP_INPUTS=INPUTS, MAP_FRAMES=FRAMES)
    return root, scope, baseline, prior


def image(root, receipt, frame):
    name = f'f{frame:05}.png'
    raw = sealed(root / 'frames' / name, 8 << 20, receipt['frame_sha256'][name])
    with Image.open(BytesIO(raw)) as source:
        wide.pair.stock.require(source.size == (480, 270), 'Expected the original reviewed map capture dimensions')
        low = source.convert('L').filter(ImageFilter.GaussianBlur(.7))
        return np.asarray(low, dtype='f8') - np.asarray(low.filter(ImageFilter.GaussianBlur(3)), dtype='f8')


def block(data, x, y):
    return data[y:y + SIDE, x:x + SIDE]


def ncc(first, second):
    a, b = first - first.mean(), second - second.mean()
    return float((a * b).sum() / max(1., np.linalg.norm(a) * np.linalg.norm(b)))


def map_chrome(reference, actual):
    return sum(ncc(block(reference, x, y), block(actual, x, y)) >= .8 for x, y in HUD) >= 5


def translation(before, after, low=5, high=64):
    matches = []
    for x, y in TERRAIN:
        tile = block(before, x, y)
        stop = min(high, 187 - y)
        if stop < low or tile.std() < 1.25:
            continue
        area = after[y + low:y + stop + SIDE, x-2:x + SIDE + 2]
        views = np.lib.stride_tricks.sliding_window_view(area, (SIDE, SIDE))
        tile = tile - tile.mean()
        means = views.mean(axis=(-2, -1))
        variance = np.einsum('ijuv,ijuv->ij', views, views) - means**2*SIDE**2
        score = np.einsum('ijuv,uv->ij', views, tile) / np.sqrt(np.maximum(variance, 1.) * (tile*tile).sum())
        j, i = np.unravel_index(np.argmax(score), score.shape)
        best = float(score[j, i])
        if best >= .80 and best - ncc(tile, block(after, x, y)) >= .18:
            matches.append((int(i - 2), int(j + low), x, y, best))
    if not matches:
        return None
    ((dx, dy), _) = Counter((row[0], row[1]) for row in matches).most_common(1)[0]
    group = [row for row in matches if abs(row[0] - dx) <= 1 and abs(row[1] - dy) <= 1]
    if (len(group) < 6 or max(row[2] for row in group) - min(row[2] for row in group) < 100
            or max(row[3] for row in group) - min(row[3] for row in group) < 25 or len(group)*2 <= len(matches)):
        return None
    return {'dx_pixels': dx, 'dy_pixels': dy, 'geography_blocks': len(group),
            'median_normalized_correlation': round(float(np.median([row[4] for row in group])), 4)}


def assess(reference, frames):
    if map_chrome(reference, frames[4080]) or not all(map_chrome(reference, frames[frame]) for frame in (4380, 4680, PRE, *AFTER)):
        return {'status': 'discarded_map_rendering_state_not_established'}
    origin = frames[PRE]
    if sum(ncc(block(reference, x, y), block(origin, x, y)) >= .88 for x, y in TERRAIN) < 12:
        return {'status': 'discarded_wide_start_geography_not_reproduced'}
    settled = [translation(origin, frames[frame]) for frame in AFTER]
    if any(row is None for row in settled):
        return {'status': 'discarded_bounded_geography_translation_not_established'}
    if any(abs(settled[0][key] - settled[1][key]) > 1 for key in ('dx_pixels', 'dy_pixels')):
        return {'status': 'discarded_pan_not_settled'}
    return {'status': 'retained_map_pan', 'translation_from_f04980_by_capture': dict(zip(map(str, AFTER), settled, strict=True))}


def dry_check(root, scope, baseline, prior):
    assert wide.pair.dry_check() == 0
    assert FRAMES[-5:] == (4380, 4680, 4980, *AFTER) and INPUTS[:-1] == wide.INPUTS
    path = Path('X:/synthetic/input.txt')
    log = f'input: script {path.as_posix()}, 4 events\n' + ''.join(
        f'input: script frame {tick} tick {tick}: {control}\n' for tick, control, _ in INPUTS)
    assert [row['input'] for row in scope['progression_delivery'](log.casefold(), path, INPUTS, FRAMES, 0, 1980)] == [row[1] for row in INPUTS]
    light = root / 'resume-lighthouse-map-wide-01'
    mesa = root / 'bedroom-route-supplied-main-academy-map-01'
    reference = image(light, baseline, PRE)
    frames = {f: image(light, baseline, f) for f in (4080, 4380, 4680, PRE)}
    assert not map_chrome(reference, frames[4080])
    assert all(map_chrome(reference, frames[f]) for f in (4380, 4680, PRE))
    before, after = (image(mesa, prior, f) for f in (9780, 10180))
    assert map_chrome(reference, after) and not translation(reference, reference)
    # The long control moves most rows below the map crop. Verify its known
    # direction on the exposed strip, then exercise the short-pan gate below.
    assert sum(ncc(block(before, x, 61), block(after, x, 171)) >= .88
               and ncc(block(before, x, 61), block(after, x, 61)) < .55
               for x, y in TERRAIN if y == 61) >= 6
    frames.update({frame: reference for frame in AFTER})
    assert assess(reference, frames)['status'] == 'discarded_bounded_geography_translation_not_established'
    small = np.roll(reference, 22, axis=0)
    for x, y in HUD:
        small[y:y + SIDE, x:x + SIDE] = block(reference, x, y)
    frames.update({frame: small for frame in AFTER})
    assert assess(reference, frames)['status'] == 'retained_map_pan'
    frames[AFTER[-1]] = frames[4080]
    assert assess(reference, frames)['status'] == 'discarded_map_rendering_state_not_established'
    print('Exact stock copy guard, original map/pan controls and fail-closed field readback passed the no-write CLI check.')
    return 0


def run(root, scope, baseline):
    sys.argv = [wide.pair.stock.__file__, '--' + OPTION, '--archive-trace']
    status = scope['main']()
    wide.pair.admit('lighthouse')
    if status:
        return status
    out = root / f'{OPTION}-01'
    receipt = scope['read_json'](out / 'receipt.json')
    result = assess(image(root / 'resume-lighthouse-map-wide-01', baseline, PRE),
                    {f: image(out, receipt, f) for f in (4080, 4380, 4680, PRE, *AFTER)})
    print(json.dumps({'kind': 'violet_lighthouse_private_map_pan_readback', 'baseline_wide_receipt_sha256': WIDE_RECEIPT,
                      'source_receipt_sha256': scope['sha256'](out / 'receipt.json'),
                      'player_glyph_world_projection_verified': False, **result}, allow_nan=False), flush=True)
    return 0 if result['status'] == 'retained_map_pan' else 1


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--dry-check', action='store_true')
    args = parser.parse_args()
    root, scope, baseline, prior = evidence()
    raise SystemExit(dry_check(root, scope, baseline, prior) if args.dry_check else run(root, scope, baseline))
