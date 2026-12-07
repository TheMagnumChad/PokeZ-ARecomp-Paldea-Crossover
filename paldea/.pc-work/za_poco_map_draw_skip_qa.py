"""Check whether the exact stock map draw contributes visible pixels."""

from argparse import ArgumentParser
from collections import Counter
import json
import re
from unittest.mock import patch

from za_poco_map_image_probe import CAPTURES, FINGERPRINTS, FULL, MINI, admission, captured, differences, draw, replay, require, signature


RUN = 'poco-map-draw-skip-01'
RELEASE = '39dbf19cab73f7ace6e1b5908f8bfe57d2dd9eb97d056afe83ee8eeb3ff5d092'
CHILD = 'b9230ed76c16fca5e20d2e4cf2c6e5068d31376229fe3ab8b9c2cd2f92eac954'
NATIVE = 'f1f0d13c276e2c72578cff3d57b21bfaa10ad240121c8dfe4f2bfd10db356483'
LOG = 'ba3ba9c5f1a45bba16af09444c9a9536cd422b700aa5fbed17fdf640499f1f8f'


def prepare():
    rows, role = admission()
    stock_plan, _ = replay.control('late')
    plan = stock_plan | {'label': RUN}
    fields = draw.host_fields(rows, FINGERPRINTS[0])
    select = lambda stock: draw.select_host(stock, fields)
    runner, control_sha = draw.adapt(plan, select, suppress_full_map_draw=True)
    return rows, role, plan, control_sha, runner, select


def coverage(hits, role):
    full, mini = signature(role, FULL), signature(role, MINI)
    return mini in hits.get(3540, ()) and all(full not in samples for samples in hits.values())


def observations(observed, rows, role, *, log_sha=None):
    path = replay.QA / RUN / 'game.log'
    raw = draw.pinned(path, draw.MAX_LOG_BYTES, log_sha) if log_sha else draw.bounded_bytes(path, draw.MAX_LOG_BYTES)
    log = raw.decode('utf-8', errors='replace')
    frames, hits = draw.parse(log, len(rows))
    baseline, _ = draw.observe('late', rows, FINGERPRINTS[0], released=True)
    pre_counts = Counter(baseline['renderer_frames'][frame][0] - count[0] for frame, count in frames.items() if frame < 3600)
    map_counts = Counter(baseline['renderer_frames'][frame][0] - count[0] for frame, count in frames.items() if frame > 3600)
    documented = any(re.search(r'debug skip list:.*\(' + FULL[1] + r'\) x\d+', line)
                     for line in log.splitlines() if line.startswith('[skips]'))
    field = differences(captured(baseline, 3400), captured(observed, 3400))
    colors = {str(frame): differences(captured(baseline, frame), captured(observed, frame)) for frame in CAPTURES}
    visible = all(max(row['mean_absolute_rgb_delta']) >= 4 for row in colors.values())
    return {'kind': 'za_poco_map_exact_shader_suppression_visual_control', 'target_full_map_fragment': FULL[0],
            'engine_debug_report_names_exact_shader': documented, 'early_minimap_draw_retained': coverage(hits, role),
            'pre_map_removed_draw_count_by_frequency': pre_counts, 'open_map_removed_draw_count_by_frequency': map_counts,
            'stock_map_open_native_receipt_sha256': draw.CAPPED_OPEN['receipt.json'],
            'field_and_map_aperture_difference': {'pre_map': field, 'map': colors},
            'full_map_family_has_visible_contribution': documented and coverage(hits, role) and visible
                and all(count > 0 for count in map_counts),
            'one_binding_contribution_verified': False, 'new_map_asset_or_region_selector_installed': False}


def run():
    rows, role, plan, control_sha, runner, select = prepare()
    with patch.dict(replay.RUNS, {'late': RUN}), patch.object(replay, 'control', return_value=(plan, control_sha)):
        with replay.route('late'):
            status = runner()
            if status != 0:
                return status
            _, identity, observed = replay.readback('late', released=False)
    stock = json.loads(draw.pinned(draw.STOCK / 'build-receipt.json', 16 << 10, draw.STOCK_RECEIPT_SHA))
    require(identity == (replay.ARRIVAL_MAIN_SHA, select(stock)[1], stock['library_sha256']),
            'The suppression replay did not use the identical observer host, game library and save.')
    print(json.dumps(observed | observations(observed, rows, role) | {'same_game_library_observer_host_and_save': True}), flush=True)
    return 0


def readback():
    rows, role = admission()
    job = 'paldea-unified-za-' + RUN
    root = replay.PRIVATE / 'runs' / job
    slot = json.loads(draw.pinned(root / 'profile.json', 16 << 10, RELEASE))
    require((slot['label'], slot['status'], slot['exit_code'], slot['all_children_exited'], slot['lease_released'])
            == (job, 'passed', 0, True, True), 'The exact map suppression lease did not close.')
    report = json.loads(draw.pinned(root / 'child.log', 32 << 10, CHILD).splitlines()[-1])
    native = json.loads(draw.pinned(replay.QA / RUN / 'receipt.json', 64 << 10, NATIVE))
    require(native['exit_code'] == 0 and native['game_render_series_complete'] is True
            and report['native_receipt_sha256'] == NATIVE and report['same_game_library_observer_host_and_save'] is True,
            'The exact map suppression native receipt changed.')
    return observations(report, rows, role, log_sha=LOG) | {'native_receipt_sha256': NATIVE, 'lease_release_sha256': RELEASE}


def self_test():
    _, role, plan, digest, runner, _ = prepare()
    assert callable(runner) and plan['label'] == RUN and len(digest) == 64
    mini = signature(role, MINI)
    assert coverage({3540: [mini], 3750: []}, role)
    assert not coverage({3540: [mini], 3750: [signature(role, FULL)]}, role)
    print('Existing private renderer, signed route and minimap/suppression distinction admitted offline.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--readback', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.readback:
        print(json.dumps(readback()), flush=True)
    else:
        raise SystemExit(run())
