"""Driver after a fresh Continue, d6 (W1 child, 2026-11-30), on clerk-unpause-15; same input as d5 (cl-drv-d5).
d5 result: blank overhead bubble, A opened nothing (f2450-2950), taxi.dat never read (romfs-reads.log), zero area-builder
calls; the edit and cut still applied at f968-1003. Expected in d6: the same blank bubble (the bank is not loaded on a
Continue into the Academy; -15 does not load it yet), plus "[qa-taxi-scope] text bank not read yet" at the Paldea
switch and any [qa-taxi-area] lines. d6 checks that -15 boots, edits and cuts on Continue as -14 did.
d5 notes (kept):
Continues from t24's Academy save (QA run cl-drv-tr: No + Save at Uva Academy, final main 029382b8...), walks back to
the Driver and talks. Pass: the prompt "[name]? Are you ready to go to the train station?" and a Yes/No-only menu, not
a blank bubble. No choice is made and nothing is saved (stop f3000).

Why d3/d3b failed before launch: za_station_adieu_travel.continue_arrival checks the plan *as patched by
load_control* against {stop_frame 3100, capture_frames [2180, 2850], input '900:A:10', ...}; d3's load_control kept
its own stop_frame (3500), so the check raised "Expected only Continue and the independent Academy scene". d4's
load_control returns exactly the expected Continue-only control (the real plan file still drives the run).

Route: t24 saved after No -> STICK_DOWN:30 (f6600) -> STICK_UP:24 (f6920) -> camera turn -> Save, so the player
stands ~6 walk frames south of the talk spot facing the talk-time "up". Continue -> STICK_UP:8 -> STICK_RIGHT:10
(the t15 turn toward the Driver) -> A (talk) -> A (end of prompt text; the menu appeared ~130 frames after it in t24).
usage: za_station_driver_talk_d6.py [plan]"""
from functools import partial
from hashlib import sha256
import json
import sys
from unittest.mock import patch

import za_station_clerk_unpause as unpause
import za_station_clerk_unpause_scope as scope
import za_station_clerk_unpause_scope8 as scope8

lobby = unpause.lobby
assert scope8.BUILD == 'clerk-unpause-15'
RUN = 'cl-drv-d6'
SOURCE_RUN = 'cl-drv-tr'
SOURCE_SAVE = '029382b812723ebd9a4214bcd0a0d13734310384e4230916ec8c53ed3b9ef3bf'
INPUTS = '900:A:10,2300:STICK_UP:8,2360:STICK_RIGHT:10,2450:A:10,2650:A:10'
CAPTURES = [2180, 2300, 2380, 2450, 2520, 2600, 2700, 2780, 2850, 2950]
STOP = 3000
EXPECTED = {'label': RUN, 'stop_frame': 3100, 'capture_frames': [2180, 2850], 'input': '900:A:10',
            'trace_reads': True, 'qa_save_seed': SOURCE_RUN,
            'academy_area_registry_ingredient': 'academy-registry-own-scene'}


def plan():
    return {'label': RUN, 'stop_frame': STOP, 'capture_frames': CAPTURES, 'input': INPUTS, 'trace_reads': True,
            'qa_save_seed': SOURCE_RUN, 'academy_area_registry_ingredient': 'academy-registry-own-scene'}


def main():
    root = lobby.QA / SOURCE_RUN
    raw = lobby.bounded_bytes(root / 'receipt.json', 128 << 10)
    save = json.loads(raw)['academy_area_registry']['save']
    lobby.require(save['same_ordered_party'] and save['final_native_authentication_verified'] and
                  save['native_area_id_retained'] and save['final_private_main_sha256'] == SOURCE_SAVE,
                  "t24's authenticated same-party Academy save changed")
    on_disk = json.loads(lobby.bounded_bytes(lobby.station.WORK / f'unified-za-{RUN}.json', 64 << 10))
    lobby.require(on_disk == plan(), 'The d6 plan file differs from the script (run "plan" once)')
    _, _, library = lobby.control()
    with scope8.selection():
        exe, host = lobby.lobby_executable(library)
    assets, _ = lobby.clerk_roster(with_driver=True)
    assets = assets | scope.overlay_and_stock(quiet_ride=True)
    flags = unpause.flags('warm') | {scope.FLAG: '1', 'LARECOMP_QA_TAXI_STOCK_DIR': str(scope.STOCK_DIR)}
    runner = lobby.station.runner(exe, host, {}, label=RUN, route_input=INPUTS, runtime_flags=flags)
    mount = partial(lobby.mount_updated_lobby, label=RUN, overlay=assets)
    original_load = lobby.station.load_control

    def load_control(path):
        control, *rest = original_load(path)
        lobby.require(control == plan(), 'Expected the d6 plan')
        return (dict(EXPECTED), *rest)

    error = None
    try:
        with (patch.multiple(lobby.station, RUN=SOURCE_RUN, CONTINUE=RUN, ARRIVAL_SHA=sha256(raw).hexdigest(),
                             ARRIVAL_SAVE=SOURCE_SAVE),
              patch.object(lobby.station.submit.qa, 'main', runner),
              patch.object(lobby.registry, 'FILE', lobby.LAYER / lobby.registry.PATH),
              patch.object(lobby.registry, 'mount', mount),
              patch.object(lobby.station, 'load_control', load_control)):
            lobby.station.continue_arrival()
    except ValueError as failure:
        error = str(failure)
    if not (lobby.QA / RUN / 'game.log').exists():
        print(json.dumps({'variant': 'd6', 'pre_launch_error': error}), flush=True)
        raise SystemExit(1)
    log = lobby.bounded_bytes(lobby.QA / RUN / 'game.log', 16 << 20).decode('utf-8', errors='replace')
    keep = ('[qa-taxi', '[qa-unpause', '[qa-clerk', '[qa-ready')
    print(json.dumps({'variant': 'd6', 'post_check': error,
                      'lines': [l for l in log.splitlines() if l.startswith(keep)][:150]}), flush=True)


def write_plan():
    with open(lobby.station.WORK / f'unified-za-{RUN}.json', 'w', newline='\n') as stream:
        stream.write(json.dumps(plan(), indent=2) + '\n')


if __name__ == '__main__':
    write_plan() if sys.argv[1:] == ['plan'] else main()
