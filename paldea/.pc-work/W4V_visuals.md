# W4V: water, SV clods, tile detail and LOD fix for the streamed worlds (Claude child, 2026-11-30)

All of this is static: no game was launched, nothing was compiled, no lock was taken, no commits were made, and nothing was staged on D: except preview images and JSON dumps in `private/claude2/w4v/`.

Code:
- `W4V_layers.py` holds the shared plumbing: stage, apply and the collider window budget.
- `W4V_water.py`, `W4V_clod.py` and `W4V_detail.py` build the layers.
- `W4V_ground.py` is the ground-colour bisect.
- `W4V_specs.py` writes the specs.
- `W4V_probe.py` is a read-only game-file probe.

## Findings

1. **SV water is two resident models, not part of the terrain.**
   - Violet `field_main → resident_env → world_resident/outdoor_resident` holds:
     - `objects_un_sea01`: a flat plane at y = 27.0 over ±50 km, with 3 shapes: the main surface, the shoreline wave strips (wave01-04, vertex foam/alpha) and a second surface.
     - `objects_un_water01`: every Paldea lake, river, pool and waterfall (12 shapes, 8 materials).
   - Each has a `.trcol`: the sea has 18 flat triangles named `attr_mizu_umi`; water01 has 3,305 triangles named `attr_mizu_ike` / `attr_mizu_kawa`.
   - `t01_ocean_wave_far_1` (CLAUDE-2-HANDOFF) is an **audio emitter**, not the sea mesh.
   - Kitakami: `dlc1_resident → objects_un_dlc1_water01`. Terarium: `dlc2_resident →` sea01_e/_n, water01_w/_e/_s, water_outside01.
2. **Z-A's Lumiose canals use the same `Water` shader.**
   - Field-for-field the same schema: 51 float, 10 vec4 and 4 texture params. Z-A adds only `ReflectionPlaneHeightId`.
   - Violet's water textures have the same BNTX formats and sizes as Z-A's.
   - The water collider is a **surface** with a water collision layer (CollisionComponent bytes differ from building, area and ladder colliders) and an `attr_mizu_*` surface name. Z-A names its own surfaces the same way (`attr_ishidatami`, `attr_shiba`, …).
3. **The Poco start (2750, 2.86, −750) is 24 units under the sea surface.**
   - "Flat sand to the horizon" in ws-edge was the seabed.
   - With water in place, use a dry start. The beach at (2750.0, 30.065, −886.72) is computed by `W4V_specs.shore_point`.
   - The registry default (`W4_streamed_world.POCO_START`) should move as well; the lead or the owner should decide.
4. **W4 LOD in `combine` mode draws at the wrong place.**
   - Z-A's CombineLODEntity draws world-space models: the stock `t1_clod21_1` bounds are its city block, and the entity position is 0.
   - `W4_lod` writes LOD meshes relative to the tile corner, so all 100 LOD tiles draw stacked at the map origin.
   - That matches ws-ground-a01 f10700: the terrain stops in a flat line against the sky, with no distant land.
   - The `lod` layer rebuilds the same files in world space (geometry only; same paths).
5. **Paldea tile parts miss the tile's own Violet streaming scenes.**
   - W4 imports only the `.trtrr` tree instancers (6 roots on 05_01).
   - `ter_XX_YY_streaming_s` holds the grass sets `plants_un_main_grass_set01_01..03`, flowers, bushes and rocks.
   - `_m` holds SV's real cliff meshes (`ground_un_region00_cliff*`) and fences; `_l` holds landmarks (the lighthouse).
   - In total that is 220 scenes on 74 tiles and 659 instance buffers. This is the missing grass clutter and the faceted cliffs.
   - The `detail` layer adds them. 05_01 builds in 2 s with 24 roots, 287 files and 146 Z-A collider blocks.
   - The DLC tile parts already have their cells' s/m scenes (W4D).
