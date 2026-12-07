# XU terrain-collider build time (round 43, 2026-12-04)

## What dominates
- **Profile:** tile 03_01 built in-process with cProfile, no writes (`D:/Games/Paldea/temp/xu/profile-03_01.txt`).
  It took 182 s wall time, ran **single-threaded**, and peaked at 206 MB.
  - 136 s (75%): `W4_area_import.chunks` / `adaptive_chunks`. This re-derives W4's own sealed chunk quadtree, which XU
    must match block for block, using Python `fractions.Fraction`: 18 million exact-rational operations.
  - 32 s (18%): encoding the new blocks (`encode_world`, `write_geometry` + `verify_geometry`, also Fraction-heavy).
  - The rest is error grids, XA attributes and the scene write.
- **First area:** planning 04_01 and 05_01 took 72 s together. Their sealed-chunk pass is faster per chunk than
  03_01's (flatter terrain), so the cost per tile ranges from about 0.03 to 0.27 s per sealed chunk.
- **Parallelism:** tiles are independent, and `XU_terrain_col_par` already runs one process per tile with
  byte-identical output for any N (checked: `par-check.txt`). There is no cross-tile lock or shared state.
- **Memory:** about 0.2 GB per worker on a mid tile; allow 0.5–0.6 GB on the largest tiles (05_07, 02_04).

## Why the old total was 5.5 h
- The 16 region slots were each estimated at about 23 min (8 min per tile, padded) and summed in sequence.
- Small regions (r30, r33: 1–3 tiles, 0 refined chunks) wasted their workers, and every region waited for its slowest
  tile.

## Re-estimate (all 93 tiles in ONE job, longest-processing-time first)
The model is 0.03–0.27 s per sealed chunk plus 0.047 s per new block, from `col2-count-all.txt`. Totals: 70,476
sealed chunks and 125,209 new chunks; 26 tiles need no work at all.

| workers | RAM (≈0.5 GB each) | wall time, fast–slow plan |
|---|---|---|
| 1 | 0.6 GB | 143–423 min |
| 4 | 2 GB | 36–106 min |
| 8 | 4 GB | 18–53 min |
| 14 (this PC) | 7 GB | 10–30 min |

- The longest single tile is 3–12 min, so it never bounds the job.
- Stage 2 (world-col part scenes, 56 tiles) adds about the same per-tile encode cost again. This is not profiled yet;
  budget +30% until measured.
- **First area only (04_01 + 05_01):** about 5 min in one process, or 3 min with 2 workers. This includes the
  world-col parts and XU_col_check (26 s).

## How to cut it further (not done; each needs a new revision and a byte-identity proof)
1. **Reuse W4's chunk list:** w4-world already computes the sealed chunks when it builds the blocks. If it wrote the
   per-tile chunk list to its output, XU would read it instead of recomputing (75% of the time).
   - Owner: the terrain/W4 helper (Claude-2). A file request is needed only if you approve.
2. **Integer arithmetic:** replace `Fraction` in XU's own refinement and encode verify with scaled integers (heights
   are u16 × HEIGHT_SCALE). This could be a new XU module with a byte-identity check against today's output.
3. **One installer job:** run all tiles in a single `XU_terrain_col_par.build` with N = min(cores − 2, RAM / 0.6 GB),
   in first-area-first order, instead of 16 region steps.
