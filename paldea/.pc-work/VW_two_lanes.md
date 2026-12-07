# VW: two native QA lanes (opt-in, LEAD_LANES=2; user-approved 2026-12-02)
`VW_lanes.py` + hooks in lead_slot_runner / claude_lead_slot quiet() / claude_lead_queue; off unless `LEAD_LANES=2`. Self-check: `VW_lanes.py --check`.

## How it works
- Shared Lumiose lock stays ONE ordinary lease. The first of our lanes takes it as today (holder). The other lane may join
  only while that lease is live; the holder marks itself closing, waits for the joiner, then releases. Lumiose sees one
  ordinary lease and still gets the usual gap between our batches. Its lock/hold/storage-hold files are never written by a joiner.
- If Lumiose holds the lock, nothing joins: the lane defers (exit 75) and its queue stops, exactly as today.
- Queue pop: `lead-q2.txt.lock` file lock around read+rewrite; HOLD still stops both lanes and stays at the head.
- competing_work: the other lane's process tree is ignored; any other lasrecomp/compiler still stops the run.
- quiet(): if the lock is held by our other lane, the churn test is skipped (its own game churns the drive).
- native-test-active.json lists every live lane (pid = a live lane); removed only when the last lane exits, so MB_*/VR_prune
  deletion tools keep refusing while either lane runs. Registry: `D:/Games/Paldea/temp/lanes/lane-<pid>.json`.
- Only the holder prunes scratch (completed runs only). Scratch, data root, save, settings, data-home and the private desktop
  name (uuid) are per run already. SR digest cache writes are locked+merged; mh-prepared.json is atomic last-writer-wins
  (a lost entry = cache miss only).
## Exclusive / stage locks
- `"exclusive": true` in a spec, or any command containing `MH_build`: never runs beside the other lane (waits up to 3 h,
  first-waiting exclusive spec gets the next slot, then defers).
- Sealed-stage builders that write a shared stage at mount time are NOT auto-detected: give them `"exclusive": true`, or
  `"stages": ["<stage name>", ...]` so two specs naming the same stage never overlap.

## Start two lanes (after the current single-lane runner has stopped at HOLD)
    PY=C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe
    cd ".pc-work"; export LEAD_LANES=2
    "$PY" -B claude_lead_queue.py D:/Games/Paldea/temp/lead-q2.txt > D:/Games/Paldea/temp/lead-q-lane1.log 2>&1 &
    "$PY" -B claude_lead_queue.py D:/Games/Paldea/temp/lead-q2.txt > D:/Games/Paldea/temp/lead-q-lane2.log 2>&1 &
Both runners MUST have LEAD_LANES=2 (a one-lane runner pops without the lock and treats lane 2's game as competing work).
## Known risks (unverified without a real run)
- Frame timing: LARECOMP_INPUT is keyed to host frames (input.c input_frame), not wall clock, but game logic that uses real
  delta time could still drift under load. Compare a lane-2 rerun of a known-good spec before trusting results.
- Wall caps: run_unified scales `240 + stop//30` s (or LARECOMP_QA_WALL_S) and spec timeout_seconds (<= 3600). Two games
  share 8 cores/GPU; if lanes time out, add spec env `LARECOMP_QA_WALL_S` ~1.5x or fall back.
- Holder can keep the shared lock up to its run + the joiner's run (<= ~2 h) instead of one run.
- Joiner scratch is not in Lumiose 'retain' (own D: scratch). Host mutex is per log path only (Local\LASRecomp.logs.<hash>).
- RAM/VRAM/disk: two worlds may exceed 31 GB on W24 house/world specs; the D:-free RESERVE guard still stops a run.
## Fall back to one lane
Put `HOLD` at the queue head (or create `<label>.stop` in the mailbox for a live run), wait for both runners to print
QUEUE EMPTY OR HOLD, then start one runner without LEAD_LANES. Stale lanes/*.json files of dead pids are ignored.
