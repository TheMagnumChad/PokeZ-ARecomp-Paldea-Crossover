# XP: where the host spends the heavy frame (Cabo Poco battle ~60 ms) - static read, inference marked (inf.)

## 0. The structural cause (read from the code)
- Guest memory reaches the GPU as an import of SYSTEM RAM (exec.c ~5939 gmem_import, VK_EXT_external_memory_host).
  On the Switch, CPU and GPU share one memory; on this PC, every GPU access to guest data crosses PCIe unless the host
  copied it to video memory first.
- The host's patches over that:
  - vertex cache: CPU-written vertex/index data only;
  - skinning mirror: transform-feedback output only;
  - GFAST: a compute dispatch's bound storage slots, <= 32 MB, copied in and back per dispatch;
  - gmir: a whole-window copy in video memory, off by default after a device-lost history (exec.c ~5724).
- So GPU-WRITTEN data (culling outputs, indirect counts, per-instance lists) is never device-local. Each pass that reads
  it fetches across PCIe (vc_mark_gpu bars the vertex cache from it).
- Inf.: this, not GPU power, is most of the GPU time.

## 1. The 30 + 12 ms compute rows (81b [gpuprof])
- A [gpuprof] row runs from its mark to the next mark (gp_mark, exec.c ~656; the dispatch mark at ~8658 follows a
  vk_full_barrier). A "dispatch" row therefore contains:
  - the GFAST copy-in of the bound slots;
  - the shader;
  - the merge / copy back;
  - the full barriers;
  - anything recorded before the next pass or dispatch.
- The shader itself: 85 x 64 threads with gmem 1. Reads outside the GFAST table go to host memory across PCIe
  ("accesses outside the table use the heap"). Inf.: a cull that walks instance matrices or lists in system RAM, or
  binds more than 32 MB, pays PCIe latency per access. That makes 30 ms plausible where a VRAM-resident cull is under
  0.1 ms.
- No CPU readback or fence wait per dispatch in the dispatch path (gfast_finish copies GPU-to-GPU). The serialisation
  is the full barriers (69 vk_full_barrier sites; one before every dispatch).
- Confirm (existing switches): GPU time split by run.
  - LARECOMP_GFAST_ALL=1: every bound slot copied. If the row drops, it was PCIe reads of unbound or big slots.
  - LARECOMP_VK_GMEM_FAST=0: no copies. If the row rises a lot, the copies already help; if not, the reads are
    outside them.
  - LARECOMP_VK_GMEM_MIRROR=1 (gmir, risky): if the row collapses to ~1 ms, the cause is host-memory placement.

## 2. The 14-27 ms depth-only pass (1,469-1,608 draws)
- Instanced plants and objects drawn into a shadow map. Their per-instance streams are the culling's GPU-written
  output, so they are read in place across PCIe (vertex cache barred) in every pass and cascade (inf. from the paths).
- CPU-side, each draw rebuilds its state, but that costs render-thread time, not GPU time. The GPU row is fetch-bound.
- One render pass per cascade (pass rows per target), not per draw. Mid-pass flushes happen only every 400 draws
  (a submission ends the pass).
- Confirm: the same frame's [gpuprof] with LARECOMP_VK_GMEM_MIRROR=1. Content side: fewer casters (plants with
  CastShadow 0).

## 3. Synchronous waits within a frame
- The game's frame fence: with LARECOMP_GPU_OVERLAP=0 (every QA run) it resolves to the frame's own last submission,
  so the game thread waits for the GPU every frame (CPU + GPU serialised).
  - In heavy runs "wait 1,000-1,500 ms" per 2 s window = 50-75% of wall time.
  - Exists for safety: overlap had the uniform / storage races. v2 (copy-at-submit) plus storage snapshots are the
    way back to overlap.
- Named render-thread waits (wait_why):
  - flush;
  - QueueFinish / sync all (the game's own);
  - ring slot / storage snapshot ring (ring full);
  - texture -> buffer readback, buffer -> buffer copy (readbacks the game asked for);
  - UpdateUniformBuffer (test only).
  LARECOMP_VK_PROF=1 logs their time per cause per window: the needed count per frame.
- Scene waits (stat_scene_wait_ns): draws waiting up to 4 ms for a shader build, only while builds are pending.
- The mirror copy-back and GFAST merge are GPU-side copies plus barriers, not CPU waits.

## 4. Translation: 40-50 us a ported draw vs a PC budget under 2 us
- One render thread translates every command list (rqueue.c run). A recorder thread replays recorded Vulkan calls
  (record.c), and build workers compile. So translation uses one core (inf. from the thread layout).
- Per draw it redoes:
  - program / pipeline lookup;
  - texture resolution and checks;
  - a descriptor set (one-entry cache per program);
  - uniform copies;
  - redundant-state filtering.
  (XP_draw_cost.md)
- PC-native target:
  - (a) state cached per material: multi-entry set / pipeline / texture memos (XP_draw_cost.md);
  - (b) command lists translated once and replayed while unchanged (Z-A re-records most lists each frame (inf.), so
    the per-material caches matter more);
  - (c) parallel translation: the ~100 lists a frame (rqueue comment) in N worker threads into secondary command
    buffers, merged in order. That needs the render state (`st`) made per-thread: a large change.

## 5. Ranked plan (heavy Cabo Poco frame ~60 ms -> < 8 ms target; inf. gains)
| # | Change | Expected gain | Risk | Confirms it |
|---|---|---|---|---|
| 1 | Measure first: VK_PROF=1 + GPUPROF_AT on 96pc / 96pd / 96pe, and the three GFAST / gmir A/Bs above | decides 2-4 | none | the runs |
| 2 | Guest data in video memory: gmir made safe (track GPU stores per bound slot, as GFAST's twin-merge does), or a device-local mirror of GPU-written ranges (culling outputs, instance lists) generalising the skinning mirror | most of the 30 + 12 + 14-27 ms (PCIe -> VRAM) | high: gmir's device-lost history | [gpuprof] compute and depth rows; VMEM_MIRROR A/B |
| 3 | Overlap on (max instead of sum) with copy-at-submit v2 + storage snapshots | up to the smaller of CPU and GPU, per frame | medium: the races it was off for | 85va-e; v2's [cas2] counters |
| 4 | Translation caches (multi-entry set / pipeline / texture memos) | ported draw 40-50 -> ~10 us (inf.) | low-medium | VK_PROF "sets / key / tex" columns |
| 5 | Fewer full barriers: per-dispatch buffer barriers on the touched ranges instead of vk_full_barrier | GPU overlap between dispatches and passes | medium (hazards) | [gpuprof] gaps |
| - | Content (already queued): grass caps, CastShadow 0 on plants | reduces 2's load | low | 88a-c |
No perf patch written this round: item 1 decides between 2 and its alternatives, and item 2 is not small. The memory
stage-1 patch (XP_pc_mem1.patch) is this round's code.
