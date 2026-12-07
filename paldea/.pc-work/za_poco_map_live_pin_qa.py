"""Verify the private Poco map pin uses the live Player rather than a saved point."""

from argparse import ArgumentParser
import json
import re
from types import SimpleNamespace

import za_poco_map_fixture_pin_qa as fixture
import za_poco_map_live_pin_observer as bridge
import za_poco_map_live_player as player


draw, replay, require, controls = fixture.draw, fixture.replay, fixture.require, fixture.controls
pan, marker = fixture.pan, fixture.marker
ROW = re.compile(r'(\d{4}) status=(drawn|withheld) reason=(qualified|placement|sample|aperture|target|origin|movement|bounds) '
                 r'source=(live|none) source_frame=(3599|0) shift=(-?\d{1,7}),(-?\d{1,7})')


def calibration():
    saved, supported = marker.saved_positions()
    lighthouse = marker.lighthouse.admitted_position()
    marker.compare(saved, supported, lighthouse, marker.ATLAS_SCALE)
    projection = fixture.local_projection(lighthouse)
    gain, bias, aperture = projection
    affine = ((gain.real, -gain.imag, bias.real), (gain.imag, gain.real, bias.imag))
    # The signed pose predicts pixels for readback only. The runtime receives the affine and aperture alone.
    expected_point = fixture.project_screen((saved[0], saved[2]), projection)
    return affine, aperture, expected_point


def rows(log):
    frames = pan.atlas.recenter.FRAMES
    samples = {}
    for line in log.splitlines():
        if not line.startswith(bridge.PREFIX):
            continue
        row = ROW.fullmatch(line.removeprefix(bridge.PREFIX))
        require(row, 'Malformed private live map pin result.')
        frame, status, reason, source, source_frame, dx, dy = row.groups()
        frame, source_frame, dx, dy = map(int, (frame, source_frame, dx, dy))
        drawn = status == 'drawn'
        expected = (0, 0) if frame < 4000 else fixture.SHIFT
        require(frame in frames and frame not in samples and drawn == (reason == 'qualified')
                and (source, source_frame) == (('live', 3599) if drawn else ('none', 0))
                and (dx, dy) == (expected if drawn else (0, 0)), 'A map pin decision escaped its live scope.')
        samples[frame] = {'drawn': drawn, 'reason': reason, 'source': source, 'source_frame': source_frame,
                          'relative_shift_px': [dx, dy]}
    require(tuple(samples) == frames, 'Expected the exact six live-map pin decisions.')
    return samples


def run():
    stage = pan.atlas.admitted_asset()
    reference, library = fixture.fixed_reference(stage)
    affine, aperture, point = calibration()
    observer = SimpleNamespace(RUN=bridge.RUN, admission=bridge.admission, select_host=bridge.select_host,
                               adapt=lambda plan, a, b: bridge.adapt(plan, a, b, affine=affine, aperture=aperture))
    payload = draw.pinned(replay.PRIVATE / pan.atlas.FILE, stage['arc_bytes'], stage['outer_arc_sha256'])
    status, report, samples = controls.replay_atlas(
        observer, payload, stage['outer_arc_sha256'], stage['mip_native_full_hash'], library,
        plan=bridge.plan(), controller=pan.controller, late_counts=fixture.COUNTS, read_placement=rows)
    if status:
        return status
    root = replay.QA / bridge.RUN
    pan.recorded_input(draw.bounded_bytes(root / pan.RECORDED, 512))
    log = draw.bounded_bytes(root / 'game.log', draw.MAX_LOG_BYTES).decode('utf-8', errors='replace')
    observed = player.readback(log)
    stable = (observed['live_named_player_actor_verified'] and observed['same_actor_through_pre_plus_samples']
              and observed['typed_scene_root_continuity_verified']
              and all(sample['expected_xz'] == 'not_configured' for sample in observed['samples']))
    require(not any(sample['drawn'] for sample in samples.values()) or stable,
            'A live pin drew without the independently qualifying live Actor and scene.')
    pixels = fixture.assess(report, reference, point, samples)
    print(json.dumps(report | {'kind': 'za_poco_private_pin_from_live_actor', 'live_player': observed,
                               'pin_by_renderer_frame': samples, 'visible_pin': pixels,
                               'live_actor_drives_visible_pin': stable and pixels['verified_visible_display_only_pin_moved_with_atlas'],
                               'saved_pose_passed_to_runtime': False, 'canonical_active_scene_verified': False,
                               'live_field_movement_tested': False, 'travel_enabled': False}), flush=True)
    return 0


def self_test():
    affine, aperture, _ = calibration()
    runner, digest = bridge.adapt(bridge.plan(), *bridge.admission(), affine=affine, aperture=aperture)
    assert len(digest) == 64 and callable(runner)
    text = '\n'.join(f'{bridge.PREFIX}{frame} status=drawn reason=qualified source=live source_frame=3599 '
                     f'shift={"0,0" if frame < 4000 else "-800,9"}' for frame in pan.atlas.recenter.FRAMES)
    assert all(row['source_frame'] == 3599 for row in rows(text).values())
    print('Private calibration, native plan, exact live-source marker and adapter passed dry checks.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        raise SystemExit(run())
