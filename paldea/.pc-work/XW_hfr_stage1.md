# XW: high frame rate stage 1 list (static, 2026-12-04). "(inf)" = inference. Lines = mh-74 composed framepace.c.
All five bugs were found BELOW 60 (upstream ZA Recomp issues, quoted in framepace.c); each is listed with where the 60 Hz /
whole-tick assumption lives, how 120 is likely to hit it, a fix and the test that shows it. The [clockget] census from the
stage-0 runs (vhn-120w / vhn-120t) names the callers; the game symbols below are the ones the host notes already give.

## #309 ladder (stuck at the top)
- Where: channel 0 (the player's) - "a climb's end is caught when channel 0's time lands on whole ticks" (framepace.c:440);
  the store is the clock set function f_70029f4214 (2.0.2, :432), the reader is unknown (a ch 0 caller in the census).
- At 120: durations alternate 8,333,333 / 8,333,334 ns, every second frame lands on a whole tick exactly (inf: likely fine).
- Fix if it sticks: find the ch 0 reader comparing to a tick multiple (census lr) and patch its compare to "crossed", or a
  channel-0 tick gate (store 0 and one whole tick on alternate frames: correct ends, player state at 60 Hz). 1-2 weeks.
- Test: a ladder in stock Lumiose (none found in any spec yet; the lead/VQ picks one), climb + step off at 60 and 120,
  captures at the top and two seconds later.

## #179 UI banners / timelines
- Where: UI timelines read channel 1 and the frame MODE; given two ticks while the game believed it was in its 60 mode,
  "ADVANTAGE / Now's your chance!" stayed and the Victory banner cut off (framepace.c:524-525; channel 1 by bisect).
- At 120: 60 mode with half-tick durations, a combination the game never produced (inf: banners run at 2x if a timeline
  counts frames, stall if it waits for a whole-tick step).
- Fix: census the ch 1 callers active during a banner (CLOCK_GET_LOG with a profile window), classify frame-counted vs
  duration; patch frame-counted ones to step on whole ticks only (tick gate per caller). 1-3 weeks.
- Test: vhn-120t vs a teaser at 60 on mh-78: tick of challenge / send-out / Victory banner appearance and fade in captures
  and vh-battle-lines; banners must start and end on the same ticks.

## #188 / #237 roll lock (stuck after a roll)
- Where: channel 0 step changing between one and two ticks every frame or two (framepace.c:417-444, frame_step modes 5-7);
  the roll ends by its animation on channel 0 (:222 roll over changing ground height).
- At 120: the step never changes (constant half tick), the trigger is gone (inf). Residual risk = the same whole-tick
  landing as #309 for the roll's end.
- Fix if it sticks: as #309 (same channel). Days, if at all.
- Test: vhn-120w: three rolls (ticks 2900-3020) then a 300-tick walk back; stuck = the walk-back captures (3350-3650)
  show no movement versus vhn-120c.

## #222 battle hits (dash passing through)
- Where: "a battle move's hit is checked once a frame, and a dash moved further than that passed through its target"
  (framepace.c:192, why max step is one extra tick).
- At 120: half the travel per check, so more reliable, not less (inf). Risk is the reverse: hit windows counted in frames
  (2x short). Fix: none expected; if hits drop, census the battle ch 1 callers.
- Test: vhn-120t move hits (Leafage HP drop / faint line in vh-battle-lines, same ticks as at 60).

## Also on the list
- #224 camera: cam_record smoothing is off under HFR (the camera gets half ticks directly); check turn speed at 120.
- #187/#270 distant animation policies run per frame: twice as often at 120 (inf: CPU cost, not speed).
- Day clock, play time, effects/particles: unknown source; stage-0 census + captures at equal ticks.
- Present path (XW_present.md): FIFO default, one pacing source, timer precision.
Order: run stage 0 (vhn-120w/c/t) -> census classification -> #179 (most likely to show) -> #309/#237 with a ladder route
-> 60 fallback. Effort as in XW_hfr.md stage 1 (4-10 weeks), most of it in the census-driven caller fixes.
