"""Project a signed Poco support point and verify one private display-only map pin."""

from argparse import ArgumentParser
import json
from pathlib import Path
import re
from types import SimpleNamespace

import numpy as np

import za_poco_map_local_atlas_pan_qa as pan
import za_poco_map_pin_observer as pin_view
import za_poco_map_world_seed as marker


draw, replay, require, controls, visual = pan.draw, pan.replay, pan.require, pan.controls, pan.visual
FIXED_RUN = 'poco-map-pan-preserve-01'
FIXED = {'profile': '8f57148ce36b9cede9039b81ab38ba0b189e6f5f9abfd708cbded0e4ba4700c7',
         'child': '6efd77ae16e96924b4a0829a21938c4ac2e61dd61cb7ef996f6c612905638c08',
         'native': '29163e6b6737cc14545da743432157e9b25f5a8cc8f23bd589cd5f7e0e9044d2'}
SHIFT = (-800, 9)
ROW = re.compile(r'(\d{4}) status=(drawn|withheld) reason=(qualified|placement|point|target|origin|movement|bounds) '
                 r'shift=(-?\d{1,7}),(-?\d{1,7})')
PALETTE = np.asarray(((32, 30, 26), (242, 180, 79)), dtype=np.int16)
COUNTS = (33, 33, 33, 36, 36, 36)


def fixed_reference(stage):
    job = f'paldea-unified-za-{FIXED_RUN}'
    root = replay.PRIVATE / 'runs' / job
    lease = json.loads(draw.pinned(root / 'profile.json', 16 << 10, FIXED['profile']))
    report = json.loads(draw.pinned(root / 'child.log', 64 << 10, FIXED['child']).splitlines()[-1])
    native = json.loads(draw.pinned(replay.QA / FIXED_RUN / 'receipt.json', 64 << 10, FIXED['native']))
    _, signed_identity = pan.baseline(stage)
    require((lease['label'], lease['status'], lease['exit_code']) == (job, 'passed', 0)
            and lease['lease_released'] is lease['all_children_exited'] is True
            and report['kind'] == 'za_poco_fixed_start_preserves_original_map_movement'
            and (report['run'], report['native_receipt_sha256']) == (FIXED_RUN, FIXED['native'])
            and report['visual_pan']['visible_native_pan_verified'] is True
            and tuple(report['fixed_placement_by_renderer_frame'][str(pan.POST)]['derived_render_shift_px']) == SHIFT
            and native['profile_identity']['seed_main_sha256'] == replay.ARRIVAL_MAIN_SHA
            and native['profile_identity']['library_sha256'] == signed_identity[2]
            and native['global_input_or_desktop_switch'] is False,
            'The closed proven local-atlas placement and stroke changed.')
    return report, signed_identity[2]


def local_projection(lighthouse):
    world = marker.atlas
    for module, digest in ((world, marker.ATLAS_SOURCE), (world.atlas_fit, marker.ATLAS_FIT_SOURCE)):
        draw.pinned(Path(module.__file__), 64 << 10, digest)
    first, second = world.mesagoza.admission()
    require(first == second, 'The exact native Mesagoza control changed.')

    def horizontal(position):
        return complex(position[0], position[2])

    anchor = horizontal(lighthouse)
    world_to_screen = world.MESAGOZA_SHIFT / (horizontal(first) - anchor)
    origin, aperture, scale = 202.5 + 423.25j, 106 + 52j, 1.25  # Released local South Province fit.
    require(abs(5 * abs(world_to_screen) / scale - marker.ATLAS_SCALE) <= 5e-8,
            'The exact local world-to-atlas scale changed.')
    features, digest = world.atlas_fit.load_atlas()
    held, score, margin = world.held_terrain(features, world.held_frame(), scale)
    fit_position = world.WIDE_PORTRAIT + (world.road_position() - anchor) * world_to_screen
    held_error = abs(held - world.screen_to_atlas(fit_position, aperture, origin, scale))
    require(digest == marker.ATLAS_FEATURES and score >= .45 and margin >= .10 and held_error <= .5,
            'The frozen local atlas fit no longer qualifies at the independent road checkpoint.')
    checker, bounds = visual.checker_reference()
    backdrop, _ = controls.comparison()
    box, _ = visual.grid_metrics([visual.cropped(checker, frame, bounds) for frame in visual.OPEN],
                                 [visual.cropped(backdrop, frame, bounds) for frame in visual.OPEN])
    require(box is not None, 'The exact normalized atlas aperture no longer qualifies.')
    gain = world_to_screen / (scale * 600)
    offset = (origin + (world.WIDE_PORTRAIT - aperture) / scale) / 600 - anchor * gain
    return gain, offset, tuple(value + origin for value, origin in zip(box, bounds[:2] * 2, strict=True))