6. **SV clods.**
   - Paldea: 241 models in 124 scenes, 78 families. All are `Standard` shader, one mesh each, 428k triangles in total; textures are only under `terrain_clod/`.
   - Kitakami: 74. Terarium: 83.
   - SV's CombineLOD has a different schema from Z-A's (per-object position, 680/620 switch, a stand-in list).
   - Near and far clods stand in for different object sets, so both are kept.
7. **Dark teal grass: not a texture-conversion error.**
   - Converted layers equal Violet's within 0.5/255.
   - In the frame, lit grass is red ×0.13–0.19, green ×0.87, blue ×1.1 of the texture, while skin and trees look normal. Something multiplies the ground albedo per channel.
   - Prime suspect is the vertex-colour encoding of `GroundVertexBlend3MT`. W4 writes (w, 0, 0, 1); Lumiose's 42-vertex sample has channel 1 == channel 2 and is non-zero.
   - The 4-run bisect (`W4V_ground.py`) settles it.
   - The splat at the junction is really about 90% grass layer 0, so "all grass" is correct.

## Layers (all optional; apply keeps a pristine snapshot in `w4-staging/<area>/w4v/_base`)

| layer | content | where it lives | switches |
|---|---|---|---|
| lod | the 100 LOD tiles in world space | replaces the staged `.trmsh/.trmbf/.trmdl` geometry | combine mode only |
| water | Violet triangles clipped per tile, with every attribute interpolated (no cracks, same pixels). Z-A `Water` rows carry Violet values and textures. | near model + attr colliders in part `p1_wwrXXYY` (tile group); far model (no wave strips) = extra CombineLOD in the tile block; far ocean (outside the grid) always loaded | `W4V_WATER_LOD=combine\|resident`, `W4V_WATER_COL=attr\|solid\|none`, `W4V_WATER_CATEGORY=za\|sv` |
| clod | SV clods baked to world space, rehomed to 59-character paths (stock payload patch) | one CombineLOD per clod in its tile block (towns: their `p1_bpTNN` block when staged); Mesagoza and unstaged towns are always-on carriers | `W4V_CLOD_LEVEL=near\|far\|both` |
| detail | tile `streaming_s/_m/_l` scenes | part `p1_vwrXXYY` in the tile group | `W4V_DETAIL_COL=za\|none` |

- **Sea colliders.** They exist only in 125-unit cells where the seabed is below the surface. 05_01 gets 61 blocks: 52 umi, 5 ike, 4 kawa.
- **Collider budget.** The apply step reports the worst 9-tile window including the layers. If it is over 18k, restage detail with `W4V_DETAIL_COL=none`.
- **DLC.**
  - Before applying, the DLC slot job rebuilds only W4D's far part with `W4_PLACE_DROP='objects_un_dlc[12]_(water|sea)'`, through W4D's own resumable stage.
  - Otherwise the raw water would draw twice, and its colliders would be walk-on solid blocks.

## Static visual check (my previews, against Violet's own data)

