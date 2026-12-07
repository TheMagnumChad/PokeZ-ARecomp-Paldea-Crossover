# XP: shader preparation for QA and players (2026-12-04; corrects XP_shader_cache.md section 2)

## Correction: the image is not the cause, and no prep patch is needed
- Z-A's shaders are in no file prep's indexer can read. shader_prep.c idx_dir only finds loose .bfsha / .ptcl / .arc
  files, but Z-A keeps its BNSH containers inside the Oodle-compressed packs (arc/data.trpfs).
- For Z-A, prep indexes two code stores in the data folder instead (shader_prep.c 594-599):
  - cache/shader_code_game.bin: the code of the 4,404 shipped variants;
  - cache/shader_code.bin: code met in this player's own play.
- The start screen makes shader_code_game.bin once per game files (runtime/ui/launcher.mm 2621-2670,
  shader_code_kick -> zaprompts --shader-code, which reads romfs.bin or a folder alike).
  The next start's prep then builds everything.
- "not found 4404 (index 40)" therefore means: no shader_code_game.bin in this data folder.
- A fs.c enumerator would not help: there is none exported (only romfs_file_at), and the packs need ooz anyway.

## Who is affected
- QA: every run boots without the start screen (LARECOMP_NO_LAUNCHER / scripted input) into a fresh per-run data
  folder ([paths] data: <run>/data), and VP_shared.cleanup (VP_shared.py 269-273) deletes data/cache afterwards.
  Always cold, always "not found 4404".
- Players on our route: tools/crossover.py za_action sets LARECOMP_NO_LAUNCHER=1 and runs `--play`, so they never see
  the start screen and never get shader_code_game.bin.
  - The data root persists, so later starts prepare only what earlier play recorded (shader_code.bin + shader_seen.txt).
  - The first visit to every area compiles at first use.
  - This install has no zaprompts build (tools/zaprompts.spec only; build/helper/zaprompts absent).
  - An ooz.dll exists in the Lumiose Online release bundle (also used by probe_world_resources.py).

## Fix (no host C change)
- QA: XP_shader_seed.py make builds D:/Games/Paldea/temp/xp-shader-seed/:
  - cache/shader_code_game.bin (+ .need / .made), via the host's own tools/za/prompt_textures.py --shader-code with
    that ooz.dll on the private romfs.bin;
  - paldea_list.txt = the stock list + the Paldea variants.
  Then XP_shader_seed.seed(<run>/data) copies cache/ in before launch and returns
  {LARECOMP_SHADER_LIST: paldea_list.txt}. Private: made from the user's files, stays on D:, never packaged.
- Smallest safe hook (owner: VP/VQ, who own the runner; frozen file, not edited by XP). In the Nemona runner where
  LARECOMP_DATA_HOME / the data dir is set up, before launch:
  `if os.environ.get('XP_SHADER_SEED'): import XP_shader_seed as S; env.update(S.seed(str(data)))`
  An env the runner honours is smaller and safer than a new launcher wrapper (no second launch path to keep in step).
- Keep the seen lists: VP_shared.cleanup, before the rmtree at line 273:
  `import XP_shader_seed; XP_shader_seed.keep(str(data), out.name)`
  (copies shader_seen.txt to the seed's seen/ folder for the next XP_seen_merge.py).
- Players (lead decision; packaging): crossover.py za_action runs the same --shader-code step once per game files
  into <data root>/cache before `--play` (as shader_code_kick does: .need vs .made, 3 tries). Needs a bundled
  zaprompts/ooz in the install: GPLv3 helper, user's own files only.

## Paldea variant list (XP_seen_merge.py)
- 337 runs still hold data/cache/shader_seen.txt; newer runs were stripped by VP_shared.cleanup.
- Merged: 379 distinct variants that stock's 4,404 lacks (378 graphics, 1 compute), all from one game id.
- Areas (VQ census): p1_wrlv 113, t1 96 (stock Lumiose with our mods), the rest unlabelled.
- Output: D:/Games/Paldea/temp/xp-shader-seed/paldea_variants.txt (+ _areas.tsv).
- Undercounted: the stripped recent runs (ported houses, DLC areas, battles) are missing; keep() fixes it from now on.

## Warm-start A/B (same scene twice)
- Clone one heavy spec twice, both with LARECOMP_FPS_INTERVAL=1: cold as today; warm with XP_SHADER_SEED=1.
- Read:
  - "[shader] prepared N + M seen before, not found K" (warm: N ~ 4,404, K ~ 0);
  - the count of "[shader] first visit" lines;
  - "[vk] full-screen draw waited";
  - [slow] parts and compile counts, and the census worst-6 s fps.
- The seed's pipeline cache part is GPU/driver/host-label bound. The code stores and lists are not: valid across
  host labels, so one seed serves every label until a game update.

## Is the 40-50 us per draw a cold-cache artefact?
Mostly not.
- The census's "steady" intervals are those whose compile count is 0. stat_compiles counts every program compile,
  pipeline build and compute build that ran (exec.c 2547 / 3419 / 7986, including pipeline-cache hits).
- Steady intervals had no builds at all, and render-thread waits on builds only happen while one is pending.
- p1_ekhm's steady p5 (~44 fps at 400-530 draws) is a persistent cost. Cold caches explain the dips, not the plateau.
- But the per-draw framing is unproven: frame time / draws also contains per-frame work that doesn't scale with draws
  (87-116 passes, post-processing at 1.5x scale, texture checks, transform-feedback sessions).
- The LARECOMP_VK_PROF=1 house run decides.
