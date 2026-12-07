# XF: Treasure Hunt gate bound to SV's real opening end (static, 2026-12-03)

## Truth (read-only, Violet 4.0.0 dumps `D:/Games/Paldea/temp/si/ev-common_0235|0300.txt`)
- The decoded opening's last event is `common_0300` (outdoor, after the 0290 assembly/d060). Its completion method (dyn:0.3506) sets
  `FSYS_XMENU_POKEPICNIC` and `FSYS_UI_SCHOOLMAP_COMMON_0300`, then grants the first picnic items. `common_0235` clears the latter, no other
  decoded event sets it, so it is a clean "opening finished" bit. Both names are in the registered 1,892-row W7 table (no new rows).
- **Correction:** `FEVT_TAKARA_CHANGE_TUTORIAL_CLEAR` (named in W7_*bridge/arrival notes and CE_transitions.py rows common_0300/0310) is the Tera
  chef's "first finished change" flag (KP/KK), not the ceremony. CE's two gate rows should use `CROSSOVER_TREASURE_HUNT_OPEN` instead (not edited here).
- **Correction 2:** nothing in the repo reads `CROSSOVER_TREASURE_HUNT_OPEN`; AK only writes it. The Driver offer is currently ungated.

## Overlay (data) — `private/xf-treasure-gate-01/` (`XF_gate.py build`)
`gate.json` = the rule: gate := `FSYS_UI_SCHOOLMAP_COMMON_0300` true, evaluated at every Paldea settle; W7S step tail for the 0300 event
(`set_flag FSYS_XMENU_POKEPICNIC`, `set_flag FSYS_UI_SCHOOLMAP_COMMON_0300`; the gate itself is host-derived, never a step).

## Merge block (host code needed: AK's arrival rule must change) — label to be assigned by lead
1. `AK_W7_arrival.py`: append `'FSYS_UI_SCHOOLMAP_COMMON_0300'` to `FLAGS` (10th key; `W7S_beat1.py` reads `ak.FLAGS`). AK's FIRST_WRITES/spec
   log expectations for `TREASURE` at `p1_acad` stop applying (AK spec 01 will not match; expected).
2. Source: `private/xf-treasure-gate-01/AK_W7_arrival_xf.c` (4 anchored splices, diff beside it): new enum slot `W7_END0300`; the `p1_acad`
   rule removed; `mask |= TREASURE` when the end flag reads true in a Paldea settle; QA-only `LARECOMP_XF_SET_0300=1` writes the end flag
   through the same native setter (`[xf-gate] qa wrote ...`).
3. **Driver side (not written, needs a probe):** the offer must close while the gate flag is false. Candidates: (a) `qa_scope_region_switch(1)`
   edits stay off until the gate reads true and the Driver talk shows a closed line; (b) W7S beat-1's talker rename occupies the Driver slot
   until open. I did not pick one: it needs the live Driver/taxi flow (scope9, `qa_taxi_write`). The `after` spec only passes with it.

## Specs (`D:/Games/Paldea/temp/xf-specs.txt`; lint OK, plans written; need the merged host)
`XF_xf-gate-before-spec.json`, `XF_xf-gate-after-spec.json` via `XF_trip.py before|after` (SX/W1 d9 Driver talk route, fresh Continue).
