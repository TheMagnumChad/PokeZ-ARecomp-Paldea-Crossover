"""Run a passive live Player check from the signed private Poco Continue."""

from argparse import ArgumentParser
import json
from math import isfinite
from unittest.mock import patch

import za_poco_map_draw_qa as draw
import za_poco_map_live_player as live
import za_poco_map_world_seed as seed


replay, require = draw.replay, draw.require
ARM = 'late-hold'


def control():
    _, identity, previous = replay.readback(ARM, released=True)
    require(previous['native_receipt_sha256'] == replay.LATE_HOLD_RECEIPT
            and identity[0] == replay.ARRIVAL_MAIN_SHA and previous['native_saved_area'] == 'p1_poco'
            and previous['plus_delivered'] is False, 'The exact signed A-only Poco comparison changed.')
    base, _ = replay.control(ARM)
    require(base['input'] == '900:A:10' and base['qa_save_seed'] == 'poco-gare-arrival-01',
            'Expected the clean signed Poco Continue with no map, movement or save input.')
    saved, supported = seed.saved_positions()
    x, _, z = saved
    require(isfinite(x) and isfinite(z) and abs(x - supported[0]) < .002 and abs(z - supported[2]) < .002,
            'The admitted signed checkpoint loses its exact spatial support.')
    return base | {'label': live.RUN}, (x, z), identity[2]


def run():
    plan, expected, library = control()
    runner, control_sha = live.adapt(plan, expected)
    with patch.dict(replay.RUNS, {ARM: live.RUN}), patch.object(replay, 'control', return_value=(plan, control_sha)):
        with replay.route(ARM):
            status = runner()
            if status:
                return status
            _, identity, report = replay.readback(ARM, released=False)
    stock = json.loads(draw.pinned(draw.STOCK / 'build-receipt.json', 16 << 10, draw.STOCK_RECEIPT_SHA))
    require(identity == (replay.ARRIVAL_MAIN_SHA, live.select_host(stock)[1], library),
            'The original library, signed private save or passive Player observer changed.')
    log = draw.bounded_bytes(replay.QA / live.RUN / 'game.log', draw.MAX_LOG_BYTES).decode('utf-8', errors='replace')
    print(json.dumps(report | {'kind': 'za_poco_signed_live_player_observation',
                               'prior_a_only_receipt_sha256': replay.LATE_HOLD_RECEIPT,
                               'original_live_player': live.readback(log), 'expected_xz_from_signed_save': True,
                               'native_scene_name_or_active_region_enabled': False,
                               'raw_pose_handle_or_name_output': False}), flush=True)
    return 0


def self_test():
    plan, expected, library = control()
    runner, control_sha = live.adapt(plan, expected)
    assert callable(runner) and len(control_sha) == len(library) == 64 and plan['input'] == '900:A:10'
    print('Exact signed A-only control, private checkpoint and passive host adapter passed dry checks.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        raise SystemExit(run())
