# VY: Kitakami and Blueberry: what exists, and what mounting each takes (2026-12-04, static inventory, nothing built)

Kitakami = `p1_dlc1`, Violet field_1, tiles 10_00..13_03 (2 km grid). Blueberry's Terarium = `p1_dlc2`, field_2, tiles 20_00..23_03.
Shared build today: the store holds Paldea only (`violet-station-assets@9e28c73ca8`: p1_g/wwr/vwr/cwr/qwr scenes, no
su1/su2 content). The registry store `academy-area-registry@f007e02aeb` has only `p1_wrlv` and `p1_ekhm`. XT's finding holds.

## Inventory

| item | Kitakami | Blueberry | where | state |
|---|---|---|---|---|
| design | W4D_dlc_world.md, W4D2_dlc_parity.md | same | .pc-work | done (static) |
| plans | W4D_p1_dlc1_plan.json | W4D_p1_dlc2_plan.json | .pc-work | done |
| monolith stage (W4D a01) | p1_dlc1: 974 MB, 28,572 files, 19 blocks, 20,530 colliders, 256 ground sub-meshes | p1_dlc2: 863 MB, 20 blocks, 22,660 colliders | private/claude2/w4-staging | staged 11-30, `native_load_verified: false` |
| versioned base (W4V review fixes) | p1_dk1b | p1_db2b | W4D_fixes.py | NOT staged |
| parity composition (lod, clod, w4c holes, grass, wmat) | p1_dk1v | p1_db2v | W4D2_dlc_parity.py | NOT staged; cover indexes only (index-dlc1 32 MB, index-dlc2 30 MB) |
| per-tile test areas | p1_t10_00..13_03 (109 MB) | p1_t20_00..23_03 (107 MB) | w4-staging | staged, test fixtures only, not needed |
| registry rows | own copy in p1_dlc1/overlay (sha a7e1fa7e) | own copy in p1_dlc2/overlay (sha 1999ca30) | each stage's overlay | two separate registries, each one-area; `_registry-all` (20 areas) has NEITHER |
| ground layer textures | 31 layers in p1_k1/ (93 BNTX) | 40 layers in p1_b2/ | stage overlay | every file's internal name is `t1_g_ground01_*`: the collision that made Paldea one colour before vy7 |
| fly rows | 11 | 17 | private/chatgpt/SP/fly-02 (fly-03 newer), 256 KB | built, not merged (W21 step sn-fly optional) |
| map atlas + sp-map module | ymap_ter_dlc1 | ymap_ter_dlc2 | SP/map-dlc-01, 18 MB; SP_map_host.c (LARECOMP_SP_MAP) | built; host part proposed in mh-52 |
| light profile | none of its own | none | BC3 binding (VY_env) is p1_wrlv only | BC6 dawn/dusk gate already covers any bound p1_* area |
| spawns | pokedata_su1 | pokedata_su2 | W5D / W21 step w5d-dlc-spawns | in the release pipeline, not in the shared build |
| water/sea surfaces | Kitakami water | Terarium sea at y 0, sea01_n/e, water01_*, water_outside01 | W4D open point | not imported (W4D2 holes leave the sea floor open) |
| entry route | SV: cutscene group travel (BZ_transitions census) | SV: room/cutscene | BZ_transitions.py | no Z-A route; arrival is by start point only (W4D starts: Kitakami 4, Blueberry 3) |
| release installer | W21 steps w4d-dlc1, w4d2-parity | w4d-dlc2, w4d2-parity | W21_steps.json | listed; never installed into the shared test build |

## Ordered steps to mount (each region; same order for both)
1. Stage the current base: `W4D_dlc_world.py --stage p1_dk1b` / `p1_db2b` (slot job `unified-za-w4d2-k1-stack-st01` /
   `-b2-stack-st01`, 3600 s, resumable). Estimate ~1 GB each (monolith sizes 974 / 863 MB).
