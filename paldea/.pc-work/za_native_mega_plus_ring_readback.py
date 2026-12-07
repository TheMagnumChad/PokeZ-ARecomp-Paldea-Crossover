"""Measure the visible pink fill in four reviewed stock Z-A Power Gauge captures."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from math import atan2, cos, degrees, radians, sin
from pathlib import Path

from PIL import Image


WORK = Path(__file__).resolve().parent
QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
REVIEW = 'mega-request-grade-plus-visual-review-01.json'
REVIEW_SHA = '45e8a5b204dc3f527b7cc34aa4276c68b2fdd33ef3763563a0bc4c4d6c70acdf'
ARMS = {'x': 'mega-request-grade-x-01', 'plusx': 'mega-request-grade-plus-x-01'}
FRAMES = {'lock': 3470, 'response': 3520}
SIZE = (1920, 1080)
CENTER = (1786, 988)
# Sample the interiors of the four drawn arc sections, leaving out the fixed seams and end caps.
ANGLES = tuple(angle for lo, hi in ((140, 201), (211, 267), (275, 331), (340, 400)) for angle in range(lo, hi + 1))
VARIANTS = (((51, 53, 55), 225, 23), ((50, 52, 54), 225, 23), ((52, 54, 56), 225, 23),
            ((51, 53, 55), 215, 15), ((51, 53, 55), 235, 30))


def pinned(path, limit, digest):
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit or sha256(raw).hexdigest() != digest:
        raise ValueError(f'The reviewed input changed: {path.name}')
    return raw


def pink(pixel, floor, chroma):
    red, green, blue = pixel
    return min(red, blue) >= floor and min(red, blue) - green >= chroma


def angular_count(pixel, radii, floor, chroma):
    cx, cy = CENTER
    mask = []
    for angle in ANGLES:
        direction = radians(angle)
        positions = [(round(cx + radius * cos(direction)), round(cy + radius * sin(direction))) for radius in radii]
        mask.append(sum(pink(pixel(pos), floor, chroma) for pos in positions) >= 2)
    count = sum(mask)
    if not all(mask[:count]) or any(mask[count:]):
        raise ValueError('The sampled ring has more than one visible fill boundary')
    return count


def capture_measurement(raw):
    with Image.open(BytesIO(raw), formats=('PNG',)) as image:
        if image.size != SIZE or getattr(image, 'n_frames', 1) != 1:
            raise ValueError('The reviewed frame geometry changed')
        pixel = image.convert('RGB').getpixel
        main, *others = (angular_count(pixel, *sampling) for sampling in VARIANTS)
    return main, max(abs(other - main) for other in others)


def readback():
    review = json.loads(pinned(WORK / REVIEW, 16 << 10, REVIEW_SHA))
    if set(review['arms']) != set(ARMS) or any(review[f'{stage}_frame'] != frame for stage, frame in FRAMES.items()):
        raise ValueError('The paired reviewed frames changed')
    sample_count = len(ANGLES)

    def percent(count):
        return round(count * 100 / sample_count, 2)

    arms, changes, responses, sensitivity = {}, {}, {}, []
    for name, label in ARMS.items():
        arm = review['arms'][name]
        if (arm['label'], arm['lock'], arm['response']) != (
            label, 'level_3_fletchling_with_move_hud', 'light_of_ruin_same_companion_form',
        ):
            raise ValueError('The paired visual outcomes changed')
        counts = {}
        for stage, frame in FRAMES.items():
            path = QA / label / 'data/build/frames' / f'frame_{frame:05d}.png'
            counts[stage], variance = capture_measurement(pinned(path, 20 << 20, arm[f'{stage}_sha256']))
            sensitivity.append(variance)
        changes[name] = counts['response'] - counts['lock']
        responses[name] = counts['response']
        arms[name] = {'filled_arc_samples': counts, 'visible_fill_percent': {stage: percent(count) for stage, count in counts.items()},
                      'visible_change_percentage_points': percent(changes[name])}
    return {'kind': 'za_visible_power_gauge_arc_contrast', 'visual_review_sha256': REVIEW_SHA, 'capture_frames': FRAMES,
            'angular_samples_per_capture': sample_count, 'arms': arms,
            'plusx_minus_x_response_percentage_points': percent(responses['plusx'] - responses['x']),
            'plusx_minus_x_change_percentage_points': percent(changes['plusx'] - changes['x']),
            'max_sampling_variant_shift_percentage_points': percent(max(sensitivity))}


def self_test():
    assert pink((250, 195, 255), 225, 23)
    assert not pink((130, 140, 153), 225, 23) and not pink((255, 255, 255), 225, 23)

    def synthetic(pos):
        angle = degrees(atan2(pos[1] - CENTER[1], pos[0] - CENTER[0])) % 360
        return (250, 160, 250) if 135 < angle < 290 else (130, 140, 153)

    assert abs(angular_count(synthetic, *VARIANTS[0]) - sum(angle < 290 for angle in ANGLES)) <= 1

    def split_fill(pos):
        return (250, 160, 250) if pos[0] > CENTER[0] or pos[1] > CENTER[1] else (130, 140, 153)

    try:
        angular_count(split_fill, *VARIANTS[0])
    except ValueError:
        print('Angular fill, neutral exclusion, and discontinuous fill refusal passed.')
        return
    raise AssertionError('A discontinuous visible ring was admitted')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(readback(), allow_nan=False), flush=True)