def project_screen(xz, projection):
    gain, offset, box = projection
    uv = gain * complex(*xz) + offset
    require(0 < uv.real < 1 and 0 < uv.imag < 1, 'The signed pin is outside the admitted atlas.')
    x0, y0, x1, y1 = box
    x, y = round(x0 + uv.real * (x1 - x0)), round(y0 + uv.imag * (y1 - y0))
    require(all(24 <= x + dx < 1896 and 24 <= y + dy < 1056 for dx, dy in ((0, 0), SHIFT)),
            'The exact signed fixture pin loses visible screen support.')
    return x, y


def initial_point():
    saved, supported = marker.saved_positions()
    lighthouse = marker.lighthouse.admitted_position()
    marker.compare(saved, supported, lighthouse, marker.ATLAS_SCALE)
    return project_screen((saved[0], saved[2]), local_projection(lighthouse))


def pin_rows(log):
    frames = pan.atlas.recenter.FRAMES
    result = {}
    for line in log.splitlines():
        if not line.startswith(pin_view.PREFIX):
            continue
        row = ROW.fullmatch(line.removeprefix(pin_view.PREFIX))
        require(row, 'Malformed private map pin row.')
        frame, status, reason, dx, dy = row.groups()
        frame, dx, dy = map(int, (frame, dx, dy))
        expected = (0, 0) if frame < 4000 else SHIFT
        drawn = status == 'drawn'
        require(frame in frames and frame not in result and drawn == (reason == 'qualified')
                and (dx, dy) == (expected if drawn else (0, 0)), 'Private map pin escaped the exact motion scope.')
        result[frame] = {'drawn': drawn, 'reason': reason, 'relative_shift_px': [dx, dy]}
    require(tuple(result) == frames, 'Expected the exact six private map pin decisions.')
    return result


def palette_counts(image):
    values = np.asarray(image, dtype=np.int16)
    return np.count_nonzero(np.max(np.abs(values[:, :, None, :] - PALETTE), axis=-1) <= 2, axis=(0, 1))


def assess(report, reference, point, samples):
    changes = {}
    for frame in (visual.FIELD, pan.PRE, pan.POST):
        dx, dy = SHIFT if frame == pan.POST else (0, 0)
        x, y = point[0] + dx, point[1] + dy
        bounds = (x - 9, y - 17, x + 10, y + 3)
        observed = palette_counts(visual.cropped(report, frame, bounds))
        control = palette_counts(visual.cropped(reference, frame, bounds))
        changes[frame] = (observed - control).tolist()
    passed = (all(samples[frame]['drawn'] and min(changes[frame]) >= 12 for frame in visual.OPEN)
              and max(changes[visual.FIELD]) < 5)
    return {'verified_visible_display_only_pin_moved_with_atlas': passed,
            'local_palette_pixel_gains': changes}


def run():
    stage = pan.atlas.admitted_asset()
    reference, library = fixed_reference(stage)
    point = initial_point()
    observer = SimpleNamespace(RUN=pin_view.RUN, admission=pin_view.admission, select_host=pin_view.select_host,
                               adapt=lambda plan, rows, role: pin_view.adapt(plan, rows, role, pin=point))
    payload = draw.pinned(replay.PRIVATE / pan.atlas.FILE, stage['arc_bytes'], stage['outer_arc_sha256'])
    status, report, samples = controls.replay_atlas(
        observer, payload, stage['outer_arc_sha256'], stage['mip_native_full_hash'], library,
        plan=pin_view.plan(), controller=pan.controller, late_counts=COUNTS, read_placement=pin_rows)
    if status:
        return status
    root = replay.QA / pin_view.RUN
    pan.recorded_input(draw.bounded_bytes(root / pan.RECORDED, 512))
    print(json.dumps(report | {'kind': 'za_poco_native_fixture_pin', 'fixed_atlas_reference_sha256': FIXED['native'],
                               'pin_by_renderer_frame': samples, 'visible_pin': assess(report, reference, point, samples),
                               'live_player_pose_authority_enabled': False, 'destination_or_travel_enabled': False,
                               'absolute_pin_or_world_coordinates_output': False}), flush=True)
    return 0


def self_test():
    stage = pan.atlas.admitted_asset()
    fixed_reference(stage)
    x, y = initial_point()
    assert x > 800 and 0 <= y <= 1070
    frames = pan.atlas.recenter.FRAMES
    rows = '\n'.join(f'{pin_view.PREFIX}{frame} status=drawn reason=qualified shift={"0,0" if frame < 4000 else "-800,9"}'
                     for frame in frames)
    assert all(row['drawn'] for row in pin_rows(rows).values())
    image = np.array([[PALETTE[0], PALETTE[1], [0, 0, 0]]])
    assert palette_counts(image).tolist() == [1, 1]
    print('Signed fixture projection, exact movement rows and authored palette checks passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        raise SystemExit(run())
