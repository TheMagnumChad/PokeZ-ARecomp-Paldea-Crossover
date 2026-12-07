# XW: showing a 120 fps simulation at 120 on a 144 Hz display (static, 2026-12-04). "(inf)" = inference.
Read: runtime/hle/vi.c (fake vsync), nvn/objects.c present_pace, nvn/vulkan/device.c present_mode (1340-1362),
present_watch (1830+), window flags (2606, 2648), record.c present_run; mh-78 = XW_hfr_stage0.patch.

## How the host presents today
- Pace: two host timers, both 1/60 s (1/120 under HFR): vi.c's real-time vsync thread signals the event the game's frame
  loop waits on; objects.c present_pace sleeps each present to the next 16.67 ms x interval slot. Neither is tied to the
  display: the monitor's refresh is never read.
- Swapchain: MAILBOX by default (settings present_mode = mailbox, also in QA); F1 > Frame pacing "Smooth" = FIFO; env
  LARECOMP_VK_PRESENT=fifo|mailbox|immediate. present_watch (VK_KHR_present_wait) falls back to FIFO when the display
  stops taking frames. The host's own note: with MAILBOX the game clock and the display "drift apart, and while they
  cross, frames are dropped and shown twice ... (judder)"; FIFO "shows every frame on its own refresh".
- QA: LARECOMP_HIDDEN=1 creates the window hidden (SDL_WINDOW_HIDDEN), 960x540, mailbox; present_watch skips hidden
  windows. Nothing is on a display, so QA measures the simulated rate only; smoothness on the monitor cannot be judged
  hidden (inf: DWM does not compose hidden windows; mailbox never blocks there).

## 120 on a 144 Hz monitor
- Fixed refresh 144, no VRR: 120 frames over 144 refreshes = every 5th frame held two refreshes (6 refreshes per 5
  frames): a 24 Hz judder beat, with MAILBOX or FIFO alike (arithmetic). Tearing only with IMMEDIATE.
- Fixed refresh 120 (most 144 Hz panels offer a 120 Hz mode): FIFO shows each frame exactly once. Zero host work.
- VRR (G-Sync / G-Sync Compatible, 4070 Ti): the panel refreshes when a frame arrives (inside its 48-144 range), so a steady
  120 is shown as 120 with no tearing. Needs: G-Sync on for fullscreen AND windowed in the NVIDIA control panel (the host
  window is borderless/windowed unless fullscreen=1), FIFO present mode (NVIDIA: G-Sync + V-Sync on + cap below max; MAILBOX
  under G-Sync behaves like Fast Sync, inf), and a frame cap under 144 (the fake vsync at 120 is the cap).
- Recommendation: FIFO + G-Sync, sim fixed 120. Fallback without VRR: monitor at 120 Hz + FIFO.

## What must change in the host (for the user's play, not QA)
1. HFR builds default the swapchain to FIFO (present_mode); keep MAILBOX for QA and as an option. Small: settings.c default
   + present_mode() (device.c 1353). FIFO's queue blocking was why MAILBOX became the default ("a throttled compositor
   slowed the whole game"): with FIFO the 120 Hz fake vsync must stay the only clock, and a blocked present must count as
   idle, as pace.c already does for the window image.
2. One pacing source. Today a frame waits for vi.c's vsync event and again in present_pace for its 1/120 slot; two timers
   with the same period but unrelated phase add up to one period of latency and can drop a frame when they cross (inf).
   Under HFR keep vi.c as the clock and skip present_pace's sleep (LARECOMP_PRESENT_INTERVAL=0 already does that), or drive
   present_pace from g_vsync_ns. Measure first: stage 0's "[pace] period/blocked" lines show the double wait.
3. Timer precision on Windows: vi.c sleeps with plat_sleep_until_ns on a real-time thread; 8.33 ms needs sub-ms accuracy
   (high-resolution waitable timer, or a short spin for the last ~0.5 ms). Check the "[vi] vsync timer late" lines and the
   [hitch] count in the stage-0 runs before changing anything.
4. Later, optional: pace from the display (VK_KHR_present_wait / present_id, already loaded) so the sim locks to the real
   refresh. Only worth it without VRR; with VRR the fake 120 Hz clock is the right source.
5. 60 fallback (stage 1): when 120 cannot be held, drop to 60 (both whole-tick friendly) for the scene, as fps60_holds does
   for 60/30; VRR shows 60 evenly too.

## Decision (2026-12-04: the user's 144 Hz monitor has G-Sync) and the patch
- Fixed 120 sim, FIFO + G-Sync. A sim locked to 144 is possible in the accumulator (5 ticks per 12 frames) but lands on a
  whole tick only every 12th frame and needs a 6.9 ms budget: not pursued. Other players without VRR: set the display
  to 120 Hz.
- XW_present.patch (on stage 0; check XW_present_check.py): FIFO under HFR on a visible window (LARECOMP_HFR_PRESENT=mailbox
  to keep MAILBOX; hidden test windows keep MAILBOX), one clock (present_pace only stops a second present in one vsync
  period; LARECOMP_HFR_PACE=both = stage 0), timer unchanged (already a high-resolution waitable timer + 0.2 ms spin), 60
  fallback (3 s under 95% of 120 -> 60 for 20 s x backoff, switched on a whole tick; presentation rate only, 60 ticks/s
  either way; LARECOMP_HFR_FALLBACK=0 off). XW_ui_gate.patch: LARECOMP_HFR_TICK_GATE=ch1|<census lrs> (default off).

## What the user can do today
- Turn on G-Sync (fullscreen and windowed) or set the monitor to 120 Hz; F1 > Frame pacing "Smooth" (FIFO). Once mh-78
  exists, LARECOMP_HFR=120 runs the sim at 120 (stage 0: game-speed bugs not yet fixed).
Not checked: the user's monitor VRR support and range, NVIDIA's MAILBOX + G-Sync behaviour on Vulkan, Windows timer
accuracy at 8.33 ms on this PC.
