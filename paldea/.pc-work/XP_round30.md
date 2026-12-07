# XP round 30: the game thread's "17 ms", 60 Hz assumptions, depth-only draw cost (inference marked)

## 1. What the presenting thread's frame is made of (existing LARECOMP_LOG_PACE lines, mh-75)
Medians of the "[pace]" lines (ms a frame; pace.c, the thread that presents):
| Run | period | kernel waits (blocked) | "busy" | its CPU | render-queue wait | GPU wait | render thread CPU |
|---|---|---|---|---|---|---|---|
| 121p stock Lumiose walk | 18.1 | 13.5 | 5.0 | 3.0 | 0.0 | 0.0 | 10.3 |
| 121q teaser, mid (at 60) | 16.7 | 0.2 | 16.5 | 1.6 | 0.0 | 0.0 | 4.6 |
| 121q teaser, late (below 60) | 19.5 | 0.4 | 19.1 | 3.3 | 10.0 | 4.6 | 11.5 |
| 122p / 122q (stock / teaser, giant-o1) | 16.9 / 16.7 | 1.1 / 0.2 | 16.0 / 16.5 | 2.8 / 2.3 | 0 | 0.1 / 0.0 | 10.4 / 7.9 |
- The thread's own CPU is 1.4-3.3 ms a frame. The rest of "busy" is waiting that the pacer does not count as waiting:
  - **At 60: objects.c present_pace() sleeps to a fixed 16.67 ms grid (plat_sleep_until_ns), and that sleep is never
    added to g_blocked_ns.** A thread with 2 ms of work reads as 16.5 ms busy.
  - **Below 60: render-queue wait (rqueue.c, waiting for the render thread's translation, ~10 ms) and GPU / fence wait
    (~4.6 ms).** The pacer deliberately counts both as busy.
- So the "17 ms game thread" is mostly the render thread and the GPU seen from the game side, plus the 60 Hz pacing
  sleep. It is not game work.
- Patch 21: XP_gsplit.patch (log only, LARECOMP_LOG_GSPLIT=1; generator XP_gsplit.py --self-test). Units: objects.c,
  plus pace.c and fs.c as new host-HEAD units.
  - Every 600 frames it logs:
    `[gsplit] period = cpu + kernel waits + pacing sleep + render-queue wait + GPU wait + file reads + unexplained off-CPU`,
    also showing submit and the window slot / acquire / present waits.
- Forecast (FULL court, overlap 0, below 60):
  - render-queue wait is the largest bucket, 6-10 ms;
  - then GPU wait 3-5 ms;
  - cpu 2-4 ms;
  - pacing sleep ~0;
  - file reads < 0.3 ms;
  - unexplained < 1.5 ms.
- Falsified if cpu >= 8 ms (the game's own work is the limit), or if unexplained >= 4 ms (lock contention or preemption
  hides there).
- Caveat: the presenting thread may not be the game's logic thread. Other guest threads matter only through kernel
  waits, which the line shows.

## 60 Hz assumptions vs the plan (fixed 120 Hz simulation, FIFO, 144 Hz G-Sync)
1. vi.c: the emulated vsync is a fixed 16,666,667 ns timer. XW_hfr_stage0 moves it to 1/120 under LARECOMP_HFR=120: covered.
2. objects.c present_pace: a fixed 60 Hz sleep grid. XW_present: under HFR the vsync paces and a present waits only if it
   is the second in one vsync: covered under HFR. Off HFR it still sleeps at 60.
3. **The present_pace sleep is counted as busy by pace.c.** That is the same mistake device.c's comment describes for FIFO
   waits (issue #44: every frame looked 16.6 ms and the game dropped to its 30 fps mode).
   - At 60 the thread reads 16.5 ms busy, over pace.c's 16.2 ms "over" line. Its "clear" rule (< 11 ms average) can then
     never be met once a hold starts.
   - One-line fix (not written: it changes behaviour): add the sleep to g_blocked_ns in present_pace.
4. **pace.c is not touched by any XW unit.** Its 30 fps hold logic is all 60 Hz numbers (16.2 ms "over", PACE_GPU_MS 15,
   PACE_SLOW_NS 20 ms, "two vsyncs" cadence).
   - Under HFR=120 a hold would put the game into its 30 fps mode, i.e. 60 Hz presents (inf.).
   - The plan needs pace.c off under HFR (LARECOMP_PACE=0) or its thresholds scaled by the HFR period. XW should own this.
5. output_scale.c Dynamic: its hold logic uses 1000/60 (round 28), and its budget is multiplied by the game's present
   interval.
- FIFO on a 144 Hz VRR display at 120 fps does not block on the display (inf.). Acquire / present waits are already
  counted as blocked (device.c WAITING).

## 3. What a depth-only draw costs (host code + 91fx / 91fy logs)
- Not per-draw pass breaks: 106 passes a frame for 2,515 (FULL) / 1,054 (PARTIAL) draws.
- Not per-draw feedback copies: fbcopy is 3 a frame in both.
- Not the Intel placeholder colour target: that is Intel only.
- The pipeline difference: depth-only draws get the depth-clamp variant, a key bit, memoised like any other.
- What grows per extra draw: about 5 KB uploaded (upload 3.1 -> 10.7 MB a frame: uniform / instance copies into the
  ring) and ~2.7 us of render-thread work (sets + vtx).
- The GPU time per draw (8-9 us in the court, 69 us in stock Lumiose) is then what each draw renders, not a fixed host
  overhead. The host does not log the depth target of a depth-only pass ([gpuprof] prints "color 0x0").
- **The one log line:** in the [gpuprof] pass label (exec.c ~1976), for passes without colour, print the depth image's
  WxH, samples, layers and whether it is render-scaled, plus the pass's total instances.
  - Hypothesis it tests: a square shadow map treated as screen-sized, so drawn at 1.5x (2.25x the pixels), or a layered
    cascade array where every draw covers all layers.
  - If it shows 1024x1024, 1 sample, not scaled: the cost is instance count / PCIe instance fetch. Patch 8 and
    census 20 handle that.
