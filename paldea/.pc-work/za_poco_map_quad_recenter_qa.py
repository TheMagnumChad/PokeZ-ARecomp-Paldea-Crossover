"""Compare the exact Poco checker with and without the private atlas placement fix."""

from argparse import ArgumentParser
import json
import re
from unittest.mock import patch

import numpy as np

from verify_violet_academy_walk_runtime import scoped_readback
from za_lumiose_stock_map_atlas_probe import checker_delta
import za_poco_map_loose_texture_qa as loose
import za_poco_map_quad_recenter_observer as recenter


draw, replay, require = loose.draw, loose.replay, loose.require
family, intake, parse_family = loose.family, loose.intake, loose.witness.parse
ARC = '6a901d0c0011784cbac8b9d3fbfc7b326f780274be2f23b7f56d27f3a2e19de4'
MIP = '74cc74ee7c183406'
CONTROL = {'profile': '7b18b4d66327c7430e919b432c0560c93ece9133265b826794cb313771015bd6',
           'child': 'edfc5b25cf850598cfccf8fd83742d860911977bc1543e43053125cc18bbfbe0',
           'native': '12e96b37507105d9a11c4327866cc53e90e698f940fe2246ad4c81b6834b4c3c'}
ROW = re.compile(r'(\d{4}) status=(applied|withheld) reason=([a-z0-9_]{1,40}) rect=(-?\d{1,4}(?:,-?\d{1,4}){3})')
CAPTURES = (3540, *family.image.CAPTURES)


def comparison():
    job = f'paldea-unified-za-{loose.RUN}'
    root = replay.PRIVATE / 'runs' / job
    release = json.loads(draw.pinned(root / 'profile.json', 16 << 10, CONTROL['profile']))
    child = json.loads(draw.pinned(root / 'child.log', 64 << 10, CONTROL['child']).splitlines()[-1])
    native = json.loads(draw.pinned(loose.ROOT / 'receipt.json', 64 << 10, CONTROL['native']))
    require((release['label'], release['status'], release['exit_code']) == (job, 'passed', 0)
            and release['all_children_exited'] is release['lease_released'] is True
            and child['run'] == loose.RUN and child['native_receipt_sha256'] == CONTROL['native']
            and child['kind'] == 'za_poco_private_exact_map_mip_replacement'
            and child['outer_arc_sha256'] == ARC and child['mip_native_full_hash'] == MIP
            and child['exact_uploaded_test_mip_used_on_six_map_draws'] is True
            and child['visible_same_size_map_texture_replacement_verified'] is False
            and native['exit_code'] == 0 and native['game_render_series_complete'] is True
            and native['global_input_or_desktop_switch'] is False
            and native['profile_identity']['seed_main_sha256'] == replay.ARRIVAL_MAIN_SHA,
            'The closed private checker visibility comparison changed.')
    return child, native['profile_identity']['library_sha256']


def treatments(log):
    results = {}
    for line in log.splitlines():
        if not line.startswith(recenter.PREFIX):
            continue
        row = ROW.fullmatch(line.removeprefix(recenter.PREFIX))
        require(row, 'Malformed private atlas placement row.')
        frame, status, reason, coords = row.groups()
        frame = int(frame)
        rect = list(map(int, coords.split(',')))
        x0, y0, x1, y1 = rect
        applied = status == 'applied'
        require(frame in recenter.FRAMES and frame not in results
                and applied == (reason == 'qualified')
                and ((applied and 0 <= x0 < x1 <= 1920 and 0 <= y0 < y1 <= 1080)
                     or (not applied and rect == [-1] * 4)), 'Placement escaped its exact scope or qualified bounds.')
        results[frame] = {'applied': applied, 'reason': reason, 'bounds_px': rect if applied else None}
    require(tuple(results) == tuple(recenter.FRAMES), 'The exact six placement attempts did not report.')
    return results


