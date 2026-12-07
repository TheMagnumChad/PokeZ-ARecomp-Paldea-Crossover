# W4D: Kitakami and Blueberry's Terarium as streamed worlds (Claude child, 2026-11-30)

Code: `W4D_dlc_world.py`. Plans: `W4D_p1_dlc1_plan.json`, `W4D_p1_dlc2_plan.json`. All work so far is static. No game was launched, nothing was compiled, no lock was taken, no D: staging was written, and no commits were made.

Each DLC region becomes one Z-A area, built exactly like seamless Paldea (`W4_streaming.md`). Claude-2's modules are imported and pointed at the region at runtime (`configure()`). No `W4_*.py` file was edited.

| | Kitakami `p1_dlc1` | Blueberry's Terarium `p1_dlc2` |
|---|---|---|
| tiles | `10_00..13_03` (Violet field_1) | `20_00..23_03` (Violet field_2) |
| streamed tile blocks | 16 (box: tile ± 600, unload +40; CombineLOD → `field_graphic/p1/p1_dlc1_lod_tile_XXYY`) | 16 (`p1_dlc2_lod_tile_XXYY`) |
| tile part content | terrain colliders, Violet-layer blend ground, plants, the cell's `ter_XX_YY_streaming_s/_m` (AQ) | same |
| place parts (box = AQ area AABB + 500) | `k10` Mossui Town (`town_t10_field` s/m), `ksl` Kitakami Hall (`town_sl_field` s/m) | `bcy` Central Plaza (`town_city_field` s/m), `bc1` Chargestone Cavern (`cave_01` m), `bc2` Torchlit Labyrinth (`cave_02` s/m) |
| far set, always loaded (`kfr` / `bfr`) | `dlc1_resident`, 13 `ter_*_l/_xl`, town `l` | `dlc2_resident` (dome frame, perimeter, water, outside ground), 21 `ter_*_l/_xl`, cave `l`, `town_city_field_streaming_xl` |
| ground layers | `terrain_splat_tex_1`, **31** layers → `field_graphic/p1/p1_k1/` | `terrain_splat_tex_2`, **40** layers → `field_graphic/p1/p1_b2/` |
| window | at most 9 tiles; neighbour ready 350 units before its edge | same |
| colliders loaded at once (estimate until staged) | ≤ 8,100 (limit 18,000) | ≤ 8,400 |

Every one of AQ's 52 + 63 donor scenes is assigned to exactly one part; none is unclassified.

