# XP round 32: HFR run set on mh-79, teaser-battle HFR risks, heavy-class forcing

## Swap list (lead runs the HFR arm INSTEAD of the capped arm where they answer the same question)
| Capped (queued) | HFR twin | Same question? |
|---|---|---|
| 92xbq (mh-79 defaults) | 92xbh | yes for "how fast is mh-79". Keep 92xbq only if a 60-capped regression check of the new base is wanted |
| 92xo (control, switches off) | 92xoh | yes: switch value at an uncapped rate |
| 92xcq / 92xdq (single-switch A/B) | none written | no: they judge correctness (planes, sets reuse), not fps. Keep capped |
| 92xr (1440 lines) | 92xrh | 92xr gives GPU/render-thread ms below the cap; 92xrh gives fps. Run 92xrh; keep 92xr only if the HFR teaser shows gameplay faults. Both need LARECOMP_SCALE (request-vq-keys-2.md) |
92xbh/92xoh/92xrh are clones of 92xbq (base snap-b96d4acd4a): LARECOMP_HFR=120, INPUT_KEY=ticks, FPS_INTERVAL=1, LOG_HITCH_MS=25,
LOG_PACE=1, wall 2400 s, VH_PROFILE dropped (a present-frame window: at 120 it lands before the battle). No HFR_FALLBACK:
mh-79 doesn't have the fallback (XW_present is mh-80). Add HFR_FALLBACK=0 to the mh-80+ twins.

## Teaser battle at 120: what would be gameplay, not rendering (XW_hfr_stage1.md list; none run yet: vhn-120t never ran)
- Ladder #309 / roll lock #237: not on the teaser route (no ladder, no roll). Not expected.
- UI banners #179 (most likely): "ADVANTAGE / Now's your chance!" stays, or the Victory banner is cut. Shows as the same banner
  in captures at ticks where 92xbq has none (or no banner where it has one). The battle continues underneath.
- Battle hits #222: at 120 a dash moves half as far per check, so hits are more reliable. The risk is hit windows counted in
  frames (2x short). Shows as a vh-battle-lines move with no HP drop / no faint line, and the battle not won by the stop tick.
- Scripted input: the recorded preset is keyed by ticks here, but its .pace replay is bypassed under HFR (rt_za_frame_dt
  returns before the replay). A press that lands on a different menu state shows as a wrong move / menu left open in the
  captures, with the log's input lines on the same ticks as 92xbq.
- Camera #224: smoothing is off under HFR, so framing differs from 92xbq at equal ticks. Not a fault.
- Tools: frame-numbered logs (vh-battle-lines "fNNNN", "[vk] t= frame", fnprof windows) see ~2x frames. Map them with the
  "[hfr] ... tick T at clock frame F" lines before comparing.
- Rendering faults look different: planes, T-poses, missing meshes, flicker in captures whose UI/battle state matches 92xbq.
Rule: compare 92xbh with 92xbq at EQUAL TICKS. A difference in UI or battle state is gameplay HFR. A difference in surfaces with
the same state is rendering.

## Forcing the heavy class (FULL)
Mechanics (loading-class.md): FULL = the whole-tile collision of 04_01/05_01, which arrives as a bulk burst at the end of the travel
arrival freeze. That is a race, and the site (10:00) start loads from a save at the court, so it never issues the whole-tile
request (light every time so far).
- Spec level, cheapest: don't use site starts for fps. Use the travel start, which reaches FULL about half the time, and score only
  court0401 == 895. Next cheapest: from a site start, script one fast travel to the court's own fly point. That re-runs the
  arrival load and its race (inf: same odds as travel starts), at the cost of about 30 s of ticks. There is no pure spec setting
  that makes PARTIAL impossible.
- Host switch, second: find the caller of the whole-tile .trcol request. A census on a FULL travel run: LOG_READS gives the
  .trcol read time, and FNPROF_X0 on the reader at that time gives the caller chain. Then add a host switch
  LARECOMP_FORCE_TILE_COLLISION=1 that calls it once after any arrival, including the save load. Both classes then become FULL,
  and light becomes impossible. Cost: one census run plus a host module (mh-83 gameplay side).
- Until then: every site-start number is light class. Label it so, and don't compare it with FULL travel numbers.
