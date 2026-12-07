"""Driver after a fresh Continue, d3 (diagnostic): like za_station_driver_talk.py d1 (fresh Continue from the
two-actor train save, walk to the Driver, A), but on the scoped ride-offer host clerk-unpause-08 with the warm
writer mode, the taxi edit and scope flags and the ride-offer overlay, so the log shows whether the region swap,
the clerk/driver unpause and the taxi script edit run on this path. Frames show the bubble and the talk.
usage: za_station_driver_talk_d3.py [plan]"""
from functools import partial
from hashlib import sha256
import json
import sys
from unittest.mock import patch

import za_station_clerk_unpause as unpause
import za_station_clerk_unpause_two as two
import za_station_clerk_unpause_scope as scope
import za_station_clerk_unpause_scope2 as scope2
import za_station_driver_talk as talk

lobby = unpause.lobby
RUN = 'cl-drv-d3'
INPUTS = talk.VARIANTS['d1'][1] + ',3100:A:10,3300:A:10'
CAPTURES = [2180, 2420, 2530, 2650, 2800, 3000, 3200, 3400]


def main():
    root = lobby.QA / two.RUN
    raw = lobby.bounded_bytes(root / 'receipt.json', 128 << 10)
    save = json.loads(raw)['academy_area_registry']['save']
    lobby.require(save['same_ordered_party'] and save['final_native_authentication_verified'],
                  'The two-actor train run did not leave an authenticated same-party Academy save')
    _, _, library = lobby.control()
    with scope2.selection():
        exe, host = lobby.lobby_executable(library)
    assets, _ = lobby.clerk_roster(with_driver=True)
    assets = assets | scope.overlay_and_stock(quiet_ride=True)
    flags = unpause.flags('warm') | {scope.FLAG: '1', 'LARECOMP_QA_TAXI_STOCK_DIR': str(scope.STOCK_DIR)}
    runner = lobby.station.runner(exe, host, {}, label=RUN, route_input=INPUTS, runtime_flags=flags)
    mount = partial(lobby.mount_updated_lobby, label=RUN, overlay=assets)
    original_load = lobby.station.load_control

    def load_control(plan):
        control, *rest = original_load(plan)
        lobby.require(control.get('input') == INPUTS and control.get('capture_frames') == CAPTURES, 'Expected the d3 plan')
        return (dict(control, input='900:A:10', capture_frames=[2180, 2850]), *rest)

    error = None
    try:
        with (patch.multiple(lobby.station, RUN=two.RUN, CONTINUE=RUN, ARRIVAL_SHA=sha256(raw).hexdigest(),
                             ARRIVAL_SAVE=save['final_private_main_sha256']),
              patch.object(lobby.station.submit.qa, 'main', runner),
              patch.object(lobby.registry, 'FILE', lobby.LAYER / lobby.registry.PATH),
              patch.object(lobby.registry, 'mount', mount),
              patch.object(lobby.station, 'load_control', load_control)):
            lobby.station.continue_arrival()
    except ValueError as failure:
        error = str(failure)
    if not (lobby.QA / RUN / 'game.log').exists():
        print(json.dumps({'variant': 'd3', 'pre_launch_error': error}), flush=True)
        raise SystemExit(1)
    log = lobby.bounded_bytes(lobby.QA / RUN / 'game.log', 16 << 20).decode('utf-8', errors='replace')
    keep = ('[qa-taxi', '[qa-unpause', '[qa-clerk', '[qa-ready')
    print(json.dumps({'variant': 'd3', 'post_check': error,
                      'lines': [l for l in log.splitlines() if l.startswith(keep)][:150]}), flush=True)


def write_plan():
    base = json.load(open('unified-za-cl-unp-c1.json'))
    base.update(label=RUN, input=INPUTS, capture_frames=CAPTURES, qa_save_seed=two.RUN, stop_frame=3500)
    with open(f'unified-za-{RUN}.json', 'w', newline='\n') as stream:
        stream.write(json.dumps(base, indent=2) + '\n')


if __name__ == '__main__':
    write_plan() if sys.argv[1:] == ['plan'] else main()
