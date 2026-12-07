# XW: can Z-A on this host reach 90 fps at normal game speed? (static research, 2026-12-04)

Sources: runtime hle/framepace.c, vi.c, input.c, nvn/pace.c, objects.c, rqueue.c, slowframe.c, vulkan/device.c, exec.c, kernel.c,
settings.c, .pc-work/WG_host_speed.py; logs vhn-84b, vhn-75a2 (light), vhn-81b, vhn-83a, vhn-77a (heavy Cabo Poco).
Tool: `.pc-work/XW_fps_stats.py RUN_DIR...`. "(inf)" = inference; everything else is read from code or logs.

## Summary (12 lines)
1. Three hard 60 Hz locks: vi.c's emulated vsync timer (fixed 16,666,667 ns; the game's loop waits on it), present_pace in
   objects.c (sleeps 16.67 ms x interval), and the game's clock, whose smallest step is one 1/60 s tick (table 16.7/33.3/50/66.7/83.3 ms).
2. Z-A's simulation is fixed-step: one tick a frame in its 60 mode, two in its 30 mode. No sub-tick or variable mode exists.
3. LARECOMP_FPS is read once (framepace.c:529) as `atoi >= 60`: 90 or 120 behave exactly like 60. No fps scaling anywhere.
4. Running the loop faster than 60 (a shorter vsync, e.g. WG/mh-67's LARECOMP_VSYNC_NS) speeds the whole game up 1:1.
5. The host has no frame interpolation/generation. It already builds the inputs one needs (jittered colour, depth, camera +
   per-object motion vectors) for FSR2/FSR3/DLAA TAA, and ships AMD's FFX API DLL loader (upscaler only).
6. So 90+ at normal speed = frame generation on top of a held 60 fps sim (60->120). This is the realistic route.
7. Simulating at 90/120 (sub-tick durations on all 11 clock channels) is mechanically hookable but breaks known gameplay
   (#309 ladder, #179/#188 UI timelines and roll lock, #222 battle hits): high risk, not recommended.
8. Light scenes: 60.0 fps, GPU wait ~0.1 ms/frame, ~500 draws: pace-limited with spare time; exact CPU ms unlogged (LOG_PACE off).
9. Heavy Cabo Poco: ~3200 draws/frame (6x light), 17-20 fps, gpu wait 26-40 ms/frame: GPU-wait bound, not CPU.
10. All QA runs force LARECOMP_GPU_OVERLAP=0 (CPU waits for each frame's GPU work), render at 1.5x, TAA "game".
11. Frame gen needs a base >= ~60 to feel right, so heavy-scene optimisation (draw count, overlap) is still required first.
12. Measure next: one hidden run with LARECOMP_LOG_PACE=1 (+ optional overlap on) to read real busy ms per frame.

## Q1. What decides the frame rate today
- Game loop: waits on the vi vsync event (kernel.c VSYNC_BT debug confirms the frame loop is the waiter). vi.c ticks every
  16,666,667 ns, hardcoded (vi.c:17). The game's frame controller picks 0 or 1 extra vsyncs (60 / 30 mode).
- Timestep: world advance is in whole 1/60 ticks per frame (framepace.c rt_za_frame_dt / rt_za_frame_step). The game reads a
  measured duration and maps it to bands (`>` 16.67/33.33/50/66.67 ms -> step 0..4); the host replaces it with a wall-clock
  accumulator (setting frame_dt=1, default) so below 60 the world catches up by 2-tick frames (max 2, LARECOMP_ZA_MAX_STEP).
  Minimum is always one tick: a frame faster than 16.7 ms still advances 16.7 ms of game time.
- Host present pacing: present_pace (objects.c:1003) sleeps to 16.67 ms x interval (LARECOMP_PRESENT_INTERVAL=0 disables).
  Swapchain MAILBOX by default (fifo/immediate via LARECOMP_VK_PRESENT or F1). Monitor refresh does not matter.
- QA harness: no fps switch; vh-host-switches show only GPU_OVERLAP=0 (+ RENDER_THREAD=0 in 81b, CBUF switches in 83a).
  settings.ini: fps60=1, fps60_lock=1, frame_dt=1, present_mode=mailbox, dynamic_res off, resolution 1.5x, TAA game.
Switches, exactly:
- LARECOMP_FPS: >=60 forces the game's 60 mode on (bypasses fps60 setting and the auto fallback); <60 leaves its own mode (30).
- LARECOMP_FPS_INTERVAL: seconds per "[vk] t=" log line (default 2). Logging only.
- LARECOMP_PACE: Link's Awakening 30-fps hold; forced off for Z-A (pace.c `if (!g_game_is_la) on = 0`). No effect here.
- LARECOMP_LOG_PACE: per-frame "[pace] period/blocked/busy/cost (queue wait, cpu, render cpu, gpu, gpu wait...)" lines plus
  fence-wait stats (objects.c, rqueue.c). Still runs for Z-A (inf: only the hold is disabled). Never used in QA logs (0 of 1776 runs).
- LARECOMP_TEST_FPS_CAP=<fps>: sleeps the game thread to at most that rate (test of slow PCs). Only lowers.
- LARECOMP_VSYNC_BT: debug backtrace of who waits on vsync. No timing effect.
- LARECOMP_RENDER_THREAD=0: translation runs on the game's thread instead of a render thread (slower: 81b 36 vs 43 fps median).
- LARECOMP_SYNC_SUBMIT=1: flush/submit after every command list (exec.c:13218) - diagnostic, slower.
- LARECOMP_GPU_OVERLAP=0/1: 1 lets the game's frame-fence wait return one frame late (CPU and GPU overlap); 0 = full wait.

## Q2. Anything above 60 without changing speed? No.
- LARECOMP_FPS: only `atoi(e) >= 60` (framepace.c:529-530). 90/120 = 60 mode. Proven from the single read site.
- If the loop ran at 90 (shorter vsync): accumulator owes 0.67 tick/frame but `n = owed ? owed-1 : 0` never goes below one tick
  -> each 11.1 ms frame advances 16.7 ms: 1.5x speed for physics, animation, timers, cutscenes. 120 = 2x.
- QA scripted input (LARECOMP_INPUT "frame:BUTTON:len") is keyed on device.c total_frames (present count, input_frame(),
  device.c:2472); recordings/replays key on g_game_vsyncs. Presenting extra frames would shift every scripted press.
- No interpolation/frame-generation code exists (grep: none). FSR3 path is upscale only (ffx_upscale.h; no framegeneration header).

## Q3. Options
(b) Host frame generation, sim stays 60 (RECOMMENDED). Cost: medium (2-4 weeks). Risk: low for gameplay, medium for visuals.
   - Data needed per frame: HUD-less scene colour, depth, motion vectors (+ camera jitter). exec.c already produces these for
     FSR2/FSR3/DLAA (camera MVs + objmv per-object motion pass; dlaa.c feeds NGX the same). So it is possible at nvn level.
   - Libraries: AMD FFX API frame generation (ffx_framegeneration.h + FG swapchain for Vulkan, SDK 1.1+; vendor-neutral, runs on
     the 4070 Ti) or NVIDIA DLSS-FG via Streamline (Ada-only, heavier integration). (inf: versions to verify when downloading.)
   - Hard parts: HUD must be composited after interpolation or it smears (mirror.c knows the scene composite point); TAA must be
     fsr2/fsr3/dlaa so MVs exist; mailbox + FG pacing; +1 frame latency; FG output must not advance total_frames (input keying).
   - Gives 120 presented from a steady 60 sim. Needs base >= ~45-60: heavy Paldea scenes (17-20 fps) still need real optimisation.
(c) Sim at 90/120 with delta patches. Cost: high, open-ended. Risk: high.
   - Mechanism exists: ch_set_hook already stores arbitrary durations into channel 0; cam_record does it for channel 1's camera.
   - But: 11 clock channels, ~35 readers of channel 1 per frame (CLOCK_GET_LOG), two rescaling sites, frame-counted logic (inf:
     many). Documented breakages from non-whole ticks: #309 ladder end missed, #179 banner/UI timelines, #188/#237 roll lock,
     #222 dash hit checks. Plus vi.c period, present_pace period, frame-mode controller all assume 60. Not recommended.
(a) Game's own variable timestep: does not exist (only 60/30 modes, whole ticks). Not an option.
Patch sketch for (b), NOT applied: new runtime/nvn/vulkan/fg.cpp: at backend_present, if setting fg=1 and TAA in {fsr2,fsr3,dlaa},
   hand ffxDispatchDescFrameGenerationPrepare the depth/MV images exec.c already binds for TAA, present via the FFX FG swapchain
   (replaces vkQueuePresentKHR); UI drawn after the scene composite passed as hudless; present_pace unchanged (paces the sim);
   total_frames counts sim frames only. Settings: fg on/off in settings.c + F1.

## Q4. Headroom (XW_fps_stats.py + interval split; per frame = interval / (fps x 2 s))
| run | scene | fps med / p10 | draws/frame | gpu wait/frame | notes |
|---|---|---|---|---|---|
| vhn-84b | light | 60.0 / 45.8 (80% intervals at 60) | 502 | 0.12 ms | slow frames all load hitches (render cpu+queue ~220 ms) |
| vhn-75a2 | light | 60.0 / 42.2 (73%) | 534 | 0.63 ms | slow intervals = 1137 draws |
| vhn-81b | heavy, render thread off | 36.0 / 16.1 | 3226 (slow) | 40.5 ms | slow frames: gpu wait 46, game cpu 13 |
| vhn-83a | heavy, copy fix | 43.1 / 17.5 | 3216 | 26.0 ms | slow frames: gpu wait 35, render cpu 17, queue 10 |
| vhn-77a | heavy | 42.1 / 18.5 | 3211 | 34.1 ms | slow frames: gpu wait 38, render cpu 12, queue 10 |
- Light: GPU idle-ish (0.1-0.6 ms fence wait), 106-110 passes, 17 flushes/frame. Frame is vsync-limited; the CPU busy part is not
  logged. framepace.c notes the game's own busy time at steady 60 was ~8.5 ms (inf: ~110 fps CPU headroom in light scenes).
- Heavy: 6x draws, 3x frame time, and the time is spent waiting on the GPU fence with overlap off. (inf) 3200 draws should be a few
  ms on a 4070 Ti; 26-40 ms suggests serialised submission (15 flushes/frame, GPU_OVERLAP=0) or heavy ported SV meshes/shaders,
  not raw throughput. GPU timestamps are needed to tell which. Not fixable by any frame-rate switch.

## Q5. Measurement plan (lead, one hidden slot each)
1. Headroom at normal speed: copy vhn-84b and vhn-77a specs, add LARECOMP_LOG_PACE=1 (keep fps60_lock=1, frame_dt=1). Read
   "[pace] period ... busy ... cost (cpu, render cpu, gpu, gpu wait)" per frame: busy < 11.1 ms = 90 possible CPU-side,
   < 8.3 ms = 120. Speed unchanged (only logging). Scripted inputs land as before.
2. Overlap effect: same two with LARECOMP_GPU_OVERLAP=1 (QA forces 0 for stability, LEAD_clone_vh.py): heavy fps delta.
3. True uncapped (game sped up; for measurement only, not gameplay): mh-67 LARECOMP_VSYNC_NS=8333333 + LARECOMP_PRESENT_INTERVAL=0
   + LARECOMP_TICK_SCALE=2 (WG pattern). fps over 60 = headroom. Inputs keyed on present count still land on the same
   frames (same sim frames per present), but cutscene/battle timing differs in wall time; use a fixed-camera idle segment.
4. Also log: LARECOMP_FPS_INTERVAL=1, LARECOMP_LOG_HITCH_MS=25, draws/passes/flushes from "[vk] t=" lines.
5. For any frame-gen build: keep input keyed on sim frames (total_frames or g_game_vsyncs), never FG-presented frames.

Not checked: GPU timestamps for Z-A, FFX FG/Streamline versions, LOG_PACE early-return for Z-A; heavy GPU-vs-sync split is inference.
