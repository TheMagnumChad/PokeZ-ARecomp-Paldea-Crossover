"""Run the direct Academy arrival with only its already approved native Driver root."""

from argparse import ArgumentParser
import json
from struct import pack_into
from unittest.mock import patch

import za_station_ready_trace as ready


lobby = ready.lobby
RUN = 'adieu-dr01'
CONTROL = lobby.control
INPUT = lobby.station.STATION_INPUT + ',6920:STICK_UP:24'


def stock_driver(*, with_driver=False):
    lobby.require(not with_driver, 'Expected the one-actor comparison')
    source = lobby.QA / lobby.RUN / 'data' / lobby.LAYER / lobby.ACTOR_NUMBERED
    body = lobby.station.pinned(source, 1 << 20, 'd9943436fe1ea90faf89378d5cb97b46554f2aaf9285c40524195f5bb94fe83e')
    budget = lobby._Budget()
    reader = lobby._Reader(memoryview(body), budget)
    roots = reader.root.vector(4, 2, required=True)
    lobby.require(len(roots) == 2 and not reader.root.vector(5, 0, required=True), 'The approved actor scene changed')
    field = reader.root.pointer(4, required=True)
    graph = lobby.object_graph(reader, roots[:1])
    actor = lobby.nested_reader(reader, graph[roots[0]])
    lobby.require(actor.raw_string(actor.root.pointer(0, required=True)) == lobby.DRIVER_NAME.encode('ascii'),
                  'The first root is no longer the original native Driver')
    result = bytearray(body)
    pack_into('<I', result, field, 1)
    checked = lobby._Reader(memoryview(result), budget)
    lobby.require(checked.root.vector(4, 1, required=True) == roots[:1] and lobby.object_graph(checked, roots[:1]) == graph,
                  'The original Driver root changed')
    return dict.fromkeys((lobby.ACTOR, lobby.ACTOR_NUMBERED), bytes(result)), (lobby.ACTOR_NUMBERED,)


def control(label):
    plan, seed, library = CONTROL(label)
    plan.update(input=INPUT, stop_frame=7210, capture_frames=[4160, 4780, 5050, 5600, 6300, 6880, 7170])
    return plan, seed, library


def run():
    with patch.object(ready, 'RUNS', {'staffed': RUN}), patch.multiple(lobby, control=control, INPUT=INPUT, clerk_roster=stock_driver):
        ready.replay('staffed')
    receipt = json.loads(lobby.bounded_bytes(lobby.QA / RUN / 'receipt.json', 128 << 10))
    lobby.require(receipt['academy_area_registry']['save']['final_main_matches_input'], 'The no-save comparison wrote unexpected bytes')
    print(json.dumps({'stock_driver_only': True, 'capture_needs_visual_review': 6880}), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        files, needed = stock_driver()
        assert files[lobby.ACTOR] == files[lobby.ACTOR_NUMBERED] and needed == (lobby.ACTOR_NUMBERED,)
        plan, _, library = control(RUN)
        with ready.select_build():
            lobby.lobby_executable(library)
        assert plan['input'].endswith('6920:STICK_UP:24') and plan['stop_frame'] > plan['capture_frames'][-1]
    else:
        run()
