# XP round 29: why the heavy (FULL) loading class is slower, and what to do (inference marked)

## 1. Same stack, heavy vs light: vhn-91fx (FULL) vs vhn-91fy (PARTIAL)
These two differ only by two visual layers; VQ_load_class.py puts them in different classes. Battle window f9000-16900,
per frame, medians of the VK_PROF windows. fnprof: the same frame window in both runs.
| Row | 91fx FULL | 91fy PARTIAL | Change |
|---|---|---|---|
| fps / frame | 45.1 / 22.2 ms | 55.6 / 18.0 ms | +4.2 ms |
| draws | 2,527 | 1,046 | **+1,480 (x2.4)** |
| passes / dispatches / skinning sessions | 106 / 3 / 43 | 106 / 3 / 43 | none |
| GPU (game frame) | 8.8 ms | 4.8 ms | +4.0 |
| render thread exec | 13.4 ms | 9.4 ms | +4.0 |
| draw split | sets 3.2, vtx 1.6, key 0.55, dyn 0.5, pre 1.7, tex 0.75 | sets 2.1, vtx 1.0, key 0.37, dyn 0.31, pre 1.55, tex 0.85 | sets +1.1, vtx +0.6 |
| game thread waiting for the frame's fence ([vk] "wait") | 4.0 ms | 0.6 ms | +3.4 |
| game thread busy (frame - wait; derived) | 18.2 ms | 17.4 ms | **+0.8** |
| depth-only passes, by first fragment program ([gpuprof] slow frames) | 9f593b31 924 draws 8.0 ms; be4298f2 1,142 draws 3.0 ms; 97b51b1a 1,379 draws 4.2 ms | 9f593b31 214 draws 3.3 ms; be4298f2 413 draws 0.5 ms; 97b51b1a absent | the added draws are here |
| guest function entries (fnprof) | 732.9 M | 495.0 M | +48% |
- Guest calls: ~20 per-object functions (7001b55xxx, 7001cbxxxx, 7001d2xxxx, ...) each go from ~1.06 M to 2.80 M:
  ~355 vs ~135 objects processed a frame. Fixed per-frame functions stay equal (4,335,800 in both).
Verdict:
- **The cost is rendering, not physics or streaming.**
  - The whole-tile collision load makes the game keep ~2.6x as many objects active (inf.: objects whose placement or
    activation needs their tile's collision).
  - The extra objects are drawn into the depth-only (shadow / depth) passes: ~6-7 draws per extra object, about 1,480
    draws a frame.
  - Those draws cost the render thread +4.0 ms (2.7 us each: mostly sets and vtx) and the GPU +4.0 ms (8-9 us each:
    instanced, inf.).
  - With overlap 0 that shows as +3.4 ms of the game thread waiting on its fence.
- The game thread's own work grows only +0.8 ms, although its function entries grow +48%: the per-object updates are
  cheap. No physics step stands out.
- Streaming: the bulk collision read is a one-off 6-13 s frame in the arrival freeze, not a per-frame cost.
- Not split here: ~17 ms of game-thread "busy" in BOTH classes. It is frame - fence wait, so it includes present /
  pacing waits. It is the largest single term at overlap 0 and needs its own profile before any 120 Hz claim.
- 85c2n6 / 9r03 have no VK_PROF lines, so this comparison uses 91fx / 91fy.

## 2. The most valuable host change for the heavy case, not in patches 1-18
- The draws to remove or cheapen are named only by their first fragment program today.
- The cure differs by what they are:
  - a few instanced vegetation / scenery programs (instances >= 8 a draw): a content or instance cap (VY-style), and
    patch 8 already serves their GPU-written instance streams from VRAM;
  - many single-instance props: object activation. Cure: the game-side "near collision only" arrival path, which a
    walk-in already gets (VQ: find the caller).
- So the change is patch 20: XP_depth_census.patch (exec.c, log only, LARECOMP_LOG_DEPTH_CENSUS=1; generator
  XP_depth_census.py --self-test).
  - It counts depth-only draws per vertex program, with instances per draw and elements per draw.
  - It logs the top 12 every 600 frames.
  - It goes in the label after mh-81, with patch 19 (XP_list_repeat). Spec vhn-92xl.
- Forecast (inf.): in a FULL run, >= 60% of depth-only draws come from <= 4 vertex programs, at >= 8 instances a draw
  (instanced scenery placed on collision).
  - Falsified if the added draws spread over > 20 programs at ~1 instance each. Then the cure is game-side activation,
    not a host change.
- Expected value of the cure: up to the whole +4 ms render thread and +4 ms GPU (heavy -> light: 45 -> ~55 fps at 91fx's
  setup, measured above).
