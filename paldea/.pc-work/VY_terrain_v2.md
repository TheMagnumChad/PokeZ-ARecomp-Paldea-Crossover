# VY: "terrain v2" rollout plan (static, 2026-12-04). Mount order = list order (later wins); check with VY_layer_collide.py.

| # | layer | scope now | all-tiles action | disk |
|---|---|---|---|---|
| 1 | vy7 layers (unique ground texture names) | all | as is | 81 MB |
| 2 | vy13 env (BC3 light on p1_wrlv) | all (one area row) | as is | 1 MB |
| 3 | cliffs opaque | vy17 = court (70 mats) | vy32's global cliff rule (604 mats) replaces vy17 | ~10 MB |
| 4 | ground: vy54 tile meshes + vy56 8-bit colour | all 74 tiles | as is (vy56 replaces vy54's first-sub-mesh files; vy54 keeps the empty subs + tile material) | ~1.1 GB |
| 5 | sea: vy28 floor OR vy30 vertex G | all | pick by 85c2/86c2 | 8 MB / 32 KB |
| 6 | vy48 Mesagoza once (rebuilt on vy-overlay) | all + DLC scenes | as is | 292 MB |
| 7 | vy42 ground refs (68 models + 32 .trins) | all | as is | 153 MB |
| 8 | vy58 materials (placeholders + dedupe + cliffs re-applied) | all terrain_model | recompose on step 3's global cliffs instead of vy17 | 13 MB |
| 9 | vy50 shadow proxy, vy47 grass distance | all | as is | ~10 MB |
| 10 | vy33 LOD restore | court (25 models) | run VY_dlc_models.lod_rule over every terrain_model .trmdl (size rule in one place) | <1 MB |
| 11 | vy59 grass cells (W4V_GRASS_CELLS=16) | court (2 tiles) | W4V --build with W4V_GRASS_CELLS=16 into a NEW layer dir (W4V's resumable slot job; it rebuilds every tile's l-scene groups) | ~1.1 GB (replaces the 1.1 GB 8x8 grass) |
| 12 | vy29 court paint, vy31 glass | single assets | as is | 22 MB |
| 13 | far ground (vy51: ground box 350) | court 3x3 l-scenes | needs the box rule applied to every tile's l-scene (same as #11's l-scene pass) | <5 MB |

Court-only today: vy17 (-> #3), vy27 (superseded by #4), vy33 (#10), vy59 (#11), vy5 res / split-res / vy51 (court l-scenes).
Total v2 on disk ~2.9 GB (ground 1.1 + grass 1.1 + Mesagoza 0.3 + refs 0.15 + rest ~0.15), replacing ~2.5 GB of v1 ground/grass.
Build time (this PC, static): ground chain (vy32 4 min, vy49/vy54 ~15 min, vy56 ~10 min), vy48 5 min, vy58 ~15 min,
LOD rule ~2 min, W4V grass 16x16 all 71 tiles ~1-2 h (slot job), l-scene pass ~10 min: about 2.5 h, mostly grass.
Open before rollout: vy54's 15 empty sub-mesh models per tile (85c2 must show full ground, no stall); sea choice.

## Correction (2026-12-04): SV template placements missing from the port
- Missing: 113 placements on terrain tile scenes (W4's tile converter drops ObjectTemplate and scripted roots; fix =
  vy67 route / vy68 all tiles) + 20 in Mesagoza's area stage p1_msc1 (3 Pokemon Centers with machines, 4 gimmicks,
  13 combined-LOD roots that the clod layer already places; fix = vy71 job).
- NOT missing: towns. W4Town_towns.transform already promotes ObjectTemplates (181 promoted, 0 models lost). The
  earlier "227 dropped in towns" applied the tile filter to town scenes and was WRONG; do not use it.

## Build order: shared always-loaded bk files (2026-12-04)
- bk0402: vy71 (Mesagoza templates, links p1_vwrc01t) FIRST, then vy73 (Los Platos smoke). VY_ambient_fx_towns.py
  reads vy71's built bk0402 if present; if vy73 was built before vy71, delete private/vy73-ambient-fx-towns-01 and
  rebuild it (`VY_ambient_fx_towns.py --build <dir>`). Mount vy73 after vy71 (VY_layer_collide4).
- bk0401: vy64 then vy72 / vy72-02 (one of the two, not both).
