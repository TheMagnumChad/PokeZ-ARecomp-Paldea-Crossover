# XP: shader preparation for players (mh-82 plan; round 35)

## What already exists (host code, read)
- shader_prep_boot (shader_prep.c 680-712) runs on every Z-A boot, inside the game's GPU device setup. It builds the shipped
  4,404-record list plus the player's own seen list (cache/shader_seen.txt), with a progress notice after 1.5 s:
  "Preparing the game's shaders: N%". No headless device is needed: the first boot IS the prepare step.
- It finds code only in two stores in <data root>/cache: shader_code_game.bin (the 4,404 variants' code, made from the
  player's romfs by `prompt_textures.py --shader-code` with ooz) and shader_code.bin (code met in play).
- Three cache layers:
  - cache/maxwell: Maxwell->GLSL translations, emptied when TRANSLATOR_ID changes;
  - cache/spirv/<hash>.spv: keyed by the GLSL text, so it survives any change that leaves a program's GLSL alone;
  - cache/vk_pipelines.bin: tagged with host version + translator id + GPU/driver, dropped wholesale on any change.
- Our route (tools/crossover.py za_action: LARECOMP_NO_LAUNCHER=1, `--play`) never makes shader_code_game.bin. Every
  player therefore gets "not found 4404" and compiles at first use, which is what every QA run shows.

## Design
1. Install step A, CPU only, can run WHILE the recompile runs. crossover.py (or the launcher) runs, once per game files:
   `prompt_textures.py --shader-code --ooz <bundled ooz>` -> <data root>/cache/shader_code_game.bin (+ .need/.made;
   re-run when .need != .made).
   - Measured here: the seed was made in about 2 minutes (.need 14:00, .made 14:02; 20 MB) on the 7800X3D.
   - It is I/O + ooz, one or two cores, so it overlaps the recompile with little slowdown.
2. First boot, GPU, after the recompile: shader_prep_boot with the added Paldea list.
   - Patch 27 (XP_shader_list_add.patch): `LARECOMP_SHADER_LIST_ADD=<launcher>/data/shader_variants_paldea.txt`. It is set
     by crossover.py, and it appends rather than replaces, so the stock list stays the host's own.
   - It can't overlap the recompile: it needs the built host and the GPU device.
   - Progress: the existing notice ("Preparing the game's shaders: N%"). The launcher's own wait screen shows step A as
     "Reading the game's shaders" with .need/.made.
3. The variant manifest (authored data, no game content). Records are hashes of shader code plus pipeline state (the same
   format as the host's shipped shader_variants_za.inc). Code comes only from the player's files.
   - Source: the shared build's runs. XP_seen_merge.py merges every run's data/cache/shader_seen.txt, minus the stock
     4,404, into paldea_variants.txt + _areas.tsv (today 379 records: p1_wrlv 113, t1 96, rest unlabelled).
   - To keep it current: VP_shared.cleanup calls XP_shader_seed.keep(data, label) before it deletes data/cache. That is a
     hook for VP, not applied, because recent runs lose their lists today. The area comes from the run's VQ census.
     A nightly XP_seen_merge then writes the manifest; the launcher ships it as data/shader_variants_paldea.txt (a text
     file, versioned with the layers).
   - A test-only variant (debug overlays, QA hooks) costs prepare time, never correctness. Exclude records seen only
     under LARECOMP_* debug switches by merging only specs without them.
4. Cache per install: <data root>/cache, which persists across launches (crossover sets LARECOMP_DATA_ROOT). Nothing
   shared between installs: VkPipelineCache is GPU and driver bound.
5. Invalidation and incremental rebuild:
   - game update: new shader_code_game.bin (.need changes);
   - driver or GPU change: pipeline cache restarts;
   - host label: today everything (version + translator id in the tag).
   - Patch 28 (XP_pcache_tag.patch, LARECOMP_PCACHE_GPU_TAG=1) tags the pipeline cache by GPU/driver only. The driver
     validates its blob and keys pipelines by SPIR-V, so after a label change only programs whose GLSL changed recompile.
     Unchanged ones hit cache/spirv and the pipeline cache. Translations (cache/maxwell) still redo, at 2.1 ms each.
     Turn it on after one A/B: two labels, warm, count the "first visit" lines.
6. Time on the owner's PC (RTX 4070 Ti, 7800X3D, driver 621.01). Not measured yet.
   - Per item from 201tv: translate 2.1 ms, program compile 10.6 ms, pipeline 5.3 ms.
   - About 4,800 records: at most about 100 s of CPU, spread over the build workers. Forecast 15-40 s cold, under 2 s warm.
   - Falsifier: 201tx's "[shader] prepared ... total X ms" above 60 s.
   - Wait before play:
     - step A (about 2 min) runs inside the recompile;
     - step B (15-40 s) runs after it.
   - That fits the 10-minute cap if the recompile itself is under about 9 minutes.
