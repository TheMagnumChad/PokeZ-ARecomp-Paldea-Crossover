# XP: per-material translation caches (change 4) and "make the full copy safe" (change 2) - 2026-12-04, static

## A. What draw() rebuilds per draw today (mh-74 built exec.c)
| Step | Where | Today's cache | Ported-content miss |
|---|---|---|---|
| Descriptor sets (vertex + fragment) | stage_set ~7783-7906 | ONE SetCache per program per set index (exact contents, same submission) | each draw alternates materials: new set + ~10-20 descriptor writes |
| Pipeline key | draw_ ~9879-9950 | PipeMemo, ONE per program (the last pipeline) | vertex layout / blend changes between a program's draws: pipe_key_fill + hash + kv_find |
| Textures | stage_set -> texture_info, per slot | per-frame view memo, 1,024 entries (exec.c ~7668; correction: it exists) | 9-10 slots, each still probed + its sampler and scale row |
| Uniform copies | cbuf_info ~5218 | per submission, by (address, size) (gcopy 4,096) | per-material blocks: a copy each; dropped at every submission end |
| Texture-scale block | stage_set rscale_dedupe | the last block | differs per material: ~1 KB copy a draw |

## B. Data structures and invalidation
1. Set cache: SC_WAYS = 4 entries per (program, set index), LRU by a global use stamp.
   - Key: the exact SetEnt list (binding, type, view/buffer, offset/range).
   - Valid only within one submission (seq), view generation and descriptor generation; the same rule as today.
   - Written: .pc-work/XP_set_ways.patch (3 hunks on the mh-75 chain, self-tested; commutes with XP_pc_mem1.patch;
     LARECOMP_VK_SET_WAYS=1 restores one way).
   - Memory: 4 x ~3 KB per program per set index, allocated on first use.
2. Pipeline memo: PMEMO_WAYS = 4 per program.
   - Key: the fields the memo already compares (pass formats, samples, attribs, streams, blend, topology class,
     restart, depth clamp) plus key_gen.
   - Invalidation: key_gen bump (as today).
   - About 30 lines (struct PipeMemo -> array; the compare loop). Not written: VK_PROF's "key" column first.
3. Texture memo per submission, keyed (stage, slot, texture handle, sampler handle, pool generation)
   -> VkDescriptorImageInfo + scale row.
   - Invalidation: any pool registration (objects.c pool_reg_apply), texture destroy, vk_view_gen bump, submission end.
   - About 60 lines; needs a pool generation counter in objects.c (one more unit). Not written yet.
Expected per ported draw (inf.): set miss 3-6 us -> hit ~0.3 us; key miss 1-3 -> ~0.2 us; textures 10-20 -> 1-2 us.
About 40-50 us -> ~10-15 us. Under 2 us needs parallel translation (XP_pc_perf.md 4c).
Proof: VK_PROF=1 columns "sets", "key", "tex" plus prof_sets_reused / prof_sets_new, same scene before and after.

## C. Change 2: what is unsafe about the existing copies (evidence)
- GFAST_ALL=1 (every bound storage slot of a dispatch copied to video memory):
  - Not unsafe in the code: the merge write-back (twin + gfast_merge.comp) keeps the CPU's concurrent writes
    (~7040-7120).
  - It is off because a test on AMD (RX 580, 8a2f62a8) showed no gain for the crowd dispatches ("the heap across PCIe
    wasn't what made them slow"), not because of a fault.
  - The key fact (~8690, #315): WITHOUT it compute dispatches get NO slots copied: ssbo_read does not count compute
    slots, so every culling access goes to system RAM across PCIe.
  - Limits: GFAST_SIZE 32 MB (larger bound sets fall back to the heap). Every dispatch pays the copy-in and the
    merge back.
  - Act on a good 97xa result: make it the default for compute (gfast_mask = all bound slots for stage 5), and raise
    GFAST_SIZE to the measured working set.
- gmir (LARECOMP_VK_GMEM_MIRROR=1: the whole window in video memory, ~5724):
  - Unsafe: GPU stores to addresses no bound slot names stay in the copy and are never written back. Z-A's crowd
    indirect parameters are such stores: "device lost within a minute" (~5745).
  - Needs write-back of every GPU store, i.e. the translator recording store ranges per dispatch (uses_gmem_store is
    only a flag), or making the copy authoritative and copying back on CPU reads (page-fault tracking).
  - Also: the CPU-write upload relies on OS write tracking per submission.
  - Not same-day material: GFAST_ALL is the same-day lever; gmir is a project.

## D. With parallel translation (XW_rt_parallel.md)
Scope is XW's; this lists only what my caches need. All three live in the shared Prog or as file statics and are
written per draw, so with N translators each becomes per-translator, not locked (a lock per draw would eat the gain).
- set_ways (XP_set_ways.patch): Prog.scache[set] -> scache[translator][set]; sc_stamp per translator.
  - Validity is already per submission (seq). XW's per-translator streams need the seq of the stream's submission
    (assigned at replay), so validity becomes "same stream" instead of vk_pending_seq().
- Pipeline memo (XP_translate_memo.patch): Prog.pmemo -> pmemo[translator]; pm_stamp per translator.
  - kv_find / kv_set on pipe_kv stays shared: XW's read-mostly lock goes there. The memo in front of it makes that
    lock rarely taken, an advantage.
- Texture memo (not written): per translator by construction (per submission / stream). Its pool generation is
  global (atomic read).
Net:
- The caches don't block parallel translation: each is a "make it an array of N" change on the same structures XW
  already lists (exec.c Prog memos).
- They cut per-draw cost first (40-50 -> ~10-15 us, inf.). That may make XW's step 2 unnecessary for 60 fps, though
  not for the < 2 us PC target. XW's measurement step decides.
- __thread (XW's mechanical option) fits sc_stamp / pm_stamp, but not Prog-resident arrays: those need the translator
  index.
