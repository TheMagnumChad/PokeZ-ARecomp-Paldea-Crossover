# DZ - Glaseado Snow Slope Run

Claimed DZ for static source inspection, generation, fixtures and gated native spec. Claude holds the native window.
Located the player's test-course scene, its separate start and goal, 17 numbered flags and the event staffer. The course is distinct from the hard and very-hard layouts. W25's existing Grusha gate uses KOORI, so the course must also satisfy that gate. Ground placement lives in W4_streamed_world.ground_point and calls W4_area_import.height_at.
SV course table row 1001 confirms a 90-second clear target, five-second missed-flag penalty, and five-minute timeup. Stock Z-A has a dedicated athletic trigger table: 108 starts with an active flag, kind 5 handles the goal with 109, kind 71 clears the flag on timeout, 72 is a remaining-time notice and 84 is ready. Ev_sys_parkour is a separate reward event, not the timer.
Located the automatic athletic goal in the global field-system placement registry. Its three rows bind objtmp_pos_box, area/condition and an XYZ/rotation/size transform. The proposed pos_power_on donor instead requires interaction. The sibling layer will clone the athletic goal and keep the sealed production-field stage intact.
Built the stock sibling stage on D: and read back 139 files. The decoded-trigger fixture passed ordered gates, shortcut rejection, timeout, give-up, retry, and both permanent flags. The visual layer reads SV red/blue poles, start/finish arches and their asset dependencies. Existing W25 fixtures and the native control are next.
Added SV's 17 wide penalty lines, including the rotated eleventh line, and read each collision width from the source scene. The stock timer's kind-72 notices are seconds remaining. A missed pair adds five seconds and a finish exactly at the adjusted limit fails. Fixtures cover 89+0, 84+5 and 80+10. The final sibling release is dz-glaseado-v3; v1/v2 were kept as private intermediate stages.

## Lead handoff

Use `W25_glaseado.py --stock --doubles skip --w12 03b` or `--compass --doubles singles --w12 03b` with the selected SV source. Each profile rebuilds and checks its private stage at `D:/Games/Paldea/pc-agent-20261114/private/w25/r/production-dz-glaseado-v3/<profile>`. Existing stages are compared on rerun. Both final profiles contain 139 files. The 16 W25 fixture runs, including both DZ profiles, passed. The generator also checks both box registries, messages in ten languages, ordered crossings, repeat contacts, penalties, early finish, expiry, give-up, retry and permanent pass flags.

The instructor uses the SV staffer position and a Z-A NPC appearance with W6C/DP map talk and speech registration. Accepting places the runner at the SV start. Kind 84 handles readiness, kind 5 handles contact, kind 72 records the remaining-time thresholds, and kind 71 handles timeout. Command 109 ends a completed run. The successful branch writes both `CROSSOVER_SV_GYMTEST_GLASEADO_PASSED` and W25's `CROSSOVER_SV_GYMTEST_KOORI_PASSED` for Grusha. His badge requirements remain in effect.

`DZ_glaseado-run-a03-spec.json` passed `BF_spec_lint.py`; the private control passed `W25_run.py --dry-check`. It targets 16 captures, stops at frame 12,607, uses a 3,600-second timeout and checks the authenticated private save. Hold for confirmed trainer battles and the W4Town stage. The W4Town manifest was absent at handoff. The native replay, timer notification cadence, visual alignment and open-loop heading/speed still require the lead's test window.


## W6F -tf6 rebuild (2026-11-30)

`W25_glaseado.py` takes `--tf6`. It builds on W25 `production-field-tf6` and stages `r/production-dz-glaseado-v3-tf6/{stock,compass}` (137 files each; the p1_wrld container now comes from the W6T base). The replay label is `dz-glaseado-run-a03-tf6`. Fix 4: in `-tf6` the mid-race give-up is a third branch of the instructor's map_t2 talk row, no longer a kind-1 row in the athletic table, and the fixture now covers giving up by talking. The tf4 v3 output is byte-identical; a rerun compares equal.

`W6F_check` passes on both -tf6 profiles. The tf4 v3 stage fails, as expected: Fix 4 talk row and unsorted trdata. `W6F_check._stock` now falls back to the stock archive for tables outside W6C's extracted set. Before that, the stock `npc_sub113_001` row was a false positive. The self-test still passes.

Held specs: `DZ_glaseado-run-a03-tf6-spec.json`, then `DZ_dz-glaseado-run-a03-tf6-sv-spec.json`. The -sv spec runs on W24 delta `w25-production-dz-glaseado-v3-tf6-stock-sv`: 316 NPCs converted, while the DZ instructor stays its Z-A model. Both lint OK and are listed in `held-after-yng1-a09b.txt`. They replace `DZ_glaseado-run-a03-spec.json`.
