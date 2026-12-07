# VY: draw structure vs stock Z-A (static, 2026-12-04). Table: D:/Games/Paldea/temp/vy/draw-structure.tsv

## (a) Shadow casters
- Stock Z-A casts only through dedicated `Shadow`-shader parts: t1_g21_1 (ground block) 15 rows cast 0 + 1 Shadow row;
  t1_g02_1 28 Standard 0 + 2 Shadow; plants t1_pl001/002/005/008 cast 0, t1_pl003/012 Standard 0 + Shadow 1;
  CombineLOD t1_clod21_1 all 0.
- Ours already match for grass (0), far LOD tiles (0), clod models (0), ground sub-meshes (0), water (0).
- Only difference: SV props whose VISIBLE row also casts (rock01-05_red, cave01 rows) next to their Shadow row:
  vy50-shadow-proxy (built, inside vy46) sets those to 0 = stock. So vy57-shadow-casters = vy50; no new layer.
  (Not mounted in 85c2/86c2: they are look proofs; vy58 carries vy50's edits only for files vy53/vy55 also touch.)
- Optional, not built: Mesagoza far set casts via its Shadow rows; stock far LOD casts nothing.

## (b) Ground materials
- Stock: one ground part per BLOCK model (2-layer GroundVertexBlend3MT), the rest of the block is Standard paving.
- SV tiles carry 17-22 distinct layer pairs (court: 21/17/18/22). Z-A's ground shader blends 2 layers per draw, no
  array/atlas option, so one draw per pair per tile is the floor without changing the look: vy52 (one material file
  per tile) and vy54 (one mesh per pair, 396 -> 89 court-window draws). Fewer would need baking SV's blend into one
  texture per tile (a resolution loss: 500 m tile -> one texture; = what the far LOD tiles already do).

## (c) Grass
- SV places detail grass procedurally from detail maps and draws it only within f10 = 30-41 units of the camera
  (W4V_grass docstring, read from SV's ter_XX_YY.trtrr). W4V bakes the SAME density formula over the WHOLE tile
  (DENSITY 1.0: 64 -> 4.2 tufts/unit^2), so 244,876 (04_01) / 686,641 (07_04) are not a multiplied density: they are
  SV's density over the full tile, where SV itself only instantiates a ~40-unit disc around the camera.
- Resident at once (inference from the formula): SV ~5k tufts (40-unit disc at the court's average density);
  ours streamed ~3x3 cells of 62.5 m + 40 m load ~ 30-35k; forced (96pc family) the whole tile 245k. 7x-50x SV.
- Stock sets <= 852 instances (XP); ours per cell per model avg ~4k, max ~10k (main_grass02).
- Proposal (structure only, W4V option already exists, not built: W4V output + XP count): W4V_GRASS_CELLS=16
  (31 m cells) with W4V_GRASS_LOAD ~ 40: sets 1/4 size (avg ~1k, close to stock), resident ~12k tufts (near SV's
  draw radius), draws ~9-16 cells x ~8 models. Culling dispatch cost should fall with set size (XP's measurement).
- How ours become draws: one ModelInstancerComponent per (cell, model): one compute culling pass per set + one
  instanced draw per mesh part (cosmos 2 parts) (inference: same mechanism as stock, which uses the same component).

## Specs (not queued)
- D:/Games/Paldea/temp/vh/vhn-85c2-spec.json, vhn-86c2-spec.json: clones of vhn-90p (za-mh-75, pc6g, base
  fc7562ebc9, render thread on) + vy17, vy13 env, vy54+vy56 ground (vy54 replaces vy27/vy32 on all tiles, same blend
  rule; vy56 needs vy54), vy28 (85c2) | vy30+vy29+vy31 (86c2), vy48, vy33, vy58 (= vy53+vy55 with vy17/vy31 re-applied:
  vy17 and vy53/vy55 overlap on 70 cliff/cave materials, vy31/vy53 on 1 house file). Captures 8900/9500/10200/15700
  added (18 max). VY_preflight PASS, BF_spec_lint --deep OK. vy54 risk: 15 empty sub-mesh models per tile.
- D:/Games/Paldea/temp/vy/vylum-heap-a01-spec.json: stock memory, proven shared build (no candidates), za-mh-75, heap
  trace, Lumiose street walk ~80 s. BF_spec_lint --deep OK. (Shared runner: its base is the proven pin, not a VH overlay.)

## Far view (vy64-far-always, 2026-12-04)
- SV bands: l 1870 (74 scenes: 218 placements, 14 instancers, 79 models), xl 3135 (78: 30 placements, 1 instancer, 21
  models), xxl 6110 (5, empty). SV clods + our 100 LOD tiles are ALREADY always-loaded (bk CombineLOD, distance 12000).
- Always-loaded chosen over radius boxes: +-1870/3135 boxes per 500 m tile load ~the whole 5 km map from anywhere.
- Built: the xl band (13 tiles with content) as parts p1_vwrXXYYxl, SubScene at the root of each tile's always-loaded bk
  (court tiles on vy5 res_bk); 884 files after dropping 218 store copies (collision with vy62). 21 models: 7 keep SV LOD
  levels 0/1/2 (distance picks the far mesh), 14 are single-mesh (no far LOD exists). Textures 6 MB, buffers 3 MB,
  colliders 5 MB, scenes 2 MB: negligible against pc6g (704 / 1,258 / 768). Draws: <= ~60 map-wide (30 placements x
  ~2 parts), so +~20-40 looking north, a handful out to sea (inference: frustum).
- NOT built: the l band. 26 of its scenes are ObjectTemplate + SceneObjectReference roots (Pokemon Center machines,
  windmills, lighthouse); W4's converter gets no donors from them (05_01 l -> composed_scene_source_batch_limit), so
  they are also missing from today's vwr parts (the Cabo Poco lighthouse, inference). Needs a template-expansion step
  in the converter (expand references to concrete SceneObjects with composed SRT) before they can be always-loaded.

## Sea out to the horizon
- SV: one resident plane objects_un_sea01 (y 27, x/z -47.5..52.5 km) + resident lakes/rivers; fog + sky at the horizon.
- Ours: p1_wrld_ocean (same 100 km plane, holed over the grid except row 00) + 97 tile waters, all in always-loaded
  p1_wrld_wtr, so the sea surface exists to the horizon everywhere, independent of the window.
- Edges: vy30 (G = 0 on every sea mesh) has no seam by construction (one material, one vertex pattern). vy28 put its
  floor 1 m under the surface while the tile water at the seam (z -500, seabed flat y 0.0 on 05_01..09_01) is 27 m
  deep -> a tint step is likely there; vy65-sea-floor-matched puts the floor at y 0.0 = same depth across the seam.

## Depth-only passes = shadow cascades (VQ: maxShadowCascades 3, 1024)
- Stock casters: visible rows CastShadow 0; Shadow rows 1 (ground blocks EnableOccluder 1, plants 0); grass/flower
  models without a Shadow row cast nothing; CombineLOD never. No per-object or config shadow distance exists.
- Our court detail (p1_vwr0401/0501): plants 0 (= stock); cliffs visible 0 + Shadow 1 (= stock); pebble rocks
  (r 0.8-2.3 m) visible 1 + Shadow 1 (vy50 sets visible 0); tree bushtree02 visible rows 1 (no Shadow row); cave01
  7 visible rows 1; fences/lighthouse door visible 1. SV Shadow rows carry no EnableOccluder (stock sets it).
- vy66-shadow-detail (built, 31 files, all Paldea models): stock rule + small detail (r < 2.5 m, not trees) Shadow rows
  off; trees, big rocks, cliffs, structures keep casting. vy50 already covers the forced vwr0401 rows.
- Caveat: these casters total ~190 placements at the court, x 3 cascades ~ 570; VQ's forced growth (+~1,130 in pass A)
  is larger, so something else also casts there; 83dbg's per-draw dump decides (inference).
