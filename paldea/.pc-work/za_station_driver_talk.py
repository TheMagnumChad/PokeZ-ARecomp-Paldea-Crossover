"""Academy lobby Driver talk check (private): fresh Continue from the two-actor unpause-03 train save (both lobby
actors), then internal scripted controller input to reach the Driver and press A. Frames show the Driver dialogue.
Usage: za_station_driver_talk.py <variant>; each variant is one input plan."""

from functools import partial
from hashlib import sha256
import json
import sys
from unittest.mock import patch

import za_station_clerk_unpause as unpause
import za_station_clerk_unpause_two as two

lobby = unpause.lobby
VARIANTS = {
    'd1': ('cl-drv-d1', '900:A:10,2300:RSTICK_RIGHT:78,2450:STICK_LEFT:25,2550:STICK_UP:60,2700:A:10,2900:A:10',
           [2180, 2420, 2530, 2650, 2800, 3000]),
    # d2: the same approach with the train route's message overlay mounted (the train run showed the Driver's text)
    'd2': ('cl-drv-d2', '900:A:10,2300:RSTICK_RIGHT:78,2450:STICK_LEFT:25,2550:STICK_UP:60,2700:A:10,2900:A:10',
           [2180, 2420, 2530, 2650, 2800, 3000]),
}
WITH_FILES = {'d2'}


def main(variant):
    run, inputs, captures = VARIANTS[variant]
    root = lobby.QA / two.RUN
    raw = lobby.bounded_bytes(root / 'receipt.json', 128 << 10)
    save = json.loads(raw)['academy_area_registry']['save']
    lobby.require(save['same_ordered_party'] and save['final_native_authentication_verified'],
                  'The two-actor train run did not leave an authenticated same-party Academy save')
    _, _, library = lobby.control()
    with two.selection():
        exe, host = lobby.lobby_executable(library)
    assets, _ = lobby.clerk_roster(with_driver=True)
    files = lobby.station.prompt.prepare()[0] if variant in WITH_FILES else {}
    runner = lobby.station.runner(exe, host, files, label=run, route_input=inputs, runtime_flags=unpause.flags('cold'))
    mount = partial(lobby.mount_updated_lobby, label=run, overlay=assets)
    original_load = lobby.station.load_control

    def load_control(plan):
        control, *rest = original_load(plan)
        lobby.require(control.get('input') == inputs and control.get('capture_frames') == captures,
                      'Expected the Driver talk plan')
        return (dict(control, input='900:A:10', capture_frames=[2180, 2850]), *rest)

    error = None
    try:
        with (patch.multiple(lobby.station, RUN=two.RUN, CONTINUE=run, ARRIVAL_SHA=sha256(raw).hexdigest(),
                             ARRIVAL_SAVE=save['final_private_main_sha256']),
              patch.object(lobby.station.submit.qa, 'main', runner),
              patch.object(lobby.registry, 'FILE', lobby.LAYER / lobby.registry.PATH),
              patch.object(lobby.registry, 'mount', mount),
              patch.object(lobby.station, 'load_control', load_control)):
            lobby.station.continue_arrival()
    except ValueError as failure:
        error = str(failure)
    print(json.dumps({'variant': variant, 'post_check': error}), flush=True)


def write_plan(variant):
    run, inputs, captures = VARIANTS[variant]
    base = json.load(open('unified-za-cl-unp-c1.json'))
    base.update(label=run, input=inputs, capture_frames=captures, qa_save_seed=two.RUN)
    with open(f'unified-za-{run}.json', 'w', newline='\n') as stream:
        stream.write(json.dumps(base, indent=2) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'plan':
        write_plan(sys.argv[2])
    else:
        main(sys.argv[1])
