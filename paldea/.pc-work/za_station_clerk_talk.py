"""Receptionist interaction check (private): fresh Continue from the unpause-restore train save, then walk to the
desk and press A with internal scripted input; frames show whether the receptionist's dialogue opens. Observation
only; the restore build is za_station_clerk_unpause (its gate change is inactive on a Continue)."""

from functools import partial
from hashlib import sha256
import json
from unittest.mock import patch

import za_station_clerk_unpause as unpause

lobby = unpause.lobby
import sys
RUN, INPUT = {'t1': ('cl-unp-t1', '900:A:10,2250:STICK_UP:20,2350:A:10,2650:A:10'),
              't2': ('cl-unp-t2', '900:A:10,2200:STICK_UP:80,2350:A:10,2650:A:10')}[sys.argv[1] if len(sys.argv) > 1 else 't1']
CAPTURES = [2180, 2300, 2450, 2750, 2950]


def main():
    root = lobby.QA / unpause.TRAIN
    raw = lobby.bounded_bytes(root / 'receipt.json', 128 << 10)
    save = json.loads(raw)['academy_area_registry']['save']
    lobby.require(save['same_ordered_party'] and save['final_native_authentication_verified'],
                  'The train run did not leave an authenticated same-party Academy save')
    _, _, library = lobby.control()
    with unpause.selection():
        exe, host = lobby.lobby_executable(library)
    assets, _ = lobby.clerk_roster(with_driver=False)
    runner = lobby.station.runner(exe, host, {}, label=RUN, route_input=INPUT, runtime_flags=unpause.flags('cold'))
    mount = partial(lobby.mount_updated_lobby, label=RUN, overlay=assets)
    original_load = lobby.station.load_control

    def load_control(plan):
        control, *rest = original_load(plan)
        lobby.require(control.get('input') == INPUT and control.get('capture_frames') == CAPTURES,
                      'Expected the receptionist talk plan')
        return (dict(control, input='900:A:10', capture_frames=[2180, 2850]), *rest)

    error = None
    try:
        with (patch.multiple(lobby.station, RUN=unpause.TRAIN, CONTINUE=RUN, ARRIVAL_SHA=sha256(raw).hexdigest(),
                             ARRIVAL_SAVE=save['final_private_main_sha256']),
              patch.object(lobby.station.submit.qa, 'main', runner),
              patch.object(lobby.registry, 'FILE', lobby.LAYER / lobby.registry.PATH),
              patch.object(lobby.registry, 'mount', mount),
              patch.object(lobby.station, 'load_control', load_control)):
            lobby.station.continue_arrival()
    except ValueError as failure:
        error = str(failure)
    print(json.dumps({'talk_post_check': error}), flush=True)


if __name__ == '__main__':
    main()