- **`private/claude2/w4v/prev_water_0501.png`** (Poco tile, top-down, shaded with Violet's own water parameters: BaseColor (0.10, 0.72, 0.94) α 0.65, absorption WaterFogColorNear × WaterFogPower over the real depth, opacity ramp 0.5–5.5):
  - Turquoise open sea, sandy shallows grading with depth, white surf on the beach from the wave strips, navy ponds, and the river mouth.
  - This is how Cabo Poco's coast looks in SV. Verdict: pass (static).
- **`prev_clod_poco.png`** (horizon from the Poco junction, yaw 200°):
  - Top: LOD only, with faceted vertical "curtain" cliffs (the f10700 look).
  - Bottom: with SV clods, real rock masses, crater walls and the Mesagoza silhouette.
  - Much closer to Violet's horizon. Verdict: pass (static).
  - Near tiles' clods are hidden in game, where the detail layer shows SV's own cliffs instead.
- **Side-by-side with Violet in game:** not possible here, because launching Violet is not allowed. The Violet references above are rebuilt from Violet's own data and parameters.
- **Not verified natively:**
  - several CombineLOD entities per block;
  - CombineLOD hiding when the group loads (as for W4);
  - whether Z-A's controller reacts to `attr_mizu_*` (swim / wade / stop). A fallback is planned for each:
    - `W4V_WATER_LOD=resident`
    - `W4V_WATER_COL=solid|none`
    - `W4V_CLOD_LEVEL=far`.

## Run order (lead; hidden, muted, private save copy, ordinary lock)

1. **`unified-za-w4v-gnd-st01-spec.json`**: slot job, about 4 × 60 MB of D: writes, 2400 s. It writes the 4 bisect specs.
2. **`w4v-gnd-ctl-a01`, `-grey-a01`, `-vc3-a01`, `-vc0-a01`** (8 captures, stop 10600, 1200 s each). Report the lit-grass RGB at f9060 against the texture (45, 123, 59).
   - `grey` stays grey → the problem is material, not light.
   - The variant that keeps the ratio names the encoding; then I patch `W4_ground_blend` and restage the ground.
3. **`unified-za-w4v-wrld-st01-spec.json`**: slot job, heavy and resumable. It stages lod, water, clod and detail for `p1_wrld`, applies them and writes the 4 run specs.
4. Paldea runs:
   - **`w4v-poco-shore-a01`**: Poco beach (2750, 30.07, −886.7). 16 captures, stop 13600, 1800 s.
   - **`w4v-lake-a01`**: largest lake, tile 02_07, shore (1362.6, 53.4, −3776.5).
   - **`w4v-hzn-clod-a01`**: highest point, 11 captures, stop 12000.
   - **`w4v-poco-ground-a01`**: same spot as ws-ground-a01, for comparison.
5. **`unified-za-w4v-dlc-st01-spec.json`**: run after `unified-za-w4d-k1-st01` / `-b2-st01`. Then **`w4v-k1-view-a01`** (Crystal Pool) and **`w4v-b2-view-a01`** (Terarium entry).
6. **After any W4 world restage**, rerun step 3 (apply re-snapshots automatically).

## Round b (2026-11-30, after the overnight runs)

### What happened
1. **Ground bisect.** ctl/vc3/vc0 rendered f9060 identically (to 0.1/255; region means fg 43/112/86, lit far slope 6/48/32).
   - The 16 ground `.trmbf` per variant did differ, so the **vertex colour does not tint the ground: ruled out**.
   - The albedo mip chain is correct at every level (layer 0 mean 45/123/59 from mip 0 down to 1×1).
   - Near lit ground is close to the texture (R×0.96, G×0.9, B×1.46). The red loss grows with distance and in shade, and the sky and haze are teal-green, so the suspect is now the **scene light / ambient / colour grade, not the material**.
   - grey-a01 never staged: the 256 px grey image did not match the 512 px albedo template. Fixed.
   - Round 2 adds `za_alb` (every layer = Z-A's own stock ground albedo) to show whether Z-A's own ground also turns teal here.
2. **`w4v-wrld-st01` damaged the sealed p1_wrld stage.**
   - Cause: the old `apply()` wrote the 74 layered block/root scenes (×2: logical + numbered) and the 300 world-space LOD files **into** `p1_wrld/overlay` before it raised on a duplicate asset. It also copied 19,074 layer files there.
   - The manifest was left unchanged, so every p1_wrld mount then failed "staged file changed" (W6C nemo/yng1, BJ poco-r01 root scene, all W4V runs).
   - The duplicate was 21 detail files byte-identical to W4's own staged plants; there were no differing duplicates.
   - **BD bd-poco-v01 is a separate cause.** BD's stage pins p1_wrld manifest `31406b…` (staged 00:02), but p1_wrld was restaged at 00:13 (`a106be…`). BD needs its own restage. The W13 stages pin `a106be…` and are fine after the restore.
3. **The water layer** crashed on tile 05_04, whose clipped groups were all empty (now skipped). Detail tile 04_03 failed because its three streaming scenes are empty (80 bytes, 0 objects); now skipped, with a per-band split kept as a fallback for real batch-limit hits.

### Fixes
- **`compose()` replaces `apply()`.** The base stage is only read and SHA-checked.
  - Output is a separate staged area: `p1_wrld→p1_wrlv`, `p1_dlc1→p1_dlv1`, `p1_dlc2→p1_dlv2`.
  - The new area has its own registry row (outdoor, canRide), a root scene relabelled with the base's block links (they resolve the same), its own manifest (`w4v.base_manifest_sha256`), and hard links for unchanged files.
  - It is built in `<id>.tmp` and then swapped in.
  - Duplicates: identical bytes keep the base file; differing bytes keep the base file and are listed in the manifest.
- **`restore(p1_wrld)`.** All 448 damaged files are recoverable from `w4v/_base` by SHA (checked statically). It unlinks before copying and deletes the stray layer files.
- **New `wmat` layer.** It patches raw Violet `Water` rows to the Z-A canal form (CategoryLabel 0 + ReflectionPlaneHeightId). Dry check: p1_dlc1 9 files / 17 rows, p1_dlc2 10 / 21.
  - The DLC `water` layer is refused, because it needed W4D's far part rebuilt in place. `prep_dlc` was removed.
- **Restaging.** `stage()` keeps lod/clod/water already built (`W4V_RESTAGE=1` forces). Run specs are written only when compose succeeds.

### Run order (lead; ordinary lock, hidden/muted, private save copies)
1. `unified-za-w4v-restore-st01-spec.json`: slot job, 2400 s. **First**, before any p1_wrld mount. Then W6C nemo/yng1 and BJ poco-r01 can be rerun under fresh labels by their owners. BD needs a BD restage.
2. `unified-za-w4v-gnd-st02-spec.json`: slot job, 1800 s. It writes `w4v-gnd-grey-b01` and `w4v-gnd-zaalb-b01`; run both (8 captures, 1200 s).
3. `unified-za-w4v-dlc-st02-spec.json`: slot job, 2400 s (clod + wmat into p1_dlv1/p1_dlv2). Then run `w4v-k1-mossui-b01`, `w4v-k1-pool-b01` and `w4v-b2-plaza-b01` (16 captures, stop 13600, 1800 s). These specs are already written; they lint once the composed areas exist.
4. `unified-za-w4v-wrld-st02-spec.json`: slot job, 3600 s, resumable. Then run `w4v-poco-shore-b01`, `w4v-lake-b01`, `w4v-hzn-clod-b01` and `w4v-poco-ground-b01`.

## Grass layer (2026-11-30, static: no game, no compiler, no lock, no D: staging beyond previews under `private/claude2/w4v/grass/`)

Code: `W4V_grass.py` (new). `W4V_layers.py` gains the `grass` layer, a `block_deps` plan key (SubScene links inside added block objects go into the block's deps), composed ids `p1_dk1b → p1_dk1v` and `p1_db2b → p1_db2v`, and the opt-in `W4V_LIGHT=bc`. `W4V_specs.py` gains the `grass` / `grassdlc` groups and `--grass-slots`.

### How Violet places its ground grass (read from Violet's files)
- **`ter_XX_YY.trtrr`** (no schema; read by hand):
  - slot 6 holds the detail entries in vector order; slot 8 the detailmap names; slot 10 the tile bounds.
  - Each entry has: model (f0), density 0–64 (f9; main grass 64, bush 50, flowers 32), draw distance (f10; flowers 10–15, grass 30–41), scale min/max (f16/f17; main grass 1.9–2.1), tints (f6/f7), enabled byte (f19). f8 is 4 on every entry.
- **`ter_XX_YY_detailmap_N.trtbf`**: a flatbuffer whose field 1 is `[ubyte]`, holding N × N × 4 **binary** masks (0/255).
  - N is 1024 in Paldea (0.49-unit texels) and 512 in Kitakami and the Terarium.
  - **Entry k is map k // 4, channel k % 4.** On 05_01 the main grass channel sits 100 % on land and 92 % on splat grass layer 0. Transposed or flipped readings put 69–99 % in the sea.
  - Row = +z, column = +x, the same orientation as the heightmap.
- **The grass models** are 5–7 opaque blades each, 0.45 units tall, with a 16 × 16 solid-colour albedo (main grass ≈ (53, 131, 64)). They use the SV-only `Grass` shader (BillboardType AxisXYZ, wind, grass collision map, terrain normal). Flowers and bushes are Standard alpha-test models.
- **Census:**

  | area | tufts | trins | heaviest tile |
  |---|---|---|---|
  | Paldea | ≈ 25 M | ≈ 1.6 GB | 03_06, 778k |
  | Kitakami | 3.1 M | 190 MB | |
  | Terarium | 2.7 M | 163 MB | |

### How Z-A does ground grass
- Z-A has no terrain system and nothing to feed with densities.
- Its own grass, `field/model/t1/t1_pl/t1_pl002` → row `t1_pl_grass01`, is the **Standard** shader with `EnableGrassDistanceFade`, SimpleLeaf wind, LeafScaleDistanceOffset 80, FlipBackFaceNormal 1 and CastShadow 0.
- Z-A's 44 `t1_pl` plant models use only Standard (64 rows) and Shadow (23 rows).
- The Z-A shader libraries are compiled, so whether SV's `Grass` shader survives in Z-A can't be read statically.

### Approach
- **Instances.** Every masked texel spawns a stratified number of tufts. The expected count is `DENSITY × f9/64 × texel area / 0.2384`, so density is per square unit and the same f9 gives the same tufts per m² in Paldea and the DLC (f9 = 64 gives 4.2 per unit²).
  - Each tuft is jittered inside its texel, placed on the bilinear heightmap 0.03 below the surface, given a random yaw and a uniform scale in [f16, f17].
  - The output is deterministic and uses Violet's own SrtInstanceBuffer layout (written by hand, byte-compatible with Violet's palm01 `.trins` under the toolkit schema).
  - `_pebble` entries are skipped.
- **Rendering.** Each model in a cell gets one instancer root cloned from W4_tile_plants' Mesagoza template (ModelComponent + ModelInstancerComponent). This is the path the W4 tree instancers already render with on the DLC frames.
- **Streaming.** Tiles are cut into 8 × 8 cells of 62.5 units.
  - Each non-empty cell is its own unity_output part `p1_q<a><key><cc>`.
  - Each tile's block scene gets one ConditionalStreamingGroup per cell. Its load box is the cell plus `LOAD` = 40 units (SV's draw distance), with W4's unload pad.
  - Only the 2 × 2 to 3 × 3 cells around the player are loaded. The densest cell holds about 17k tufts.
- **Materials.**
  - `W4V_GRASS_MAT=za` (default): `Grass` rows become Z-A's `t1_pl_grass01` row with Violet's albedo and alpha test off.
  - `sv`: keeps the raw `Grass` rows, as a bisect.
  - Flower and bush rows are kept in both modes.
  - Models are copied to `field_graphic/wg/` (or `wv/`) so converted bytes never collide with a raw Violet copy in a base stage. Shared textures keep their paths.
- **Knobs:** `W4V_GRASS_CELLS`, `_LOAD`, `_DENSITY`, `_SKIP`, `_SINK`.

### Ground colour (ChatGPT BT, folded in)
- BT found the albedo conversion correct (BC1 sRGB, identity RGBA, within one code value).
- The cast comes from the imported areas' **empty light selector**.
- The grass albedo is low-red like the ground, so it will turn teal the same way. The fix is the same one.
- `W4V_LIGHT=bc` makes compose apply `BC_assets.registry_with_light` to the composed row (selector `env_bc_wrld`). In-memory readback is OK for p1_wrlv, p1_dk1v and p1_db2v.
- It still needs BC's light overlay and gates in the same mount, so it is **off by default**. The lead decides when BC2 is mounted.

### Static checks
- `--check p1_wrld 05_02`: 665k tufts, 63 cells, 419 buffers (40.6 MB), largest buffer 12,948. Scenes and groups round-trip, the trins round-trip matches Violet's reader and the toolkit, no Z-A catalogue overlap, the longest trins path is 83 of 124 characters.
- **Peak RAM** 0.57 GB per tile. Each tile builds in about 1 s once the inputs are cached.
  - 03_06: 778k tufts.
  - k1b 12_00: 287k tufts.
  - b2b 22_01: 672k tufts.
- **DLC model paths** fit the 86-character template:
  - `dlc1_main_grass101` and `dlc2_main_grass301` are converted to Standard.
  - `rockpurslane02_yellow` hits exactly 86.
- **Block merge.** A W4 block scene plus 26 cell groups plus deps round-trips.
- **Spec lint.**
  - `grass-st01` and `grass-dlc-st01` pass.
  - The run specs report only the missing overlay manifest until staging, as expected.

### Previews (software render from Violet data; not a game frame)
- `prev_p1_wrld_2554_1023_0.png`: Poco meadow on tile 05_02, next to the path.
  - A dense knee-high carpet with ground showing in patches and scattered yellow, white and pink flowers.
  - Against `_bare.png`, which is today's flat ground, this is the South Province look. Verdict: pass (static).
- `prev_p1_dk1b_1045_420_300.png`: the Mossui field.
  - Tall grass verges stop at the dirt road edge, which is SV's Kitakami roadside look. Verdict: pass (static).
  - The dark boxes are an alpha-test bush drawn without alpha by the previewer.
- `prev_p1_db2b_1136_909_90.png`: the Terarium Savanna next to the plaza start, with golden grass and olive bushes. Verdict: pass (static).
- **Not verifiable statically:**
  - Z-A's rendering of the converted rows: wind, two-sided blades and the distance shrink.
  - The cost of about 9 cell groups per tile.
  - Instancer cull behaviour.

### Run order (lead; hidden, muted, private save copy, ordinary lock)
1. **`unified-za-w4v-grass-st01-spec.json`**: slot job, 3600 s, resumable, about 1.6 GB of D: writes.
   - Run it after `w4v-wrld-st02`. If wrld-st02 hasn't run, this job does that work too.
   - It composes p1_wrlv with `lod,water,clod,detail,wmat,grass` and writes `w4v-grass-poco-a01` (16 captures, stop 13600, 1800 s).
2. **`unified-za-w4v-grass-dlc-st01-spec.json`**: slot job, 3600 s, about 360 MB.
   - Run it after `unified-za-w4d-k1b-st01` and `-b2b-st01`.
   - It writes p1_dk1v and p1_db2v, then `w4v-grass-kk-a01` (Mossui) and `w4v-grass-bb-a01` (Terarium).
3. **Pass criteria:**
   - The grass appears as a green carpet around the player and stops at paths.
   - Cells fade or pop in within about 40–70 units.
   - Blades are visible from all 8 yaws.
   - No floating or buried tufts.
   - Frame rate holds on the walk.
4. **Fallbacks:**
   - Half-blades missing: try `W4V_GRASS_MAT=sv`, or ask me for a doubled-winding mesh.
   - Too heavy: `W4V_GRASS_DENSITY=0.5` or `W4V_GRASS_LOAD=25`.
   - Teal grass: compose with `W4V_LIGHT=bc` and BC's light overlay.
   - Restaging needs `W4V_RESTAGE=1`. Changed settings rebuild the layer automatically.