## Why the parts are cut this way
- **No transitions inside a region.** The towns, Kitakami Hall, Timeless Woods, the four biomes, Central Plaza and both caves are all in SV's single outdoor field (`unity_output_1/_2`), so here they all stream inside one area. Chargestone and Torchlit are `cave_0N_field` streaming scenes, not rooms.
- **Natural LOD with no cutoffs.**
  - Terrain: each tile has its own LOD mesh (`W4_lod`, skirt, splat-baked albedo from the DLC layer means). At most 9 tiles are at full detail, and the rest of the 2 km grid is LOD.
  - Objects: SV loads the `l` band at 1870 units and `xl` at 3135. Either radius covers a whole 2000 × 2000 grid, so in SV these are effectively resident. Keeping them resident here keeps Oni Mountain, the dome, town silhouettes and cliff landmarks on the horizon with no pop-in.
  - Towns and caves load 500 units outside their collision AABB (SV's `m` band is 660).
- **Real textures.** The DLC tile materials point to their own arrays (`../../terrain_splat_tex_1/…` and `_2`), not Paldea's 60-layer set. Using Paldea's layers would have textured Kitakami with the wrong ground.
  - `configure()` sets `W4_ground_blend`'s layer set, count and folder, and rewrites `material_row`'s `../p1_tl/` to `../p1_k1/` or `../p1_b2/`.
  - Dry build check (in memory, 0.55 GB peak): 12_01 uses 17 layers and 25 parts at most; 12_03 (Timeless Woods) has LOD mean colour dark green (40, 63, 37); 20_02 (Polar) is bluish-white (120, 132, 142); 22_02 is sandy green.
  - Every sub-mesh stays under 21k vertices (16-bit indices).
- **Town stall fix carried over.** Place parts use `W4_PLACE_COL=za` and `W4_ANIM_COMPANIONS=1`, with `.tracm`/`.tranm` clips (the hs1c result).

## Start points (all grounded: above the floor and flat over 9 × 9 texels)

| region | use | position (x, y, z) | why |
|---|---|---|---|
| Kitakami | entry / edge run | 1016.15, 100.23, −340.82 (tile 12_00) | SV's `su1_bus_stop` anchor. Terrain 98.73 vs SV 98.92. The lowest point within 40 units is 98.15, so this is not a basin or seabed. |
| Kitakami | Mossui in view | 1068.91, 104.22, −415.31 | 60 units outside the Mossui AABB, toward the bus stop |
| Kitakami | Timeless Woods in view | 1288.81, 204.22, −1321.98 | 60 units outside the woods AABB, toward the region centre |
| Kitakami | horizon | 982.93, 450.01, −1026.37 | `su1_s2_sub_042_terasuike` (Crystal Pool on Oni Mountain). Terrain matches SV's y. |
| Blueberry | entry / edge run | 1577.30, 151.56, −439.75 (tile 23_00) | SV's `su2_biodome_enter`. Terrain 150.06 vs SV 150.24. |
| Blueberry | Central Plaza in view | 1122.45, 180.99, −895.65 | 60 units outside the plaza AABB, toward the entrance |
| Blueberry | horizon | 339.84, 422.51, −1035.16 | Polar Biome: the flattest ground above 400 (the 460 peak is a spike) |

The floors are Kitakami 96 (its lowest tiles reach 93.6) and Blueberry 100 (the Terarium sea and the outside are at 0). SV's sea and water surfaces are still a separate item (`CLAUDE-2-HANDOFF` 03:55 note). Blueberry's resident scene carries its water, which is staged here.

## Travel entry points (for the W1 fly rows and W7 arrival flags)
- **Into Kitakami:** SV arrives by bus at `su1_bus_stop` (`field_main` resident map_change anchor).
  - The W7 arrival is an area switch to `p1_dlc1` with that travel position. It is also the registry default start.
  - The other resident anchors are `su1_pokecen` (1151.4, 110.1, −506.7, Mossui), `su1_side02_fieldwork` (1608.7, 159.4, −1519.5) and `su1_s2_sub_042_terasuike` (983.0, 448.5, −1026.4).
  - Rooms: `a_t10_i01` (Community Center door in Mossui) and `a_sch_1_dorm01`. These keep a fade.
- **Into Blueberry:** SV arrives in the Academy entrance room `a_sch_2_entrance01` (room frame). It then enters the Terarium at `su2_biodome_enter`.
  - Until the room importer stages the entrance room, the W7 arrival goes straight to `p1_dlc2` at that anchor (the registry default).
  - Rooms (fades): cafeteria, shop, two classrooms, three dorms, and the League Club Room (one variant at a time, per AQ).
- **Leaving either region:** the fly menu or story travel back to `p1_wrld`. A region edge never triggers it.
- Do not use Blueberry's `su2_town_11` fly point: it is 142 units below the terrain (AI).

## Run order (lead; all hidden, muted, on a private save copy, through the ordinary lock)
1. **`unified-za-w4d-k1-st01-spec.json`**: a static slot job, heavy (D: writes for the 16 tile colliders, 31 layers, 19 parts; estimate a few hundred MB). It is resumable, with one watched child per step under a 2 GB cap. If a part reports failure or the slot ends, rerun the same spec.
   - **If a part is killed at 2 GB**, rerun with `W4D_RAM_CAP_GB=4`, the cap the Paldea parts used.
2. **`unified-za-w4d-k1-edge-a01`**: bus stop, 60 s dash, Save. 13 captures, stop 9800, 1500 s.
3. **`unified-za-w4d-k1-mossui-a01`**: Mossui in view. After dawn, 8 × 45° yaw with no pitch input, then a walk. 15 captures, stop 12800, 1800 s.
4. **`unified-za-w4d-k1-woods-a01`**: Timeless Woods in view, same pattern.
5. **`unified-za-w4d-k1-hzn-a01`**: Crystal Pool horizon, same pattern.
6. **`unified-za-w4d-b2-st01-spec.json`**: the same job for Blueberry (40 layers, 20 parts).
7. **`unified-za-w4d-b2-edge-a01`**, **`unified-za-w4d-b2-plaza-a01`**, **`unified-za-w4d-b2-hzn-a01`**.

**Pass criteria (from the spec purposes):**
- Field control.
- Textured ground, not the seabed.
- No stall or fall at a tile edge; the neighbour `p1_g*` is read before the crossing.
- The place renders with materials and animation.
- LOD and the far set reach the horizon with no tile edges, holes or sky blocks.
- Save keeps the area.

**Restage fallbacks:**
- If the horizon shows a missing or fighting LOD, restage with `--lod under`. Parts are reused; only the blocks and root change.
- If `za` place collision misbehaves, restage with `--col swap` (delete `parts/<place>` first).

## Open points (not verified natively)
- **Assumptions carried from Paldea** (the Paldea `ws-*` runs decide them): the streaming box is a half extent, and CombineLOD hides while the group is loaded.
- **SV clods are missing.** SV's `ter_*_clod*` and town `clod_far` models are not in AQ's donor list, because the W4 filter drops CLOD wrappers. Far silhouettes therefore come from the resident `l`/`xl` objects, not clods. Add clods once Paldea's clod step lands.
- **Stock switches and scripted roots** dropped by the W4 filter (AQ open list) are still missing, e.g. the Terarium's conditional objects.
- **Sky.** The sky donor is the stock W4 sky. The Terarium dome interior needs its own look check on `b2-hzn`.
- **Staged moves:** staging moves an earlier single-scene `p1_dlcN` (from `W4_dlc_stage.py`, if staged) to `p1_dlcN-monolith-01`. `W4_registry_all.py` runs at the end as a non-fatal step.

## Visual review of the a01 runs (W4V child, 2026-11-30; note added from the W4V side, no W4D code changed)

All seven a01 runs passed technically (loaded, streamed, captured). Against the visual bar, none passes yet. Frames: `unified-za-qa/w4d-*-a01/data/build/frames`.

- **k1-mossui: pass on structure.** f9870 shows terraced fields, stone walls, trees, poles and mountains in the right place.
  - **Water is opaque brown-red.** Violet's raw `Water` rows keep CategoryLabel 3 and lack Z-A's `ReflectionPlaneHeightId`. Fix: the W4V `wmat` layer patches them in the composed area `p1_dlv1`/`p1_dlv2` (W4D stage untouched); verify with `w4v-k1-mossui-b01`.
  - The player stands on the river: W4D converted the water colliders to solid blocks.
- **Walk-through SV rock and cliff meshes (Kitakami and Terarium).** The dark green/black striped cliff faces (mossui f9510/f10230/f11310) and the diagonal see-through stripes on the Terarium rocks (b2-plaza f10590/f11670/f12000) are Z-A's camera-occlusion dither, not z-fighting. The player walks on the heightfield *inside* the SV rock mesh, so the rock sits between camera and player and fades; buildings behind it show through. In SV the player walks on top of these rocks.
  - Next step (W4D): check that `ground_un_dlc*_rock*` / `cliff_outside*` (`Standard` / `BGLayerDepthFade`) carry converted colliders in the tile parts and that their top surface is above the heightfield.
- **k1-woods: fail.** The player is surrounded by huge flat-colour boxes (orange/blue/purple/white, no texture), from start to end.
  - Every staged material has its textures, so these are not missing textures.
  - Prime suspects are SV helper meshes imported as visible geometry: `Unlit` cave cover meshes (`*_covermesh`, 10 rows) and `BGTransparent` `fade_inside_mat` camera-fade volumes (12 rows).
  - Test: restage the woods place with `W4_PLACE_DROP='covermesh|fade_inside'`, or a shader filter on Unlit/BGTransparent helper rows.
- **k1-hzn (Crystal Pool):**
  - Rock ground, bridge and crystals are good.
  - The pool reads dark green; recheck after wmat.
  - Grass patches are flat bright green with no texture detail. Suspect the `p1_k1` layer set: check layer albedo/scale for the grass indices.
  - f12600: the camera is inside a rock with stretched textures (same walk-through cause).
- **b2-hzn (Polar Biome):** the dome ribs and the far Terarium look right, but the snow ground is flat dark blue with no snow texture. Suspect the `p1_b2` layer set or scale (same check as k1).
- **b2-edge / k1-edge:**
  - Stripe moiré on slopes (dither as above, or heightfield vs SV cliff mesh).
  - b2-edge f8800–9600 are menu/save frames, so they show no world after dawn.
- **Night-to-dawn transition** shows "Battle Zone deactivated" banners; harmless (the stock save's zone state).

## Fixes for the W4V review: versioned stages `p1_dk1b` / `p1_db2b` (W4D child, 2026-11-30, static only)

Code: `W4D_fixes.py` (fixes and dry check), `W4D_probe.py` (read-only census), `W4D_euler.py` (Euler-order probe), and hooks in `W4D_dlc_world.py`. These are new area ids, so the sealed `p1_dlc1` / `p1_dlc2` stages are untouched. Claude-2's and W4V's modules are only patched at runtime inside the W4D staging child. No game was launched, nothing was compiled, no lock was taken, no D: staging was written (dry runs stub every write), and no commits were made.

### Causes found (static evidence) and fixes

1. **"Walking inside SV rocks" has two causes. Missing colliders is not one of them.**
   - **Collider check.** Every rock/cliff root in the tile parts carries its collider. The converted world AABB matches the model AABB (12_00: 24/24). Triangle winding faces up, the same as the working terrain colliders.
   - **(a) Starts under rock skins.** The starts came from the heightfield only. SV rock and cliff colliders are one-sided skins lying over the heightfield, so a player spawned below one walks around inside the rock. Vertical-ray check against the converted colliders:
     - woods start: 30.0 units under `ground_un_dlc1_cliff24_04`
     - Polar: 5.2 under `ground_un_dlc2_n_cliff51_04`
     - plaza: 0.25 under `ground_un_dlc2_s_cliff03`
     - Kitakami entry, Crystal Pool, Mossui and the Blueberry entry are clear.
     - **Fix:** `W4D_fixes.support/clear`. A start must have no SV surface over its footprint between ground + 0.3 and ground + 60; anything higher is the Terarium world-end ceiling.
       - View points walk outward (to 300 units) and sideways (±60) until they are clear.
       - Fixed anchors search within 40 units; failing that, they are lifted onto the surface.
     - **New starts:**
       - Mossui: (1052.58, 114.905, −426.87)
       - woods: (1333.47, 208.977, −1281.91)
       - plaza: (1136.61, 177.269, −909.77)
       - Polar: lifted onto `n_cliff51_04` at (339.84, 426.866, −1035.16)
   - **(b) Depth-fade dither.** SV rock, cliff and floor materials are `BGLayerDepthFade` / `DepthFade` with `EnableDepthFade True` and `DepthFadeDistance 0.5`. Z-A draws that fade as dither, so surfaces within 0.5 units of the terrain or another mesh turn into stripes and see-through patches. This explains frames that camera occlusion can't:
     - b2-plaza f10590: the floor under the standing player is striped.
     - mossui f12300: a far cliff top against the sky is dithered.
     - **Fix:** `W4D_DEPTHFADE=dist` (default). `DepthFadeDistance` becomes 0.02, the same shader permutation. Bisect variants: `off` (`EnableDepthFade False`) and `keep`. `Water` rows keep their own shore fade.
   - **Residual, not fixed.** The Euler order for multi-axis rotations is still unverified (`W4_collider_convert` assumes Rz·Ry·Rx). Kitakami `cliff_outside*` roots carry rx/rz of about 0.1 next to ry ≈ π. A heightfield-fit test (`W4D_euler.py`) could not tell the orders apart, because the cliffs sit 40–70 % below the heightfield whichever order is used. If a cliff still lets the player in after this stage, that is the next suspect.
2. **k1-woods boxes: SV camera-fade helper volumes rendered as solid geometry.**
   - `ground_un_dlc1_area05_cave01_fade_outside_mesh` (`BGTransparent`, 254 × 160 × 251 units, x 1148–1403, z −1178…−927) sits beside the woods.
   - `area06_cave01_fade_outside_mesh` (54 × 157 × 135) sits beside Crystal Pool.
   - The far sets also hold 18 small cave-mouth volumes per region.
   - The cave models carry `fade_inside_mat` and `*_covermesh` rows.
   - **Fix:**
     - Roots with a `*_fade_outside_mesh` model are dropped (`W4_PLACE_DROP`; Kitakami far set: 20 roots).
     - The `fade_inside_mat` / `fade_outside_mat` / `*_covermesh` rows become an invisible Shadow row (Violet's own `Shadow` row with `CastShadow` 0).
     - `Unlit` Crystal Pool crystals are real art and are kept.
3. **Flat DLC ground: no wiring fault.**
   - **What was checked:**
     - The splat ids are in range: Kitakami uses 2–28 of 31, Polar uses 32–39 of 40.
     - Every global scale is 5, so Tiling is 1.0.
     - Tile rows point at `../p1_k1/` and `../p1_b2/`.
     - The staged layer files are distinct.
   - **The flatness is mostly SV's own data plus two missing pieces:**
     - **The SV layers are flat.** The snow layers (32/33) have colour std 2.7 and normal std 5. The Kitakami grass layer 2 is dark green (29, 92, 25) with std 6.
     - **SV's procedural grass is not ported.** In SV, that ground is covered by grass driven by each tile's `ter_XX_YY_detailmap_0..2.trtbf` and the `plants_me_*main_grass*` models listed in `ter_XX_YY.trtrr`. No W4 module reads detailmaps. This is a new item, probably W4V's detail layer.
     - **The teal grade.** The scene light/grade tint W4V is bisecting (`w4v-gnd-*`) also darkens the snow.
   - Nothing changed in this pass.
4. **DLC water was solid.**
   - `W4_PLACE_COL=za` had turned every SV water collider into a terrain-type block:
     - Kitakami: `objects_un_dlc1_water01` plus the Crystal Pool and area05/07 ponds (`streaming_l`).
     - Blueberry: `water01_s/e/w`, `sea01_n/e` and the Central Plaza fountain.
   - **Fix:**
     - Water colliders are converted separately, keeping SV's surface name per triangle. Multi-attribute files are classified by the nearest render material. Violet names these rows `objects_un_temporary_sea01_<kind>`, so `river`/`waterfall` are matched before `sea`.
     - They are served through Violet's own water `CollisionComponent` payload (collision layer kept), in a streamed scene `p1_p<far>w` linked from the far block.
     - Block counts: Kitakami 145 kawa + 7 ike; Blueberry 80 ike + 64 kawa + 201 umi.
     - W4V's `wmat` patch (Z-A canal form) is applied to the raw `Water` rows, so the water is no longer opaque brown-red.
   - **For W4V:** `W4D_WATER=drop` drops the raw water roots instead, so W4V's full water layer can compose on top. W4V's `sources()` only lists the resident scenes, so it would miss the area05/06/07 ponds.

### Static checks (all ≤ 0.64 GB peak)
- `W4D_dlc_world.py --check p1_dk1b|p1_db2b`: no problems, no Z-A overlap, no Paldea name clash.
- `W4D_fixes.py --check` on both regions: material rows after the fix, water blocks with exactly one SV surface name each, water scene round trip, starts.
- Dry `part()` runs with writes stubbed:
  - `ksl`: 3 depth-fade rows patched.
  - `kfr`: 20 helper roots dropped, 4 helper rows, 6 depth-fade rows, 10 water rows given wmat, 152 attr water blocks + water link; place blocks 2,724 → 2,592.
- `BF_spec_lint.py`: both slot specs OK. The run specs report only "missing overlay manifest" until staging (expected).
- **No rendered preview exists yet.** All of this is static, so the visual bar still has to be judged on the lead's frames against Violet.

### Run order (lead; hidden, muted, private save copy, ordinary lock)
1. `unified-za-w4d-k1b-st01-spec.json`: heavy static slot job (as k1-st01: 16 tiles + 3 parts + layers; reuses the staged terrain colliders), resumable, 3600 s.
2. `unified-za-w4d-k1b-mossui-a01-spec.json`
3. `unified-za-w4d-k1b-woods-a01-spec.json`
4. `unified-za-w4d-k1b-hzn-a01-spec.json` (Crystal Pool)
5. `unified-za-w4d-b2b-st01-spec.json`: the same job for Blueberry.
6. `unified-za-w4d-b2b-plaza-a01-spec.json`
7. `unified-za-w4d-b2b-hzn-a01-spec.json` (Polar)
8. Optional: `unified-za-w4d-k1b-edge-a01` and `-b2b-edge-a01`.

**Pass criteria:**
- No stripe or see-through on rock, cliff or floor surfaces.
- No flat-colour boxes in the woods.
- The player stands on rocks, not inside them.
- Water is not brown-red and the player does not stand on it. Swim needs W8.
- **Bisect if stripes remain:** restage with `W4D_DEPTHFADE=off`. Delete `STAGING/p1_dk1b/parts/<key>` for the affected parts first, or use a new id.
