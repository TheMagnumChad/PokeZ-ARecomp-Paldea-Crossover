"""Verify that one fixed starting-view correction retains native map movement."""

from argparse import ArgumentParser
import json
import re

import numpy as np
from PIL import Image

import za_poco_map_local_atlas_pan_qa as pan
import za_poco_map_pan_preserve_observer as preserve


draw, replay, require, controls, visual = pan.draw, pan.replay, pan.require, pan.controls, pan.visual
ROW = re.compile(r'(\d{4}) phase=(open|post) status=(applied|withheld) clip=(inside|outside|ambiguous|withheld) '
                 r'motion=(baseline|same|translation_only|mixed|withheld) shift=(-?\d{1,7}),(-?\d{1,7}) overlap=(\d{1,4})')
COUNTS = (33, 33, 33, 36, 36, 36)


def read_placement(log):
    frames = pan.atlas.recenter.FRAMES
    samples = {}
    for line in log.splitlines():
        if not line.startswith(preserve.PREFIX):
            continue
        row = ROW.fullmatch(line.removeprefix(preserve.PREFIX))
        require(row, 'Malformed fixed native map correction row.')
        frame, phase, status, clip, motion, dx, dy, overlap = row.groups()
        frame, dx, dy, overlap = map(int, (frame, dx, dy, overlap))
        applied = status == 'applied'
        require(frame in frames and frame not in samples and phase == ('open' if frame < 4000 else 'post')
                and 0 <= overlap <= 1000 and max(abs(dx), abs(dy)) <= 1_000_000
                and (applied or (dx, dy, overlap) == (0, 0, 0))
                and ((clip == 'withheld') != applied)
                and (clip != 'outside' or overlap == 0), 'Fixed native map correction escaped its output scope.')
        samples[frame] = {'applied': applied, 'clip': clip, 'motion': motion,
                          'derived_render_shift_px': [dx, dy], 'prospective_geometry_overlap_permille': overlap}
    require(tuple(samples) == frames, 'The original six fixed map correction attempts did not all report.')
    return samples


def visible_support(box):
    x0, y0, x1, y1 = box
    center = (np.arange(visual.SIDE) + .5) / visual.SIDE
    x, y = x0 + center * (x1 - x0), y0 + center * (y1 - y0)
    return (x[None, :] >= 6) & (x[None, :] < 1914) & (y[:, None] >= 6) & (y[:, None] < 1074)


def assess_images(reference, report, samples):
    result = {'visible_native_pan_verified': False}
    post = samples[pan.POST]
    if not samples[pan.PRE]['applied'] or not post['applied'] or post['motion'] != 'translation_only':
        return result | {'visual_status': 'translation_not_comparable'}
    dx, dy = post['derived_render_shift_px']
    if max(abs(dx), abs(dy)) < 2:
        return result | {'visual_status': 'movement_below_screen_measurement_floor'}

    checker, bounds = visual.checker_reference()
    backdrop, _ = controls.comparison()
    box, _ = visual.grid_metrics([visual.cropped(checker, frame, bounds) for frame in visual.OPEN],
                                 [visual.cropped(backdrop, frame, bounds) for frame in visual.OPEN])
    require(box is not None, 'The exact private atlas aperture changed.')
    aperture = tuple(round(a + b) for a, b in zip(box, bounds[:2] * 2, strict=True))
    shifted = tuple(value + delta for value, delta in zip(aperture, (dx, dy, dx, dy), strict=True))
    mask = visible_support(shifted)
    if not mask.any():
        return result | {'visual_status': 'predicted_atlas_aperture_outside'}

    def feature(record, frame, crop):
        image = visual.cropped(record, frame, crop).convert('L')
        return visual.geography.feature(image.resize((visual.SIDE, visual.SIDE), Image.Resampling.BOX))

    template = feature(reference, pan.PRE, aperture)

    def quality(frame, eligible):
        values = visual.patch_scores(template, eligible, frame, False)
        return {'median': round(float(np.median(values)), 5) if values else 0.,
                'strong': sum(score >= .55 for score in values), 'count': len(values)}

    before = quality(feature(report, pan.PRE, aperture), visible_support(aperture))
    moved = quality(feature(report, pan.POST, shifted), mask)
    fixed = quality(feature(report, pan.POST, aperture), mask)
    no_stroke = quality(feature(reference, pan.POST, shifted), mask)
    parent = {'candidate_start': before, 'predicted_native_shift': moved,
              'unchanged_position_control': fixed, 'no_stroke_control_at_shifted_position': no_stroke}
    visible = (before['median'] >= .85 and moved['strong'] >= 5 and moved['median'] >= .58
               and moved['median'] - max(fixed['median'], no_stroke['median']) >= .15)
    return {'visible_native_pan_verified': visible, 'visual_status': 'qualified' if visible else 'withheld',
            'held_patch_comparison': parent}


def run():
    stage = pan.atlas.admitted_asset()
    reference, signed_identity = pan.baseline(stage)
    payload = draw.pinned(replay.PRIVATE / pan.atlas.FILE, stage['arc_bytes'], stage['outer_arc_sha256'])
    require(len(payload) == stage['arc_bytes'], 'The exact private atlas package changed size.')
    status, report, samples = controls.replay_atlas(
        preserve, payload, stage['outer_arc_sha256'], stage['mip_native_full_hash'], signed_identity[2],
        plan=preserve.plan(), controller=pan.controller, late_counts=COUNTS, read_placement=read_placement)
    if status:
        return status
    root = replay.QA / preserve.RUN
    pan.recorded_input(draw.bounded_bytes(root / pan.RECORDED, 512))
    require(all(samples[frame]['applied'] and samples[frame]['clip'] == 'inside'
                for frame in pan.atlas.recenter.FRAMES[:3]), 'The corrected starting geometry changed.')
    print(json.dumps(report | {'kind': 'za_poco_fixed_start_preserves_original_map_movement',
                               'fixed_placement_by_renderer_frame': samples,
                               'visual_pan': assess_images(reference, report, samples),
                               'current_region_switch_enabled': False, 'paldea_travel_enabled': False,
                               'raw_geometry_output_bytes': 0}), flush=True)
    return 0


def self_test():
    frames = pan.atlas.recenter.FRAMES
    lines = [f'{preserve.PREFIX}{frame} phase=open status=applied clip=inside motion=baseline shift=0,0 overlap=1000'
             for frame in frames[:3]]
    lines += [f'{preserve.PREFIX}{frame} phase=post status=applied clip=outside '
              'motion=translation_only shift=-2200,1100 overlap=0' for frame in frames[3:]]
    rows = read_placement('\n'.join(lines))
    assert rows[pan.PRE]['clip'] == 'inside' and rows[pan.POST]['derived_render_shift_px'] == [-2200, 1100]
    assert visible_support((500, 500, 800, 800)).all()
    assert not visible_support((-600, -600, -300, -300)).any()
    assert preserve.plan() == pan.plan() | {'label': preserve.RUN}
    print('Latched projection rows, no-visible-coverage control and exact signed stick plan passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        raise SystemExit(run())