def local_colors(current, previous, bounds):
    scale = 6  # captured() reduces 1920x1080 to 320x180.
    x0, y0, x1, y1 = bounds
    row, col = slice((y0 + 5) // scale, y1 // scale), slice((x0 + 5) // scale, x1 // scale)

    def proportions(image):
        r, g, b = np.moveaxis(image[row, col], -1, 0)
        magenta = (np.minimum(r, b) >= 120) & (np.minimum(r, b) - g >= 50)
        green = (g >= 120) & (g - np.maximum(r, b) >= 50)
        return np.array([magenta.mean(), green.mean()])

    levels = proportions(current)
    gain = levels - proportions(previous)
    return {'magenta_green_fraction': levels.round(6).tolist(),
            'magenta_green_gain': gain.round(6).tolist(), 'both_checker_colors': bool(np.all(gain >= .05))}


def replay_atlas(observer, payload, arc_sha, mip_hash, reference_library, *, plan=None, controller=None,
                 late_counts=(33, 33, 33, 33, 33, 33), read_placement=treatments):
    rows, role = observer.admission()
    if plan is None:
        base, _ = replay.control('late')
        plan = base | {'label': observer.RUN}
    require(plan['label'] == observer.RUN, 'Expected the exact private atlas replay label.')
    runner, control_sha = observer.adapt(plan, rows, role)
    root = replay.QA / observer.RUN
    original = replay.scene.mount

    def mount(name, data):
        require(name == replay.scene.OUTDOOR_MODE and data == root / 'data' and data.resolve(strict=True) == data,
                'Expected only the private signed Poco atlas mount.')
        result = original(name, data)
        path = data / intake.RELATIVE
        path.parent.mkdir(parents=True, exist_ok=False)
        with path.open('xb') as stream:
            stream.write(payload)
        return result

    with (patch.dict(replay.RUNS, {'late': observer.RUN}),
          patch.object(replay, 'control', return_value=(plan, control_sha)),
          patch.object(replay, 'controller', controller or replay.controller)):
        with replay.route('late'), patch.object(replay.scene, 'mount', mount):
            status = runner()
            if status:
                return status, None, None
            _, identity, report = replay.readback('late', released=False)
    stock = json.loads(draw.pinned(draw.STOCK / 'build-receipt.json', 16 << 10, draw.STOCK_RECEIPT_SHA))
    require(identity == (replay.ARRIVAL_MAIN_SHA, observer.select_host(stock, rows, role)[1], reference_library),
            'Expected the exact private placement host, signed Poco save and original game library.')
    delivery = scoped_readback(root, [intake.ROW | {'sha256': arc_sha}])
    require(delivery['all_focused_full_native_ranges'], 'The exact private atlas ARC did not read in full.')
    log = draw.bounded_bytes(root / 'game.log', draw.MAX_LOG_BYTES).decode('utf-8', errors='replace')
    layers, counts, present = parse_family(log, family.FRAMES)
    require(loose.matched_texture(layers, mip_hash) and all(
        (expected is None or counts[frame] == expected)
        and layers[frame][1]['direct'] == '1/6/1' and present.get(frame) == [1]
        for frame, expected in zip(recenter.FRAMES, late_counts, strict=True)),
        'Expected the same six indexed atlas draws on the presented map target.')
    return 0, report, read_placement(log)


def run():
    reference, reference_library = comparison()
    payload = draw.pinned(loose.ROOT / 'data' / intake.RELATIVE, intake.STOCK_WIDTH, ARC)
    status, report, placement = replay_atlas(recenter, payload, ARC, MIP, reference_library)
    if status:
        return status
    images = {3540: checker_delta(family.image.captured(report, 3540), [family.image.captured(reference, 3540)])}
    for frame in family.image.CAPTURES:
        bounds = placement[frame]['bounds_px']
        images[frame] = local_colors(family.image.captured(report, frame), family.image.captured(reference, frame),
                                     bounds) if bounds else None
    visible = (not images[3540]['both_checker_colors_in_central_aperture']
               and all(images[frame] and images[frame]['both_checker_colors'] for frame in family.image.CAPTURES))
    print(json.dumps(report | {'kind': 'za_poco_private_map_checker_placement_control',
                               'same_checker_arc_sha256': ARC, 'baseline_native_sha256': CONTROL['native'],
                               'verified_mip_sample_in_all_six_settled_frames': True,
                               'placement_by_renderer_frame': placement, 'capture_color_difference': images,
                               'placement_applied_in_all_six_frames': all(item['applied'] for item in placement.values()),
                               'visible_checker_from_placement_verified': visible,
                               'paldea_region_map_enabled': False, 'raw_output_bytes': 0}), flush=True)
    return 0


def self_test():
    report, _ = comparison()
    assert all(str(frame) in report['capture_sha256'] for frame in CAPTURES)
    rows = '\n'.join(f'{recenter.PREFIX}{frame} status=applied reason=qualified rect=32,40,1880,1040'
                     for frame in recenter.FRAMES)
    assert all(item['applied'] for item in treatments(rows).values())
    rows = rows.replace('applied reason=qualified rect=32,40,1880,1040', 'withheld reason=source rect=-1,-1,-1,-1')
    assert not any(item['applied'] for item in treatments(rows).values())
    old = np.zeros((180, 320, 3), dtype=np.int16)
    treatment = old.copy()
    treatment[30:160, 100:108] = (255, 0, 255)
    treatment[30:160, 108:116] = (0, 255, 0)
    assert local_colors(treatment, old, [600, 180, 696, 960])['both_checker_colors']
    assert not local_colors(treatment, treatment, [600, 180, 696, 960])['both_checker_colors']
    print('Sealed checker comparison, exact placement rows and narrow visible-region controls passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        raise SystemExit(run())
