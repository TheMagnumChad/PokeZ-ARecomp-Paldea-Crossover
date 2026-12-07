# OW: p1_wrlv collider window 19,228 > 18,000 (2026-12-02, static)

1. **The 18,000 limit is empirical, not an engine cap.** p1_reg1 (17,965 colliders) loads, walks and saves; monolithic p1_wrld (79,957) was still loading at the runner deadline. Nothing between those is measured. Above 18,000 is untested, so a stall at (3650,-3150) is possible but unproven. W4V_layers.LIMIT only warns; the W4 region stager refuses regions over it.
2. **Cause: the s band, not duplicates.** The current w4c layer was restaged by the hyc-st-01/01b slot (and w4p2-col-st) with `W4C_COL_BANDS=s,m,l,xl,xxl` (all 100 tiles col_bands=s..xxl). Production specs (W21_steps, MQ, gr-st) use `m,l,xl,xxl`. Stale stage: 18,483 W4C blocks; new: 24,461 (+5,978 small-rock blocks; biggest 07_06 +380, 08_06 +328, 07_05 +301). OW_window.py reproduces both stage reports exactly: 19,228 (new) vs 17,506 (m,l,xl,xxl) at (3650,-3150).
3. **Fix: tapered s band.** New knob `W4C_S_DROP_TILES` (additive, default no-op) in W4C_ground_models.py. OW_window.py --taper 17900 drops s only on 06_05,06_06,07_05,07_06,08_06: window 17,774 (< 17,965 proven), 4,524 of 5,978 s-blocks kept. Fallback if wanted: `W4C_COL_BANDS=m,l,xl,xxl` (17,506). Only those 5 tiles rebuild (cache key = col_bands); the rest is hard-linked from the current layer.
   - Fresh root `private/ow01` exists (181 junctions; p1_wrld real folder, all w4v layers except w4c are junctions; w4c seeded by hard links). w4-staging/p1_wrlv is untouched.
   - Run: slot spec `OW_ow-w4c-st-spec.json` (OW_run.py: build, prune, compose, verify), env has FS_STAGE_ROOT=ow01.
4. **Proof spec:** `OW_ow-wlv-a01-spec.json` (label ow-wlv-3650-a01) starts at the worst window on ow01/p1_wrlv. Unverified live; spec lints only after the slot job.

### PH audit: release values and scope (2026-12-02)

The operational setting inventory is in `D:/Games/Paldea/temp/ph-bands.tsv`. Production W21 uses `W4C_COL_BANDS=m,l,xl,xxl`: `w4t-terrain` rebuilds the W4C layer with that environment, and `w4town-towns` composes `w4c` into the `p1_wrlv/overlay` subsequently consumed by W21's world/install path. The separate `w4c-ground` step creates only the source index; it is not itself mounted. `W4V_DETAIL_COL=none`, `W4V_WATER_LOD=resident`, and `W4V_CLOD_LEVEL=streamed` agree across the production staging/composition steps.

The hyc-st-01/01b and W4P2 collision-option specs/build recipe now retain the s-band experiment only with `W4C_S_DROP_TILES=06_05,06_06,07_05,07_06,08_06`, matching OW's tapered variant. OW's 17,774 figure is a controlled static calculation; no live gameplay result is implied. Historical notes and completed stages are retained as records, but W21's mounted release output follows the production m,l,xl,xxl value.
