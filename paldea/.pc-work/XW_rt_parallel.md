# XW: parallel translation on the render path - scope (static, 2026-12-04). "(inf)" = inference. Lines = host HEAD.
Complements XP's per-material caches (XP_draw_cost.md: multi-entry set cache, texture_info memo, pipeline memo); those
cut the cost of a draw, this splits the draws over cores. Read: nvn/rqueue.c, nvn/vulkan/record.c, exec.c, textures.c.

## Today's pipeline (already two stages)
- Game thread records CmdRec lists (cmdbuf.c) -> rqueue (rqueue.c: one render thread, `run` 261) translates each list
  in order (exec_list, exec.c 12858) -> it writes every Vulkan call as a by-value PACKET into one ring (record.c, `wpos`
  65) -> the recorder thread replays the packets in order into the primary command buffers and submits (record.c 1-40).
- So the Vulkan-call half is already off the translator. What is left on the one render thread is the translation
  itself: state tracking, texture / descriptor / pipeline resolution, uniform copies (XP: 40-50 us a ported draw).
- Parallel design that fits: N translator threads, each translating whole lists into its OWN packet stream; the recorder
  replays the streams in list order. No secondary command buffers needed (the recorder already serialises).

## What blocks it today (shared, unlocked, render-thread-only state)
| state | where | why it blocks | fix |
|---|---|---|---|
| NVN render state `st` (RT, program, blend, viewport, bindings...) | exec.c 1159-1184 | lists inherit it from the list before (NVN queue state); a list's entry state is the previous list's exit state | per-translator copy + entry state (below) |
| Vulkan state filter `ss` (what the command buffer already has) | exec.c 1823-1852 | per command stream | per-translator; reset (ss_forget) at a stream start |
| open render pass / pass bookkeeping (vk_end_pass_at) | exec.c 1853+ | a pass may span records of consecutive lists (inf) | split points only between passes |
| per-program memos: pmemo, stage_set's one SetCache | exec.c 2398, 6851 | written per draw in the shared Prog | per-translator slot in Prog (array of N) |
| pipeline table kv_find | exec.c 2738 (Pipe 3060: atomic state only) | lookups race inserts | read-mostly lock, or per-translator memo in front |
| transient upload ring (uniform / vertex copies, staging) | exec.c 1029-1100 | one cursor | per-translator chunk, chunk pool under a lock |
| shared-copy table gcopy (4,096 slots) + gcopy_gen | exec.c 1109-1111 | one table per submission | per-translator table |
| descriptor stand-in index rset_next, packet ring wpos | record.c 465, 65 | one writer by design | per-translator ring + index range |
| texture frame / level / first-write flags, uploads | textures.c 266, 1370 | "first pass this frame clears", "upload once a frame": ORDER-dependent decisions | decide at replay, or keep those lists serial |
| submission batching (every 400 draws, fenced lists), submit_seq | exec.c 94, ~13218 | fence numbers the game waits on map to items in order | translators emit "submit here" packets; numbers assigned at replay |
| frame-global captures: objmv `mo` (11780), planar, hdr_snapshot (3676), fsr2_copy (10539), mirror composite | exec.c | read / write across the frame's lists | keep the lists that touch them on the main translator |
Locks that exist: seq_lock (95), wait_tab_lock (259), cq_lock (325), builds_lock (1293), prep_lock (2681): bookkeeping,
not translation state.

## Entry state: the real problem
- A list's translation depends on `st` at its start, which only exists after the previous list is translated. Two ways:
  (a) lists that set everything they use before their first draw are self-contained (inf: shadow cascades, the UI,
  post-process lists that bind RT + program + state first) - translate those in parallel with an empty entry state;
  (b) speculate: start from last frame's exit state of the same list and re-translate when it differs (complex).
- (a) first. A per-list pre-scan on the game thread at submit (CmdRec headers only: does it SetRenderTargets,
  BindProgram, set blend / depth / viewport before its first draw; does it touch a frame-global capture) classifies
  lists cheaply (inf: < 1 us a list). Non-self-contained lists stay on the main translator in order.

## Smallest safe first step
1. Measure (no code): VK_PROF render-thread split (XP) and, from a one-off trace, lists a frame, draws per list and how
   many are self-contained (the pre-scan as a log-only switch). If the self-contained share is small, stop here and put
   everything into XP's caches.
2. One helper translator for SHADOW lists only (depth-only RT, no colour, no frame-global capture, written only by those
   lists, read later by the main pass): they never hit the clear-on-first-write or composite logic except their own depth
   target, whose clear can be taken as "every shadow list starts with its own clear" (verify in the pre-scan).
   - Needs per-translator st / ss / transient chunk / gcopy / Prog memo slots / packet ring, and in-order replay.
   - Heavy Cabo frames: the shadow pass is 1,469-1,608 draws (XP_pc_perf.md), so this moves up to about half the draws
     there off the main translator.
3. Then the UI / post lists, then speculative entry state if still needed.
- Effort (inf): step 2 is the bulk (state made per-translator through an 838 KB exec.c: 2-4 weeks with the test matrix);
  steps 1 and 3 days each. Risk: order-dependent decisions (texture flags, uploads) silently wrong in a parallel list -
  mitigated by keeping every list that touches them serial.
- Mechanical option for the per-translator state: `static __thread` on st / ss / gcopy / transient cursor (one keyword
  each; inf: TLS access cost a few % on a hot path).
No patch this round: none of the pieces is isolated enough to be correct on its own.
