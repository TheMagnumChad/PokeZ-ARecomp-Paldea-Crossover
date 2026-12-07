# XP: per-draw translation cost in ported areas (mh-74 built exec.c, static; 2026-12-04)

## Answers to the open items (detail: XP_shader_prep_fix.md, XP_shader_seed.py)
- (a) No host patch, none needed. Z-A's shader code is inside Oodle packs, so prep reads it from
  cache/shader_code_game.bin, which only the start screen makes (launcher.mm shader_code_kick). The fix is the seed
  (XP_shader_seed.py make, done: 3,363 of 3,378 shaders, D:/Games/Paldea/temp/xp-shader-seed/), copied into a run's
  data/cache by the runner hook.
- (b) No. tools/crossover.py starts the host with LARECOMP_NO_LAUNCHER=1 --play (it passes romfs.bin), so players
  never get the start screen's extraction. First visits compile at first use; later starts prepare only what they
  played. Fix = run the same --shader-code step in crossover.py before --play (packaging needs zaprompts/ooz).
- (c) 379 variants beyond the 4,404 in the 337 surviving seen lists (378 graphics, 1 compute; p1_wrlv 113,
  Lumiose t1 96). paldea_list.txt = stock + those 379, and the seed's need list covers their 165 extra shader hashes.
  Recent runs' lists were deleted, so it undercounts until keep() runs in cleanup.
- (d) The plateau survives: census "steady" intervals had zero builds (stat_compiles counts every compile and
  pipeline build), and p1_ekhm stays at ~44 fps there. The per-draw split is still unproven (frame-fixed work is in it).

## The translate path for one draw (draw(), exec.c 9152-10720) and what scales with what
(i) Textures bound per material (ported 9-10 incl. 1x1 placeholders; stock 1-3). Per texture slot, per stage:
  - texture_info: pool entry -> backend -> view lookup -> upload_texture check (textures.c 1343; once per frame per
    texture, static ones 1 frame in 8);
  - the scale / content row written into the 66-row rscale block, compared by rscale_dedupe;
  - one more SetEnt in the descriptor-set compare, and one more write when the set is new.
  Cache: stage_set keeps ONE set per program and set index (SetCache, exec.c ~2429 / 7777). It is reused only if the
  next draw of the same program writes the identical list (views, samplers, buffers) in the same submission.
  Miss: ported ground draws the same program with a different texture set every draw (8-12 materials a sub-mesh),
  so nearly every draw allocates and writes a new set of ~10-20 descriptors. Placeholders still cost a full slot each.
(ii) Distinct materials / pipelines per frame (~130 materials per ported tile).
  Cache: PipeMemo, one per program (~3138): the last pipeline that program used, compared on pass formats, vertex
  attribs / streams, blend, topology. Miss: pipe_key_fill + 64-bit hash + kv_find in the pipeline table on every
  change of vertex layout or blend between consecutive draws of one program. Pipelines themselves are cached (kv);
  only the lookup repeats. New combinations are first-use builds (the shader cache report).
(iii) Uniform bytes per draw.
  Cache: cbuf_info copies each bound range into the transient ring; draws in one submission binding the same
  (address, size) share one copy (gcopy, 4,096 slots); driver constants are deduped per stage. Offsets are dynamic,
  so a moved copy does not force a new descriptor set.
  Miss: per-material blocks differ per draw (new address) -> a copy each; a submission end (every 400 draws, fenced
  lists) drops all sharing.
(iv) Draws not batched: none on the host side; one NVN draw is one Vulkan draw. Only content can merge or instance.
Estimate (order of magnitude, CPU): 1-2 us per texture slot; 3-6 us for a new descriptor set; 1-3 us for a pipeline
memo miss; 0.5-1 us per uniform copy. A ported ground draw (10 slots, set miss, memo miss, 3-4 blocks) is then
~20-35 us against ~5-8 us for a stock draw (2 slots, set hit). That explains most of the gap, not all of 40-50 us;
the rest is per-frame work (87-116 passes, post-processing, transform-feedback sessions). VK_PROF's "sets",
"tex", "key" and "dyn" columns will confirm or kill each line.

## Three host changes with the best return (sketches, not applied)
1. Multi-entry descriptor-set cache per program (biggest).
   - SetCache -> small open table, 16 entries per program per set index, keyed by a 64-bit hash of the SetEnt array
     (memcmp on a hash hit). Same validity as today (same submission seq, view_gen, ds_gen).
   - Hits whenever a program's materials repeat within a submission (tiles draw every material each frame).
   - Risk: low-medium. More live sets per submission (pool sizing: record.c pools reset per slot); a 16-entry probe
     per draw.
   - Made unnecessary by: VY's material merge (few texture sets per program) plus draw order by material.
2. Per-submission texture_info memo.
   - Key (stage, slot, texture handle, sampler handle, pool generation) -> VkDescriptorImageInfo plus the scale /
     content row. Valid until the next pool registration (pool_reg_apply) or view_gen bump.
   - Placeholders and repeated textures cost one probe instead of the pool walk and view lookup.
   - Risk: low if invalidated on pool registration / texture destroy; a stale view would show a wrong texture for
     one submission.
   - Made unnecessary by: dropping placeholder bindings (VY), plus fewer textures per material.
3. Multi-entry pipeline memo (4 per program, LRU on the same compared fields).
   - A memo hit skips pipe_key_fill + hash + kv_find when a program alternates between a few vertex layouts / blend
     states (ported sub-meshes).
   - Risk: low (the memo already exists; only its size changes).
   - Made unnecessary by: one vertex layout per merged ported mesh, blend states unified per material class.
Not proposed: persistent per-material uniform copies across submissions. The data moves per frame and its lifetime
crosses ring chunks: medium-high risk for ~1 us a draw. Content fix: fewer uniform blocks per material.

## Measure first (VQ's VK_PROF runs)
"draw (pre key dyn sets tex upload vtx)" per window plus "set reuse" counters (prof_sets_reused / _new, exec.c 53)
and prof_pipe_memo / prof_key_draws. If sets_new ~ draws in ported areas -> change 1; if key time is high -> change 3;
if tex is high -> change 2.
