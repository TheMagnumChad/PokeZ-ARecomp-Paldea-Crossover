# VX R19: promotion path after mh-75 (planes fix on by default)

## 0. mh-75
`git -c protocol.allow=never apply .pc-work/MH_mh75_build.patch` (real diff, `git apply --check` OK), then the chain in
D:/Games/Paldea/temp/vx-ready-specs.txt (zc4-build, mh-p-75, mh-c-75, mh-lp-75, mh-lc-75, zc4-boot).

## (a) test host za-mh-69 -> za-mh-75
Evidence WD's host_check demands: exactly one passed boot gate (vp-boot.json) + one passed replay gate, both with
"[VP] test host za-mh-75" in child.log, and the replay's recorded switches == WD baseline {LARECOMP_QA_BC_WRLD=1}
plus --switches (none here). So the replay must NOT set LARECOMP_CBUF_AT_SUBMIT (the fix is the default now) or any
diagnostic (GPU_OVERLAP, WH_HEAP_TRACE, LOG_*):
1. boot gate: zc4-boot (the chain's VP boot on za-mh-75).
2. replay gate: VQ re-runs the 83a/83b Nemona scenario on za-mh-75 with no extra switches (label e.g. vhn-84a) and
   writes vq-verified.json (passed, test_host za-mh-75, base = its vh-mount overlay).
3. `python -B .pc-work/WD_promote.py --host za-mh-75 --evidence zc4-boot,vhn-84a`   (dry), then add `--execute`.
   `--rollback` undoes it. This changes VX_manifest test_host + the manual-play host; specs that set VP_TEST_HOST
   themselves keep theirs (list below).

## (b) memory lift (VX_wh_memory.py)
Preset: **plus2g** (app 5333 MB; heaps +512/+512/+768/+256): the only preset proven in game (vhn-73t4, vhn-82f).
Those two runs cannot be WD evidence: they carry diagnostics (LARECOMP_GPU_OVERLAP=0, LARECOMP_WH_HEAP_TRACE=1) and ran
on test host za-mh-69. Order:
1. (a) done (test host za-mh-75; it reads mods/wh-memory/romfs/app_memory_mb.txt since mh-73, the tool checks).
2. Evidence run: the 73t4/82f Nemona all-scenery setup on za-mh-75 with VH_EXTRA wh-overlay.json|plus2g and
   LARECOMP_APP_MEMORY_MB=5333, NO GPU_OVERLAP / WH_HEAP_TRACE; keep LARECOMP_QA_BC_ROYALE=1 if the scenario needs it.
   vq-verified.json layers must include `wh-overlay`.
3. Same sitting: `git -c protocol.allow=never apply .pc-work/VX14_wh_memory_manifest.patch`, then
   `python -B .pc-work/VX_wh_memory.py --preset plus2g --switch LARECOMP_QA_BC_ROYALE=1 --promote <run>`   (dry), then
   append `--execute --lead-review <ref> --user-review not-required`. (Drop `--switch ...` if the run did not set it.)
**fit800 with one more run:** the identical clean run with wh-overlay.json|fit800 and LARECOMP_APP_MEMORY_MB=4085. If it
passes, promote `--preset fit800` instead (800 MB less RAM; fits more machines). The player install's WH auto tier
still picks per machine either way.

## (c) what pins mh-69 (re-point when re-queued)
- 39 specs set VP_TEST_HOST=za-mh-69 themselves (list: D:/Games/Paldea/temp/vx/r19-mh69-specs.txt; 28 are past VH
  Nemona runs, 4 xg-*, 5 xb-*, vx11-up05-m02, vb-*): new copies set VP_TEST_HOST=za-mh-75.
- Runners: VX19_host75.patch (real diffs, `git apply --check` OK, NOT applied): XB_replay.py and XB_replay_round2.py
  accept za-mh-75; XD_klawf.py JOB/BUILD_RUN -> mh-75/zc4-build; XG_shared.py host za-mh-75, fresh labels xg-*-vx75,
  host proved by its build run exactly as XD_klawf does (no wrapper needed).
- WJ_run.py: no change; its plans take `host_job: mh-75`, `build_run: zc4-build`.
- WD_selfcheck.py: mh-69 appears only in its test fixture; no change.
- MH-module routes through MH_module_run.host_pin: VX_host_alias.py now knows mh-73/74/75 (zc1/zc3/zc4-build).

## (d) vx13-bis-a/b
Drop them. vx11's symptom (loading screen, romfs reads stop at 73.5 s while streaming dense town models) is the stock
pool load hang; the lift fixes that class. Re-run vx11 instead, AFTER (b): D:/Games/Paldea/temp/vx/vx19-tour-lift-spec.json
(same 19 candidates and daylight captures, za-mh-75; the lift reaches it through the proven wh-memory mod: a candidate
tour cannot carry it earlier, the runner drops LARECOMP_* env and candidates mount at mods/candidates). If it still
hangs, re-queue the bisect on the lifted build.
