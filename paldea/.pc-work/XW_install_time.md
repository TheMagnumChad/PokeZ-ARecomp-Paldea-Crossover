# XW: how long the Paldea install takes, and how to get first play under the cap (static, 2026-12-04, r19)

## In plain words (for the user)
- Before anyone can play, the launcher must turn parts of your own Scarlet/Violet copy into Z-A form: Pokemon
  models, textures, animations, the Paldea world, rooms, trainers, items, moves, text. This "install" is separate
  from compiling the game code. Its plan, step by step, adds up to about 18 hours, but those are rough guesses
  written in advance. Where real timings exist, steps finish 5-15x faster than planned (the Pokemon port planned at
  4 h took 14 min to rebuild; a full Pokemon conversion took about 1 hour). My honest estimate for the whole install
  today is 3-8 hours on your PC (estimate). Nobody has timed a full install; that is the first thing to do.
- Almost everything it makes is game content (your game's models, textures, maps, tables in a new form), so it can't
  be shipped and must be made on the player's PC. What we can ship is our own recipe: the scripts, the conversion
  plan, layouts, lists and checksums.
- It can get much faster without shipping anything: every step now runs one after another on a single core of your
  16; the world is 100 tiles and the Pokemon are ~740 separate conversions, all independent. Running them in
  parallel, converting only what the first hour needs (your house, Cabo Poco, Poco Path, the first Center,
  starters and nearby Pokemon) before play starts, and finishing the rest of Paldea and the DLC in the background
  while you play, brings the wait before first play to about 10-20 minutes (estimate), including the code build that
  runs alongside. Under 10 minutes total is not reachable with today's tools. About 15 minutes is the honest target
  until the install is timed.
- Every start of the game also re-checks all ~280,000 installed files (10 GB) byte by byte before launching: measured
  6.6 minutes on your PC, on every start. A fix (check each file once, then only files that changed) is ready.

## Numbers (M = measured, est = estimate). Step table: D:/Games/Paldea/temp/xw/install-steps.tsv (110 steps)
- Plan (W21_steps.json est_seconds): 63,965 s = 17.8 h; base 51,810 s, DLC/Area Zero 10,925 s, dev/QA 1,230 s;
  44 of 110 steps have no estimate. Heavy (slot) asset steps 8.5 h of it; 39 base table steps 4.2 h.
- M: W12 Pokemon -02 build 14 min (build-02.log, plan 4 h); base port 1,369 + 1,861 s for ~743 species (~4.3 s each,
  one core; port-run-01/02.log); full rebuild 68 min (rebuild-03.log). Write spans from file times (lower bounds of
  a run, est): Paldea world ~93 min, DLC worlds ~5 min each, Area Zero ~4 min, rooms ~8 min, ground ~21 min.
- M: read-only checks of table steps: items 28 s, trainers 56 s, spawns 4 s (plan 300-900 s each).
- M: outputs on D: today 43 GB (nested stages counted twice), 47 of 110 steps convert assets, 61 build tables from
  SV data rows, 2 validate/hand off. No step uses more than one process (no multiprocessing anywhere); the W21 runner
  runs steps strictly one after another (W21_install.py cmd_install loop).
- Output depends only on: edition, SV version, Z-A version, Compass profile, generator version. Nothing on the
  player's hardware. (So results are cacheable by those keys - but on the player's PC only.)

## What may ship and what may not (conservative)
GAME CONTENT, never ship (any bytes from SV or Z-A, even transformed): .bntx textures, .trmbf/.trmsh/.trins meshes,
.tranm/.tracm animations, .trskl, .trmtr materials, .trcol colliders, .trscn scenes built from SV scenes, .ptcl
effects, .bnk/.wem audio, .tail packs, .dat/.tbl text, .bin/flatbuffer tables holding SV rows (species, moves, items,
trainers, spawns, flags derived from SV), map atlases (.bc1), icon bakes, NPY height data, inventories that list SV
positions/placements. That is every one of the 108 data steps.
OURS, may ship: generator scripts; the step plan (W21_steps.json); our hand-authored choices (slot remaps, flag numbers
we assign, our placements and course logic, Compass on/off policy, door links we designed) as long as they hold no
copied values; manifests of output paths + SHA-256 (hashes reveal no content; they let the install skip work that
already matches); the shipped function list (zabounds) is addresses only. Grey: the built-in Compass 2.1.1.1 row delta
(w13-compass-apply) is a third-party mod's data: ship only with its author's permission.

