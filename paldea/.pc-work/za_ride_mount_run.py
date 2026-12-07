"""Test-window runner for the W8 riding requests (CLAUDE-W8-HANDOFF.md), lead thread.

Runs the Lumiose part of the private train route (the station start, before boarding) with the W8 ride-mount host
(`za_ride_mount.py build`, BUILD ride-mount-01), hidden, muted, private save copy, internal scripted input only.
Variants:
  w82   T-W8-2: LARECOMP_QA_RIDE=1, LARECOMP_QA_RIDE_BUTTON=plus; stick forward 3 s, PLUS, 3 s, PLUS, 3 s.
  w81a  T-W8-1 with the za-ride-kinesis data layer: still 2 s, stick forward 4 s, release, B.
  w81b  T-W8-1 without the layer (same input).
  w83   T-W8-3: violet-ride-b asset layer mounted, boot and stand (reads are logged by the route's trace).
The Academy post-check fails by design (no boarding); the result is the log lines and frames."""

import json
import sys
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import za_station_boarding_return as lobby
import za_ride_mount_build02 as build02
import za_ride_mount as ride
ride.BUILD, ride.OUT = build02.BUILD, build02.OUT

STAGE = lobby.PRIVATE / 'riding/stage'
VARIANTS = {
    'w82': ('w8-ride-3', '900:A:10,2950:STICK_UP:180,3140:PLUS:10,3170:STICK_UP:180,3360:PLUS:10,3390:STICK_UP:180',
            [2940, 3130, 3350, 3570], {'LARECOMP_QA_RIDE': '1', 'LARECOMP_QA_RIDE_BUTTON': 'plus'}, None, 3650),
    'w81a': ('w8-kin-a3', '900:A:10,3070:STICK_UP:240,3320:B:10', [2950, 3070, 3190, 3310, 3400], {}, 'za-ride-kinesis', 3500),
    'w81b': ('w8-kin-b3', '900:A:10,3070:STICK_UP:240,3320:B:10', [2950, 3070, 3190, 3310, 3400], {}, None, 3500),
    'w83': ('w8-asset2', '900:A:10', [2950, 3200], {}, 'violet-ride-b', 3300),
}
# T-W8-4 (supersedes T-W8-2/3): stick 3 s, PLUS, wait 4 s, stick 3 s, LSTICK+stick 3 s (dash), B, A, PLUS, stick 3 s
W84_INPUT = ('900:A:10,2950:STICK_UP:180,3140:PLUS:10,3380:STICK_UP:180,3570:LSTICK:180,3570:STICK_UP:180,'
             '3760:B:10,3790:A:10,3820:PLUS:10,3850:STICK_UP:180')
W84_FRAMES = list(range(2950, 4090, 60))
W84_RIDE = {'LARECOMP_QA_RIDE': '1', 'LARECOMP_QA_RIDE_BUTTON': 'plus'}
VARIANTS.update({
    'w84r1': ('w8-r4-r1a', W84_INPUT, W84_FRAMES, W84_RIDE, ('violet-ride-b', 'za-player-ride-b-hidden'), 4100),
    'w84r2': ('w8-r4-r2a', W84_INPUT, W84_FRAMES, W84_RIDE | {'LARECOMP_QA_RIDE_GLIDE_VALUE': '1'},
              ('violet-ride-b', 'za-player-ride-b-y-1.04-hidden'), 4100),
    'w84r3': ('w8-r4-r3a', W84_INPUT, W84_FRAMES, W84_RIDE | {'LARECOMP_QA_RIDE_MODES': 'dash'},
              ('violet-ride-b', 'za-player-ride-b'), 4100),
})


def layer_files(name):
    root = STAGE / name / 'romfs'
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob('*') if path.is_file()}


def main(variant):
    run, inputs, frames, extra, layer, stop = VARIANTS[variant]
    if variant.startswith('w81'):      # T-W8-1 is data-only: use the verified lobby host clerk-unpause-05
        import za_station_clerk_unpause_taxi as taxi
        host_out, host_kind = taxi.OUT, taxi.BUILD
    else:
        host_out, host_kind = ride.OUT, ride.BUILD
    exe = host_out / 'lasrecomp.exe'
    receipt = json.loads((host_out / 'receipt.json').read_text())
    if receipt.get('kind') != host_kind:
        raise ValueError('Expected the released private host')
    values = lobby.lobby_flags() | extra
    original_control, original_roster = lobby.control, lobby.clerk_roster

    def control(label=lobby.RUN):
        plan, seed, library = original_control(label)
        plan.update(input=inputs, stop_frame=stop, capture_frames=frames,
                    function_profile={'frames': [2000, stop - 50], 'entries': plan['function_profile']['entries']})
        return plan, seed, library

    def roster(*, with_driver=True):
        assets, needed = original_roster(with_driver=with_driver)
        layers = (layer,) if isinstance(layer, str) else (layer or ())
        for name in layers:
            assets = assets | layer_files(name)
        return assets, needed

    error = None
    with (patch.multiple(lobby, CLERK=run, control=control, INPUT=inputs, clerk_roster=roster,
                         lobby_executable=lambda library: (exe, sha256(exe.read_bytes()).hexdigest())),
          patch.object(lobby, 'lobby_flags', lambda: values)):
        try:
            lobby.run(clerk_label=run)
        except (ValueError, KeyError) as failure:
            error = f'{type(failure).__name__}: {failure}'
    log = lobby.bounded_bytes(lobby.QA / run / 'game.log', 16 << 20).decode('utf-8', errors='replace')
    print(json.dumps({'variant': variant, 'post_check_error_expected': error, 'layer': layer,
                      'ride_lines': [line for line in log.splitlines() if line.startswith('[qa-ride]')][:80],
                      'crash_lines': [line for line in log.splitlines() if 'crash' in line.lower() or 'fatal' in line.lower()][:20]}),
          flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