2. Compose parity layers (same job, step 2): lod, clod, w4c holes, grass, wmat -> `p1_dk1v` / `p1_db2v`. +~0.1 GB each
   (index sizes 32/30 MB + LOD/CLOD tiles). Paldea's grass density lesson applies (XP's xp-gb cuts): check instance counts.
3. Unique layer texture names (VY_tex_names rule, new prefix `p1_k1_layerNN_*` / `p1_b2_layerNN_*`; 93 + 120 files, same
   size). Without it the whole region draws one ground texture.
4. Terrain region rule (VY_terrain_all) pointed at the DLC layer set (W4D's `configure()` swaps splat_tex_1/_2 and the
   p1_k1/p1_b2 folders): soft blend + per-tile merge + box-UV + opaque cliffs. ~18 MB per tile x 16 = ~0.3 GB each.
   Needs a `--region` switch in a new copy of VY_terrain_all (globals currently Paldea's).
5. One merged registry: p1_wrlv + p1_ekhm + p1_dlc1 + p1_dlc2 rows (W4_registry_all over the store registry, not the
   two per-stage copies), with the BC3 light selector on each new row (VY_env/BC3_assets.registry_with_light per area).
   56 KB. Then a new `academy-area-registry@<sha>` store entry; every spec mounting the old one must move with it.
6. Store entries: `p1_dk1v@<sha>`, `p1_db2v@<sha>` as their own store items (the stage overlays currently write into
   `mods/violet-station-assets/`, the Paldea store's name: give them their own mod name so they do not shadow it).
7. Water: import the DLC sea/water surfaces (Terarium sea at y 0 is open water over holed tiles) and apply the
   OCEAN rule (85c/86c winner). Not built; size small (scene + a few models).
8. Fly rows + map: merge SP fly-03 rows (Kitakami 11, Blueberry 17) and map-dlc-01 atlases; sp-map host module (mh-52).
9. Spawns: W5D DLC spawn tables (W21 w5d-dlc-spawns) into the shared build.
10. Native proof, hidden/muted, private save copy: arrival at each W4D start point (Mossui; Crystal Pool; Polar; Canyon),
    load completes (no hang at the ~600 MB load budget: DLC far sets are always-loaded, check WH trace), walk, Save.
11. Entry route: a Z-A travel row or arrival flag into p1_dlc1/2 (W7 FSYS_YMAP_FLY_SU1_*/SU2_* exist) instead of a
    start-point-only test.

Total added to the shared build, both regions: ~2.3-2.6 GB (bases ~1.9 GB, parity ~0.2 GB, terrain rule ~0.6 GB if it
replaces the base ground in place: then ~2.0 GB), plus registry/fly/map < 20 MB.
Risks: load budget (always-loaded far sets: kfr 13 + bfr 21 l/xl scenes), collider count per window (<= 8,400 of
18,000 estimated, not measured), and the texture-name collision (step 3) which every staged DLC layer has today.

## Done 2026-12-04 (static, unmounted)
- Texture names: Blueberry has the same collision (40 layers x alb/nrm/orh = 120 files, all `t1_g_ground01_*`), and both
  regions' 16 LOD tiles carry `a_sch_studio01_wall_*` (80 files each). `VY_dlc_tex_names.py --check` -> vy36-dlc1-tex
  (173 files, 25 MB: p1_k1_layerNN_E, a_sch_lodtXXYY_wall_E) and vy37-dlc2-tex (200 files, 30 MB: p1_b2_layerNN_E).
- Terrain rule: `VY_terrain_dlc.py` (VY_terrain_all's step + W4D configure()) -> vy34-dlc1-terrain (16 tiles, 1,234 files,
  285 MB; boundary vertices 6.73% -> 4.40%, steep tris 657k = 7.8%, 3-layer corners 1,532, cliff materials 210 of 561)
  and vy35-dlc2-terrain (16 tiles, 1,213 files, 284 MB; 9.86% -> 5.19%, 502k = 6.0%, 3,507, 189 of 519). No tile flagged;
  no boundary rose. preview.png in each.

## Region-specific flags (terrain)
- Kitakami terraces (11_00 top right): paddy borders are SV splat edges ~10 m apart; the 1.5 m blur keeps them (preview).
  Apple orchards are object scenes, not ground: the rule does not touch them.
- Blueberry domes, dome frame, ceiling and sky are models in dlc2_resident, not heightfield: untouched. The outside of
  the dome (grey arc on 20_01/20_02/21_00) and the Terarium sea at y 0 are heightfield that SV HOLES (W4D2 w4c).
  Underwater/indoor: cave floors under lids (Chargestone, Torchlit, Kitakami area05 cave 12_02) and the outside sea
  are holed only by W4D2's w4c step, which replaces only bytes matching the staged ground. Order: vy34/35 must become
  the ground w4c reads (run w4c after the rule), or w4c refuses every tile and the sea/caves stay capped.
- 68 models referenced by both stages' scenes exist in neither stage nor store (e.g. region00_cliff14_02): those
  objects draw nothing today.
- The stages kept SV's LOD levels on 12 (Kitakami) / 5 (Blueberry) shared models that the Paldea store has pinned
  (W4P2 lod_pin): whichever mounts last decides those models' LOD for Paldea too.

## Merged area registry (design)
- Tool exists: `W4_registry_all.py` = the original 125 Z-A rows + one outdoor row per staged area, cloned from the
  Lumiose field row (row 29), only areaName / scenePath / subAreaName / defaultStartPosition replaced. HB's release
  selection already names p1_wrlv + Mesagoza p1_msc1 + Area Zero p1_az0b + the DLC fields.
- Rows: 125 stock + p1_wrlv + p1_ekhm (both in today's store registry, 53,028 B) + p1_dlc1 + p1_dlc2 (or p1_dk1v /
  p1_db2v once staged: the row's scenePath must be the staged root `world/ik_scene/field/area/<id>_/<id>.trscn`).
  Keys per new row: areaName, scenePath, subAreaName PLACENAME_p1_dlc1|2, defaultStartPosition = the stage's start
  (Kitakami 4 starts, Blueberry 3; W4D summaries). Est. ~56 KB (registry-all with 20 areas is 56,404 B).
- Light: then `BC3_assets.registry_with_light(body, area)` for p1_wrlv, p1_dlc1, p1_dlc2 (BC3 env_bc_wrld3, the same
  empty-selector / weather_table_main readback). No su1/su2 light is ported: Blueberry's indoor dome would want SV's
  own su2 env later. BC6's dawn/dusk gate already applies to any bound p1_* area.
- Replaces: the two one-area copies in p1_dlc1/2 overlay/mods/academy-area-registry (sha a7e1fa7e, 1999ca30), the
  registry file inside vy13-env (VY_env writes REG; it would keep only the .trlgt), and the store's
  academy-area-registry@f007e02aeb -> a new academy-area-registry@<sha>; every spec mounting the old one moves.
- Mod name: today each stage overlay writes mods/violet-station-assets (Paldea's store name) + mods/academy-area-registry.
  New: each region becomes its own store item `w4d-dlc1@<sha>` / `w4d-dlc2@<sha>` (romfs = the stage's
  violet-station-assets tree) minus the 644 / 183 files byte-identical to the Paldea store (terrain_model,
  glb_share_tex, tr_share_tex; 20 / 6 MB) and minus the 12 / 5 LOD-differing trmdl (decided by the converter fix).
  Sizes: Kitakami 27,432 files ~770 MB, Blueberry 28,449 ~779 MB; plus vy36/37 (25/30 MB) and vy34/35 (285/284 MB,
  replacing the stages' own 256 ground sub-meshes each, so net ~+30 MB each for the cliff materials).

## Round 2 (2026-12-04, static, unmounted)
- Holes (`VY_dlc_holes.py`; W4D2.hole_tile per tile, output dir redirected; my meshes cut in VY_ground_boxuv order):
  Kitakami vy39-dlc1-holes (40 MB): 16 tiles, 0 errors, 0 byte mismatches, 29 ground files cut, 617 collider-part files;
  12_02 cave 5,932 texels, 11_02 1,286, 13_01 556, 12_01 544, 10_02 391 ... (12 of 16 tiles). Blueberry vy40-dlc2-holes
  (62 MB): 16 tiles, 0 errors, 0 mismatches, 44 ground files, 1,155 collider-part files; Canyon 22_02 18,738, 21_00 4,444,
  21_01 4,382, 21_02 1,899 ... BUT the Terarium SEA is deliberately not cut: W4D2's DLC cover rule cuts a hole component
  only when >= 90 % of it has a solid up-facing surface under the lid (20_01's 81,278-texel sea: 9.2 %), so the
  outside/sea stays as heightfield at y 0 = the floor under the sea surfaces (which is what the water needs).
  Collider-part files are in `w4c-files/` in W4D2's layer layout (compose like W4D2's w4c layer).
- Models (`VY_dlc_models.py` -> vy38-dlc-models, 1,530 files, 146 MB): the 68 are ModelComponents of the W4 ground
  scenes p1_gXXYY (in all 32 DLC ground scenes AND 36 of Paldea's 100), never staged; all 68 resolved from the Violet copy
  via W4_area_import.closure (0 unresolved; 78 closure files already present skipped). LOD: 39 keep SV levels, 28 pinned;
  13 cliff materials opaque. The size rule lives in ONE function, `VY_dlc_models.lod_rule` (radius < 40 m: SV levels;
  else W4P2_fixes.lod_pin); at the source it should replace the plain lod_pin call in ID_poco/IG_poco's 'lod' step.
- Water (`VY_dlc_water.py`, constant = the CLI mode g0|floor): the water IS staged (far parts p1_pkfr / p1_pbfr):
  Kitakami 36 water meshes (rivers, deep river, lakes, cave water) all already G ~ 0 = no open-sea pattern, nothing to do;
  waterfalls excluded. Blueberry 40 meshes; open-sea (white) = sea01_n (2 meshes), water_outside01, plus cave water (G 139).
  vy41-dlc-water-g0: 3 files, 32 KB. vy41-dlc-water-floor: 22 files, 7.6 MB (floors 1 m under sea01_n + water_outside01,
  2 far-scene clones; cave water excluded). Pick with Paldea's 86c (g0) / 85c (floor) result.

## Entry routes
- SV: Kitakami = school trip, bus from the Academy to the Kitakami bus stop (`su1_bus_stop`, W4D entry; story gate:
  Teal Mask start). Blueberry = exchange program: arrive in the Blueberry Academy entrance room `a_sch_2_entrance01`,
  then the Terarium at `su2_biodome_enter` (story gate: Indigo Disk start). Afterwards both are Fly destinations.
- Catalogue: XG's travel.json (xg-travel-all-01) has 28 DLC rows (Kitakami 11, Blueberry 17) with jump keys, flags and
  arrival points, but they target area roots p1_dk1b / p1_db2b (not staged; `mounted_root: false`). Blueberry's
  "Entrance" row (0.04, 0.76, 31.87) is outside the DLC terrain grid (the academy room), not usable on a field-only stage.
- Smallest test entry on the Nemona runner (no story gate): one jump row each, retargeted to the staged roots:
  Kitakami `p1_fly_su1_busstop` -> p1_dlc1 at (1011.68, 99.68, -338.76) (flag FSYS_YMAP_FLY_SU1_BUSSTOP);
  Blueberry `p1_fly_s2_pc_01` Central Plaza -> p1_dlc2 at (991.15, 158.75, -975.66) (FSYS_YMAP_POKECEN_SU02; XG notes
  a structure landing: SV y 158.0 vs heightfield 150.9). Both need the merged registry (step 5) first, the flags set in
  the test save, and the row's area field = the staged root (p1_dlc1/2) until dk1b/db2b exist. W4D's ground-checked
  starts (Mossui view 1068.91, 104.22, -415.31; Plaza view 1122.45, 180.99, -895.65) are the fallback landing points.