## Where the hours go and what cuts them (ranked by hours saved, all est)
1. Parallel work (saves most: a 3-8 h serial install -> ~0.5-1.5 h on 8C/16T). Inside steps: Pokemon per species,
   world per tile (W4_streamed_world.py already has --part), NPCs per character, rooms per room. Between steps: the
   W21 plan has depends lists, so independent steps can run at once (a job pool sized like the code build).
2. Convert lazily by region (first-play wait -> minutes; rest in background while playing, like the code-build
   tiers). DLC and Area Zero steps are 3.0 h of the plan; most of Paldea's 100 tiles and ~700 of ~740 species aren't
   needed for the first hour. Needs: per-tile/per-species outputs that mount as they finish, plus a cheap whole-map
   distant LOD (horizon) built first so the world never looks cut off.
3. Stop copying copies (est 10-30 min of disk work and ~20 GB): W12 -02 copies all 5.1 GB of -01 before adding 15
   forms; w12p-trainer-packs writes another 5.1 GB pack of the same species; the world stages chain overlay -> w4v ->
   town -> p1_wrlv (161k files, 5.2 GB); bh/runtime holds yet another set. Hard links or one content-addressed
   store (as the shared-build store already does for tests) instead.
4. Build only the final revisions (est 5-15%): the plan still builds superseded revisions (moves-04..07 chain,
   picker-02 and -03, hc-shops then hm-shops, raid-01 then -02, W12 -01/-02/-03/-03b).
5. Finer cache keys (updates, not first install): W21 already re-runs a step when its inputs change; keying per
   species/tile/file would make an update redo minutes, not the whole step and everything after it.
6. Texture re-encoding (small): textures are mostly passed through byte for byte (both games use BNTX); texconv runs
   in only ~6 steps (forms-03/03b, icons, 881, NPCs, registration). Minutes at most.

## First-play budget (est; the minimum for the first hour)
Opening + house (ka-house, kn rooms subset, jy-story, w6-opening), Cabo Poco + Poco Path tiles (~5-8 of 100) + the
whole-map LOD, starters + ~40 first-area species (~3 min one core, ~20 s parallel), first Center (ch/ts), first
trainers (w6t subset), Nemona and the opening cast (w24 subset), and all table steps (small, whole-game, needed for
saves to be consistent: ~39 steps x ~30 s = ~20 min one core, ~3-5 min parallel).
Install part: ~8-20 min with today's generators if run in parallel; the code build (5-6 min) runs alongside
(XW_prepare.patch). Whole wait before first play: ~10-20 min (est). Under 10 min total: not with today's
generators; it needs the table steps measured and cut, and per-tile world output. Honest number to plan with: ~15 min.

## Per-launch cost (fixed by XW_bh_hashcache.patch, check XW_bh_hashcache_check.py: ok)
BH_stack.compose() (tools/BH_stack.py 402-417, every unified Play) walks each layer with a Path.resolve() per file
and SHA-256s every file against the layer's sealed receipt - an integrity check so a partial or stale layer is never
played. The patch keeps the check (complete inventory, no links/junctions, receipt hashes) but reads folders with
os.scandir and re-hashes only files whose size or modification time changed (bh/hash-cache.json).
M: SHA-256 of the five QA store layers (278,691 files, 10.42 GB) took 395 s = 6.6 min in Python on this PC, before
compose's per-file resolve() calls. So today every Unified Play start waits ~7 min here; with the patch the first
Play after install pays it once (or `prepare` does) and later starts pay seconds (est: the folder walk, ~5 s).
