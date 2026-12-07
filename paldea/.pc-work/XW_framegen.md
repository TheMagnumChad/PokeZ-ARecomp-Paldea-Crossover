# XW: frame generation decision pack (design only, 2026-12-04)
Read: nvn/vulkan vk_fsr2.h, exec.c, fsr3.cpp, device.c, record.c; nvn/objects.c, hle/mirror.c, ffx_api README; web: NVIDIA
Smooth Motion README, AMD FG swapchain docs. "(inf)" = inference.

## Summary
- Z-A renders no motion vectors. The host makes them: camera MVs from depth + this/last view-projection (all TAA modes), and
  per-object MVs for skinned characters (DLAA only). Jitter, reactive mask, near/FOV/dt exist too. That covers FG's inputs.
- The HUD is separable: Z-A copies its tone-mapped scene opaque into the shown image, then blends the HUD over it. The host
  already finds that point (fsr2_copy, hdr_snapshot), so it has a HUD-less image and the final image every frame.
- Recommended build: AMD FSR frame generation in DISPATCH mode (host keeps its own swapchain, pacing and screenshots), not the
  FG swapchain replacement. Works on the 4070 Ti, MIT licence, DLL loader already used for the upscaler.
- Try first, zero host work: NVIDIA Smooth Motion (driver-level, Vulkan, RTX 40 on 590+ drivers) on the host exe.
- Effort: proof about 1-1.5 weeks; usable feature 3-5 weeks total; DLSS-FG option +2-3 weeks. 60 fps base is a prerequisite.

