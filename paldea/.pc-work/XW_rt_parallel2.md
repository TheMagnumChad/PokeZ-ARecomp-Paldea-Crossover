# XW: step 2 - a helper translator for shadow lists (design, no patch; 2026-12-04). "(inf)" = inference.
Builds on XW_rt_parallel.md (blocking items) and XP_translate_cache.md (set cache 4 ways, pipeline memo, texture memo;
XP's per-thread section was not there yet, so this states the per-thread form of all three). T0 = the render thread
(rqueue.c run), T1 = the helper, R = the recorder (record.c). Switch LARECOMP_RT_HELPER=1, default off.

## Thread and hand-over
- T1 is started with T0 (rqueue.c start), lives for the process, sleeps on its own condition variable. It has its own
  translation context (render state, Vulkan state filter, gcopy table, transient-ring chunk, memo slots) and its own
  packet ring.
- Classification happens per list at submit on the game thread (the census scan, XW_list_census.patch, turned into a
  decision). A list is OFFLOADABLE when all of these hold:
  - its first target is depth-only and it sets render target, program, depth/stencil, raster and vertex state before
    its first draw;
  - it contains no CPU-side work: COPY_*, FENCE_SYNC, WAIT_SYNC, SIGNAL / WAIT_EVENT, REPORT_COUNTER, BEGIN / END_XFB,
    UPDATE_UNIFORM_BUFFER, CLEAR_BUFFER;
  - it holds no fence the game waits on.
  Bindings it inherits (vertex / uniform buffers, textures) are copied from the game thread's view of the queue state at
  submit into the list's hand-over record.
- T0 walks the batch in order. For an offloadable list it pushes {list, index, binding snapshot} to T1's queue and
  writes a JOIN(index) packet into its own stream; it does not translate the list. Its own state afterwards: a
  state-only pass over the list's records (no draws, no Vulkan calls) gives T0 the exit state, so later lists inherit
  exactly what they would have.
- T1 translates the list into a private SEGMENT: ss reset, its own render pass begin / end, its own descriptor stand-in
  index range, then marks the segment DONE.
- R replays T0's stream. At JOIN(i) it replays segment i, waiting if it is not DONE yet, then continues. Packet order on
  the GPU = list order. Secondary command buffers are not needed.
- Before a JOIN, T0 ends any open render pass and forgets its Vulkan state filter after it (T1 changed the command
  buffer's dynamic state).

## Per-item treatment (the blocking list)
| item | treatment |
|---|---|
| st / ss render + filter state | per-thread context (a struct pointer, or `static __thread`); T0 rebuilds st by the state-only pass |
| render pass bookkeeping | segment-local; T0 ends its pass before JOIN |
| set cache (XP, Prog scache[set]) | scache[thread][set]; the LRU stamp per thread; validity rules unchanged |
| pipeline memo (Prog pmemo) | pmemo[thread] |
| texture memo (XP, per submission) | per thread; its key already includes the submission |
| pipeline table kv_find | one mutex around insert, and around lookup on a memo miss (memo hits never touch it) |
| transient ring (exec.c 1029) | T1 takes whole chunks from the chunk pool under a lock; a chunk retires on the submission that holds its JOIN (T0 tags it at JOIN) |
| gcopy shared copies | per thread (sharing across the two threads is lost: a few duplicate copies) |
| packet ring, rset_next (record.c 65, 465) | second ring for T1; the stand-in index space split in two halves |
| textures.c first-write / upload checks | T1 never uploads. A texture not yet checked this frame -> T1 BAILS the list (T0 translates it). The shadow depth target's fresh / clear flags are written only by its own lists; atomics |
| submission batching, fences, submit_seq | T0 only; offloaded lists' draws counted from the classification |
| frame captures (objmv, planar, hdr, fsr2, mirror) | never in a depth-only list (excluded by the classifier) |
| shader / pipeline builds | already locked (builds_lock); T1 may wait on a build as T0 does |
| stats (op_counts, vs_hist) | per thread, summed in the log |

## Fallback and checks
- Work claiming: each hand-over record has an atomic state (QUEUED -> T1 / T0 -> DONE). When R reaches a JOIN whose
  list T1 has not started, T0 claims it and translates it in order. A list T1 bailed on goes back to T0. Never slower
  than today, except waiting on a list T1 is midway through (bounded by one shadow list).
- LARECOMP_RT_HELPER_VERIFY=1 (debug): T0 also translates each offloaded list into a scratch stream and compares the
  packets byte for byte (stand-in indices remapped); logs the first difference. Proof before any perf claim.
- Logs: "[rthelper] lists offloaded / bailed / claimed back, T1 busy ms, R wait-at-join ms" every 60 frames.

## Effort, stated as work for us (not human weeks)
- Files: exec.c (context struct, per-thread memos, classifier, JOIN, state-only pass, bail paths: ~450 lines), record.c
  (second ring, JOIN replay, rset split: ~150), rqueue.c (T1, queue, claim protocol: ~200), textures.c ("checked this
  frame" stamp: ~30), cmdbuf.c or rqueue.c submit hook (classification: ~60). About 5 host files, ~900 lines.
- Build + run cycles (~40 min each):
  - 1 for the census (XW_list_census.patch; walk + teaser runs) - decides go / no-go;
  - 2-3 to bring T1 up with VERIFY on (crashes, hangs, mismatches);
  - 2 for correctness on walk + teaser with VERIFY;
  - 1-2 for the perf A/B (helper on / off, LOG_PACE + VK_PROF);
  - 1-2 for fixes.
  About 8-10 cycles: 5-7 hours of queue time, plus 3-4 static rounds to write and self-check the patches. Go / no-go
  after the census: if self-contained depth-only lists carry under ~20% of translation time, put the effort into XP's
  caches instead.
- The earlier "2-4 weeks" was a human-style estimate; this replaces it.
