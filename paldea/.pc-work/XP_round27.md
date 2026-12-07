# XP round 27: shadow pass, write tracking, dynamic resolution, the court's remaining cost (inference marked)

## 1. Stock Lumiose shadow pass: 4.4 ms for 64 draws (121p [gpuprof])
- 69 us of GPU per depth-only draw: not a synchronous wait (a CPU wait does not show up as GPU pass time) and not
  skinning. Skinning is transform feedback in its own sessions, read from the device-local mirror.
- What fits (inf.): instanced casters (crowds, props) whose per-instance streams are the culling dispatches' output.
  - The 121p frame shows the three Lumiose culling programs (744d545500 / 543000 / 548100).
  - GPU-written output is barred from the vertex cache (vc_mark_sbufs), so every instance fetch in every cascade
    crosses PCIe from system RAM.
  - 64 draws at that cost means large instance counts per draw, each fetched across the bus.
- Patch 8 (compute-output mirror, with patch 6 giving those dispatches device copies) serves those streams from
  video memory for the frame. Expected 4.4 -> ~1.5 ms (inf.): a depth-only cascade from VRAM-resident instance data.
  - Falsifier: the depth row unchanged with "[cmir] ... reads served" > 0, which would mean it is real geometry.
- Next lever after it, host-side: per-cascade culling is the game's.
  - The host only sees one pass per cascade (139 passes a frame), no extra render-pass cost (dynamic rendering).
  - trinity_config exposes shadowResolution 1024 / maxShadowCascades 3 (WH_fidelity_headroom.md). Those are the
    game's own settings. Lowering them is a fallback, not a host fix.

## 2. The 21 submissions / write tracking (patch 16)
- Measured cost of the per-submission OS write-tracking queries: 121p 57 ms per 2 s (~0.48 ms a frame, ~138 queries a
  frame); 91fc 30 ms per 2 s (~0.38 ms a frame).
- Incremental skipping is unsafe: the game thread can write a range between two submissions of the same frame, and
  only the query sees it.
- So the lever is fewer, wider queries. Patch 16 makes the 64-page merge gap a switch (LARECOMP_VC_MERGE_PAGES).
  - Expected <= 0.2 ms a frame (inf.): wider merges scan more pages per query.
  - A/B: 64 vs 256 vs 1024 on 121p's setup; read "vcache ... N queries X ms" in VK_PROF.

## 3. Dynamic resolution (patch 17)
- The host already has a Dynamic mode (output_scale.c): Match-display allocation, stepped factor, hysteresis.
  - Decisions over 30 frames; a step down on 3 of 4 votes over budget; a raise after 10 in a row and a 5 s wait that
    doubles when undone.
  - The game's own Switch dynamic resolution is patched off (GAME_DYNRES_SITE; LARECOMP_GAME_DYNRES=1 restores it).
  - Limit: the budget is fixed at 60 fps (DYN_BUDGET 14.5 ms) and the floor at 540 lines.
- Patch 17: LARECOMP_DYN_TARGET_HZ=120 -> budget 7.25 ms; LARECOMP_DYN_FLOOR_LINES=1080 -> 1.0x floor. Off by default.
  - The play-route decision (1.0x-1.5x, 120 target) = settings res_mode Dynamic + those two switches.
  - A ceiling above the display (1.5x on a 1080p display) needs the allocation raised: not done. On a 1440p display,
    Match already is ~1.33x.

## 4. The FULL-class court vs stock Lumiose, ranked by ms (91f0 baseline, mh-75; per frame)
| # | Cost the court pays (91f0) | Lumiose | Addressed by | Left after the stack (inf.) |
|---|---|---|---|---|
| 1 | culling compute 565100 23.8 + 562500 9.9 ms | ~0.5 ms | GFAST_ALL (measured: 565100 gone, 562500 8 ms); patch 6 (128 MB cap); VY grass caps | 562500 2-4 ms if it fits 128 MB / 16 ranges |
| 2 | depth / shadow pass 7.9 ms (725 draws) | 4.4 (64 draws) | patch 8 (+6); grass caps | ~3-4 ms |
| 3 | overlap off: game CPU ~9-10 ms added to GPU | same (60 fps) | patch 13 + overlap default (91fo deciding) | 0 when overlapped |
| 4 | render-thread translation 12.3 ms (1,900 draws x 4.9 us) | 10.2 (1,200 draws) | patches 5, 7, 16; draw count is content | ~9-10 ms |
| 5 | skinning copy-backs: 20 sessions a frame, each a pass break + 2 full barriers | ~0 | patches 11-12 (log first) | unknown until 11 runs |
| 6 | full-screen passes at 1.5x ~3-4 ms | same | patch 17 (Dynamic at 120) | resolution-dependent |
| - | grass instances 245k (largest set ~10k) | none | VY's grass caps (content; 91fg: 24 -> 32 fps) | content |
No patch yet: the instance count itself (content); any merge of the game's 139 passes / 1,900 draws (engine-side).