## 1. What the host already produces (VkFsr2Frame, vk_fsr2.h:16)
- Colour: the game's tone-mapped (LDR, RGBA8) scene before the HUD, jittered (Halton, fsr2_frame_jitter); preExposure=1.
  No exposure texture (Z-A's own exposure program runs on the GPU, exec.c 4048; nothing hands it on). FG does not need one.
- Depth: the scene depth (reversed), same size as colour. near_z, fov_y, dt_ms filled per frame.
- Motion vectors (RG16F, pixels, current->previous): host-derived by fsr2_mv.frag from depth + stencil and two frames' view-
  projections noted from the game's constant buffers (mv_note_draw). Camera-only for FSR2/FSR3/FSR4.
- Per-object MVs (exec.c 11755): skinned characters re-drawn with last frame's arena + constants, difference written where
  depth matches (error 15.4 -> 3.4 walking a street). DLAA only today; particles, effects, boneless moving objects keep camera MVs.
- Reactive mask (R8) from stencil. Only when temporal_aa is fsr2/fsr3/fsr4/dlaa: QA and default use "game" (no MVs made at all).
- So: FG input exists at the nvn level, not from the game. Gap: per-object MVs must be enabled for the FSR paths too.

## 2. The HUD
- Frame order (exec.c 3676, 10443): scene passes -> tone-map into the game's own image -> one opaque edge-AA copy into the
  presented image (the "scene composite", mirror.c detects it) -> HUD/2D layouts blended over it. Passes are not named; the
  "[vk] t=" line only counts them. The composite draw is the boundary.
- HUD-less input: the TAA image (or hdr_snapshot's copy, the HDR path already snapshots exactly this). Final = presented image.
  FG gets both. FSR FG and DLSS-G each take a "hudless" image and keep UI pixels from the real frame (no warping).
- Text boxes, minimap, battle HUD, menus drawn after the composite: kept sharp, updated at 60 (fine: UI moves little).
- Full-screen fades: if drawn as a layout after the composite (inf: Z-A's fades are 2D layouts), they step at 60, no smear;
  if inside the scene (pre-composite), FG blends them (harmless). VS card / battle intro: 2D layout over a 3D scene (inf):
  card sharp, background interpolated; a hard cut needs FG reset.
- Frames with no composite (pause menu backdrop, title, file select, movies): FG off, present as is.
- Reset FG history on level change, door jump, camera cut, hitch: pace_hitch / vk_level_change_check already signal these.

## 3. Library choice (Windows, Vulkan, RTX 4070 Ti)
| option | needs from host | licence | quality at 60 base |
|---|---|---|---|
| AMD FSR FG, dispatch mode | prepare+dispatch with our depth/MV/hudless; host presents the generated image itself | MIT, signed DLLs redistributable (already shipped for the upscaler) | good; weakest on per-pixel motion we lack (particles) |
| AMD FSR FG, swapchain mode | replace vkCreateSwapchainKHR/Present/Acquire (ffxGetSwapchainReplacementFunctionsVK); its own pacing thread | same | same, but takes over present: conflicts with record.c present_run, present_id watch, shots |
| DLSS 3/4 FG (Streamline) | Streamline + Reflex markers on sim/render/present, HAGS on; Vulkan path via SL hooks; hudless + UI colour-alpha | NVIDIA RTX SDK licence; private use fine, binaries not ours to commit | best on NVIDIA (optical flow + model), RTX 40+ only |
| NVIDIA Smooth Motion | nothing | driver | ok; no depth/MV, no HUD mask: UI and text shimmer |
| AMD AFMF | nothing | driver | AMD GPUs only: not usable here |
| Lossless Scaling (Steam app) | nothing; visible window | paid app | lower; captures the window, UI smears, extra latency |
- Versions (verify before work): host headers are FSR SDK v2.4.0 (loader + upscaler DLL). SDK 2.x splits FG into
  amd_fidelityfx_framegeneration_vk.dll; AMD's docs note SDK 2.0 samples did not support Vulkan, SDK 1.1.x did. Check that
  v2.4.0's Vulkan FG DLL exists before picking it; fallback is SDK 1.1.4 for FG alone.

## 4. Latency and pacing
- Interpolation holds the newest real frame back until the in-between one is shown: about +half to +one base frame (8-17 ms at
  60) plus FG GPU cost (~1-2 ms at 1440p, inf). DLSS-G offsets part of it with Reflex; FSR FG has no Reflex (AMD Anti-Lag is AMD-only).
- The host already queues a frame (render thread + overlap), so total input lag rises from ~2 to ~2.5-3 frames (inf). Acceptable
  for exploration; battles are menu-driven.
- present_pace (objects.c:1003) sleeps the game to 16.67 ms; the fake vsync (vi.c) is 60 Hz. With dispatch mode the host shows
  real frame N at T and generated N-0.5 at T-8.33 ms: a second, timed present on the recorder thread. This pairs well with the
  existing 60 Hz clock as long as the sim holds 60.
- Display: 120 Hz output needs a 120/144+ Hz monitor; on 144 Hz without VRR 120 judders; with G-Sync fine. MAILBOX
  (default) keeps the latest; FIFO with FG gives even pacing. Monitor refresh is unknown: ask the user.
- Below 60 the generated frames are uneven (sim 40-55 -> 80-110 shown with judder); FG off below ~50 base (inf threshold).
- Swapchain mode would own the present thread and pacing: it fights present_pace / mailbox / present_watch. Avoid.

## 5. Staged plan (each stage judged in a hidden run)
- Captures: LARECOMP_SHOT_AT saves the game's image (render series) and LARECOMP_WINDOW_SHOT the window image at a frame;
  neither would contain a generated frame in swapchain or driver mode. Dispatch mode writes the generated frame into a host
  image, so the same renderer_save_texture_tex dump works: no desktop capture, no focus. Hidden windows may not present at all
  (inf), so driver-level FG cannot be judged in QA.
- S1 proof (1-1.5 wk): setting fg=1; load FG DLL beside the upscaler; at the TAA point dispatch FG on (prev, cur, MV, depth,
  hudless); new LARECOMP_FG_SHOT_AT=<frame> dumps prev/generated/cur; log "[fg] generated N, skipped M (why), gpu ms".
  Pass: generated frame lies between neighbours (pixel error vs a 120 fps-step reference is not available; judge by eye + edge diffs).
- S2 present (1 wk): second timed present; log present times (VK_KHR_present_id already used) for shown fps and pacing jitter;
  scripted input stays on total_frames counted for real frames only.
- S3 HUD + resets + per-object MVs for FSR paths (1-1.5 wk): HUD composited on generated frames from the real one; off on
  no-composite frames; reset on hitch/level change. Visible-window manual check by the user for text boxes, minimap, VS card.
- S4 optional DLSS-G via Streamline (2-3 wk) if FSR FG artefacts on characters/particles are unacceptable.
- Not in scope but required for 90+: ported-area draw translation cost (XP_host_perf.md: 40-50 us/draw) and the Cabo Poco GPU
  cost must reach a steady 60 first; FG cannot fix 17-40 fps scenes.

## 6. No-host-work baseline (user can try today, visible window, not hidden QA)
- NVIDIA Smooth Motion: NVIDIA's driver README says it works with Vulkan apps on RTX 40 and newer. RTX 40 support arrived
  with the 590-series drivers (first via a preview driver and NVIDIA Profile Inspector; the NVIDIA app may now show it per
  program). Set it on the host exe's profile, use fullscreen or borderless with the in-game 60 fps lock, MAILBOX or FIFO.
  NVIDIA notes its present layer uses an async compute queue and can clash with overlays.
- Expected artefacts: UI text and minimap shimmer/smear when the camera turns (it has no HUD mask), ghosting at screen edges and
  around fast characters, fades/VS card blending wrongly on cuts, more latency. Only worthwhile where the base is a steady 60
  (light scenes, stock Lumiose); ported areas at 40-55 will judder.
- If Smooth Motion does not engage on this process (Vulkan layer not loaded), Lossless Scaling is the any-API fallback.
Not checked: v2.4.0 Vulkan FG DLL, Streamline DLSS-G on Vulkan, Smooth Motion's Windows UI, monitor refresh/VRR, Z-A fades as layouts.
