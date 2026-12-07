"""W1 child (2026-11-30): d9 = d8's run (clerk-unpause-16, fresh Continue, Driver talk) with the taxi bank in a LIVE
lobby scene object.
Why d8's bubble stayed blank (static, cl-drv-d8 logs + W1_taxi_bank_scene.py d9 notes): the lobby scene's 36
"TextResource" objects are orphaned bytes. The live root vector (0x5413c) holds 22 Paldea objects and no text
component, so d8's edited orphan was never instantiated: after p1_acad_0.trscn is built (18065 ms) no script bank
is read at all, while after t1_0.trscn (cl-drv-tw, 18106-18110 ms) every bank of its TextResource is read, taxi
included. d9 appends t1_0's own TextResource (child list cut to the byte-identical taxi pe_TextComponent) as a 23rd
live root object (W1_taxi_bank_scene.mount_with_taxi_root; self-test: 4 lobby bytes changed + appended block).
Same save, mounts, route, inputs and frames as d8; only the run label and the lobby patch change.
Expected log: "[w1-taxi-root] lobby scene + live taxi TextResource 698008 16c0fd2283f1" (runner stdout) and
"[qa-taxi-scope] read text ... holds edited" near the p1_acad scene read (~f968), NOT at the talk (d8 f2525); in
romfs-reads.log ik_message/dat/English/script/taxi.dat right after p1_acad_0.trscn.
Pass: bubble "Need a ride?" visible over the Driver before A 2480 (d8: blank at 2380/2440/2460), then the prompt
"[name]? Are you ready to go to the train station?" and the Yes/No-only menu (~f2780). No choice, no Save.
Plan file: unified-za-cl-drv-d9.json (the Continue harness loads the plan by label; write it with "plan").
usage: W1_d9.py [plan]"""
import json
import sys
from unittest.mock import patch

import za_station_clerk_unpause_scope9 as scope9
import za_station_driver_talk_d7 as d7
import W1_taxi_bank_scene as bank
import W1_d8 as d8

assert scope9.BUILD == 'clerk-unpause-16'
RUN = 'cl-drv-d9'
CAPTURES = d8.CAPTURES
STOP = d8.STOP
assert len(CAPTURES) <= 18 and 30 <= STOP <= 17200 and max(CAPTURES) < STOP
EXPECTED = dict(d7.EXPECTED, label=RUN)


def selection():
    return patch.multiple(d7, RUN=RUN, CAPTURES=CAPTURES, STOP=STOP, EXPECTED=EXPECTED, scope8=scope9)


def main():
    original_flags = d7.unpause.flags
    with (selection(), patch.object(d7.unpause, 'flags', lambda mode: original_flags(mode) | {scope9.TRIP_FLAG: '1'}),
          patch.object(d7.lobby, 'mount_updated_lobby', bank.mount_with_taxi_root(d7.lobby.mount_updated_lobby))):
        try:
            d7.main()
        finally:
            log_path = d7.lobby.QA / RUN / 'game.log'
            if log_path.exists():
                log = d7.lobby.bounded_bytes(log_path, 16 << 20).decode('utf-8', errors='replace')
                keep = ('[w1-first-trip]', '[qa-taxi-scope] read text', '[qa-taxi-scope] text bank not read',
                        '[qa-taxi-scope] region', '[qa-taxi-trace] text')
                print(json.dumps({'variant': 'd9', 'w1_lines': [l for l in log.splitlines() if l.startswith(keep)][:40]}),
                      flush=True)
            reads = d7.lobby.QA / RUN / 'romfs-reads.log'
            if reads.exists():
                text = d7.lobby.bounded_bytes(reads, 16 << 20).decode('utf-8', errors='replace')
                rows = [l for l in text.splitlines() if 'p1_acad_0.trscn' in l or 'script/taxi.dat' in l]
                print(json.dumps({'variant': 'd9', 'scene_and_taxi_reads': rows[:8]}), flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['plan']:
        with selection():
            d7.write_plan()
    else:
        main()
