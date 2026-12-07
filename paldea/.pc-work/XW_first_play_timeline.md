# XW: the whole first-play wait, fresh install -> in game (static, revised 2026-12-04 r18). M = measured, est = estimate.
Bar (user): <= 10 min hard cap on any supported PC; 4-6 min is a pass. This PC: Ryzen 7 7800X3D 8C/16T, 31 GB.
| # | step | this PC | 8C / 16 GB | source |
|---|---|---|---|---|
| 1 | Paldea install (W21, SV data -> layers) | est 63,965 s = 17.8 h serial, 42,240 s of it in slot steps (W12 Pokemon 14,400) | longer | W21_steps.json est_seconds; NO real timing exists (only fixture receipts) |
| 2 | copy | crossover: exefs only, seconds; launcher.mm route also copies the 6.0 GB romfs, est 10-60 s | same | M size; est time |
| 3a | generator phase 1 (boundaries + scan) | M 101 s serial -> M 30-31 s with XW_gen_jobs.patch (--jobs 12: 31 s; --jobs 4 + --bounds: 30 s) | est 35-45 s | gentest run1.py, identical output |
| 3b | generator emission | UNMEASURED (both measured builds reused generated C); est 1-3 min, compiles start on its first chunks | est 1.5-4 min | - |
| 3c | compile, 4-job CPU | stock M 2,346 s (host-01, 302 objects reused, so fresh est ~2,950); all -O1 M 7,252 s (host-02g) but the same 721 non-giant objects took 2.26x longer there than in host-01 -> machine load, corrected all -O1 est ~3,200 s; giants -O0 641 s -> -O1 est ~870 s (+35%, not 4x) | same CPU | XW_build_timeline.py on both builds |
| 3c' | compile wall at player rule (16 jobs here, ~10 cores' worth; 14 or 12 with prepare's reserve on 8C/16 GB) | plain all -O1 est ~5-5.5 min; stock est ~4-5 min; tier 1 est ~4 min | est x1.3-1.5 (slower 8-cores, 12 jobs) | est from 3c |
| 3d | link | M 6 s (14 s in the loaded 02g run) | ~10 s | build logs |
| 4 | shader preparation | not a step: host has no --prepare-shaders; 4,404 variants compile at first use in play | - | XG, game.log |
| 5 | first boot to first frame | M 3-10 s on mh-70+ (cold index build of 279,332 files / 8 layers: pack pass 952 ms + scan 414 ms, frame at 4.1 s; warm hits 7-10 s) | est 5-15 s | xg-cabo-list-a01, vhn-91w/90p2/85vp |
| 6 | Unified Play pre-launch: BH_stack.compose() SHA-256s every layer file (278k files) on EVERY Play | UNMEASURED; est tens of s to minutes per launch depending on layer GB | slower | BH_stack.py verify_files |
Old boot numbers (51 s scan, 120 s to first frame, vhn-90g) were a pre-mh-70 host: walk_new stats every file, and the
pack pass walked all layers a second time unlogged. M here: FindFirstFile walk of the same 278,691 files 5.3 s,
walk + stat per file 113 s (Python). mh-70's xm_scan_layer already fixed it; XW_layer_index.patch only adds the index
for a player's plain layer folders (saves ~1 s; mainly a cold-cache / HDD gain).
Sum without the install (est): this PC ~5.5-7 min plain -O1, ~5-6 min tier 1; 8C/16 GB ~7-9.5 min plain -O1, ~6-8 tier 1.
So plain -O1 with no tiers is likely inside the hard cap once the 02g load is corrected; tiers buy ~1-1.5 min.
The install is the real risk: if its estimates are anywhere near right it is hours, not minutes. Measure it first.
Overlap (XW_prepare.patch `prepare`): install || build saves the whole build time (~5-7 min) off install + build.
Instruments: XW_firstplay_timing.py + XW_firstplay-{today,new}-spec.json (fresh D: folder, deleted after; not queued);
a clean re-time of all -O1 under the slot with nothing else running (XW_build-time-giant-o1-spec.json) settles 3c.
Hot-giant guard: default now 180 s (3x the slowest measured object, 58.9 s), XW_gamebuild_tier.patch.
