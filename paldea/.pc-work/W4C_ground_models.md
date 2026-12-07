# W4C: SV ground models beyond the heightfield (Claude child, 2026-11-30)

*Static only: no game, no native job, no compiler, no lock, nothing committed. Code: `W4C_ground_models.py` (new) plus small, additive hooks in shared files (listed below). All D: output is private, in `private/claude2/w4c/`: census, sites, start cache, and the model ground index `index/<tile>.npy|json`. The sealed `p1_wrld` stage is only read and SHA-checked.*

## How Violet does it (read from the player's Violet copy)

1. **SV holes its terrain. The heightfield keeps the filled "lid".**
   - `ter_XX_YY.trmtr` (shader `Terrain`) sets `EnableHoleMap True`.
   - The hole map is the **2-bit alpha of `ter_XX_YY_normalmap.bntx`**: 513 × 513, BNTX type `0x0E` = R10G10B10A2_UNORM. RGB holds the terrain normal; alpha 0 = hole, 3 = terrain.
   - It uses the heightmap's texel grid and orientation:
     - The normal x/z correlates with the heightfield slope at 0.30–0.84 on every tile.
     - Transposed or row-flipped readings give about 0.
   - The collision heightfield `ter_XX_YY.trhf` carries the same heights as the bntx, lid included (max difference 0.008).
     - Its per-cell `u32` (field 13) is the plant mask: bit k = detail entry k, names in field 12.
     - It is 0 in every hole cell.
   - So the lid is SV's real terrain wherever there is no hole: grass grows on the 01_02 lid.
   - 01_02 "Area Six" is a **cave under a mesa**: lid at 300.3, cave floor 202–281, its ceiling a down-facing model surface. It is entered through four holed cave mouths.
2. **The ground models are in each tile's own streaming scenes.**
   - **`_m` band:** caves (`ground_un_area01/06/08/14/18/19/20/22_cave01`, `region03_cave01/20`), tunnels (`area09_tunnel01–04`, `area12_tunnel`), the Area 17 mountain and hotspring (05_06), and the crater walls `objects_un_a_w23_world_cliff01_*` (04_04). Each has a `CollisionComponent`.
   - **`_s` / `_l` bands:** rocks, cliff rocks, bridges (`objects_un_bridge01_*`, log bridges, `t08bridge01`), mostly instancer roots.
   - **`_xl` band:**
     - the `*_fade_outside_mesh` camera-fade helpers of every cave, tunnel and the mountain;
     - one cliff;
     - `bridge01_02`;
     - the crater floor collider `world_cliff01_15` (a flat collision plane at y 23.8 across the crater);
     - scripted windmill templates (not static; skipped).
   - **`_xxl` band:** 5 tiles. **`_resident`:** `TerrainEntity` / `TerrainCollision` only.
   - W4V `detail` already draws `s/m/l`. Nobody imported `xl/xxl`.
3. **Every `CollisionComponent` has its own local SRT.**
   - The table is `{path, vec3 translation, vec3 rotation in DEGREES, vec3 scale}`; an all-zero block means unset.
   - **Instancer roots** carry one component per instance. Proof: all **4,262** instanced colliders on 467 Paldea roots equal their `.trins` instance matrices to 8e-6, for the order **R = Ry·Rx·Rz**. W4Z proved the same on 2,795 Area Zero instances.
   - **Plain roots** carry a copy of the SceneObject's scale. Only 1 component on the whole map differs, so the component scale *is* the collider scale; the owning SceneObject adds rotation and translation only.
   - W4 ignored the component SRT and used Rz·Ry·Rx. The staged W4V detail layer therefore stacks every instanced collider at its root: 01_02 has 75 components but only 30 placements, 07_06 has 413 vs 34.
4. **Camera-fade helpers.**
   - The cave models carry `fade_inside_mat` (and area12 `fade_outside_mat`) rows: 10 cave and tunnel materials.
   - W4D proved in game (k1-woods) that Z-A draws `fade_outside_mesh` roots and these rows as solid geometry.

## What W4C does: layer `w4c` for `p1_wrld → p1_wrlv`

| Part | How | Where |
|---|---|---|
| **Holes, colliders** | Every sealed W4 chunk collider that loses a triangle is served under its **own path** by an inert placeholder block (1,000 units under the map). The chunk's exact stride-1 triangles minus the holed ones become new W4C blocks. The chunk list is regenerated with W4's own `adaptive_chunks` and matched to the sealed manifest (stem and SHA) before anything is replaced. | layer `replaces` + part `p1_cwrXXYY` |
| **Holes, visible ground** | Each sealed sub-mesh `.trmbf` (W4_ground_blend) with holed triangles is **byte-spliced**: same path, same size, holed triangles become `(a, a, a)`. The index buffer is regenerated with W4's own `sub_mesh` code and must occur exactly once in the sealed file. No flatc. | layer `replaces` |
| **Hole rule** | A triangle is holed when at least 2 of its 3 corner texels are holes (≈ SV's bilinear test at the triangle centre; `W4C_HOLE_MIN`). A hole component is cut only if SV model collision covers at least 50 % of it (`W4C_COVER_MIN`). Seabed holes at height 0 with no model (04_06: 25,481 texels; 05_06: 1,480; 06_05: 813) keep W4's heightfield. | |
| **Model collision** | Every static root of the tile's `s/m/l/xl/xxl` scenes (W4_city's root filter), with the component SRT and Ry·Rx·Rz, deduplicated by placement, through W4's Z-A block encoder. Requires detail to be visual-only (`W4V_DETAIL_COL=none`); the build refuses otherwise unless `W4C_MODEL_COL=none`. | part `p1_cwrXXYY` (collider stem `p1cXXYY_terrainNNNN`) |
| **Render** | The tile's `xl/xxl` scenes through W4's own part path (`W4_area_scene.build`). `fade_outside_mesh` roots are dropped by default; `W4C_FADE=on` keeps them as a bisect. | part `p1_cwrXXYY` |
| **Helper rows** | The cave and tunnel `.trmtr` files with helper rows go through `W4D_fixes.render_fix`, which W4D proved in game: helper rows become an invisible Shadow row, W4D's depth-fade value is applied, and wmat. They are served over W4V detail's raw copies. This is the only flatc step, and it runs in the slot job only. | layer `replaces` |
| **Index** | The same world triangles per source tile in the private D: index (66 MB for 100 tiles). `model_y` and `surfaces` read the tile plus its 8 neighbours. | `private/claude2/w4c/index/` |

`ground_point` and `height_at`:
- **`height_at`** gains `'hole'` (SV hole map at the texel; `W4_area_import.holes_of`).
- **`ground_point`** gains `near_y=` and `models=` (default: same as `strict`).
  - On void or SV-hole texels it returns the model surface nearest `source_y`/`near_y`, else the highest. `near_y` picks the surface nearest it anywhere; for example, the 01_02 cave floor under the 300 lid is `ground_point(x, z, near_y=230)`.
  - Non-strict callers (BJ) and agreeing heightfield ground are unchanged.
  - A hole or void texel with no model ground and no source height still raises.

## Shared W4 fix for W4Z's two findings (lead request), versioned

- **`W4_collider_convert`**
  - `W4_SRT_VERSION=2` (default): `srt_matrix` = Ry·Rx·Rz, `component_srt()` parses the table (all-zero = identity), and `with_component(chain, payload)` prepends the component SRT in radians and drops the owning SceneObject's scale.
  - `W4_SRT_VERSION=1` reproduces every sealed stage exactly: Rz·Ry·Rx, chain unchanged. A unit check confirms v1 = Rz·Ry·Rx and leaves chains untouched.
- **`W4_city.static_roots`** builds collider chains through `with_component`. This is every W4 path: tile and detail parts, towns and W4D cells.
- **`W4V_detail`** stamps `srt_version` in each part and rebuilds collision parts staged under another version, so v1 and v2 colliders never mix.
- **Agreement between versions.** v1 and v2 agree on Y-only rotations of non-instanced roots, which is almost every placement. They differ on instanced colliders and on multi-axis rotations (W4 counts 1–2 per Paldea tile, and Kitakami `cliff_outside*` has rx/rz ≈ 0.1).
- **Note for W4Z.** `collider_refs` composes the owner's scale *and* the component scale, so plain scaled roots are scaled twice (ground_un_region10_rock01_01: ×1.0434²). The component scale already carries the owner's.

### Which existing stages need restaging

| Stage | Needs restage? | Why / how |
|---|---|---|
| `p1_wrld` (sealed base) | **No** | `none-places`: terrain colliders come from the heightfield only, and the tile plant instancers carry no collision. |
| W4V `detail` (`p1_wrld/w4v/detail`, staged `za` in st01) | **Yes** | Its instanced colliders are stacked at their roots. `w4c-wrld-st01` restages it visual-only (`W4V_DETAIL_COL=none`) and W4C supplies the collision. |
| W4V `lod`, `water`, `clod`, `grass` | No for correctness | `water` and `clod` bake through `srt_matrix`. Their bytes change only for multi-axis source rotations, so rebuild them at the next W4V restage. |
| `p1_wrlv` | Not on D: yet | Built fresh by `w4c-wrld-st01`. |
| `p1_dk1b`, `p1_db2b` (W4D versioned DLC) and `p1_dlc1`, `p1_dlc2` | **Yes** | Cell `s/m` colliders go through `W4_city` (za/swap), so instanced rocks and cliffs are stacked and multi-axis cliffs (Kitakami `cliff_outside*`) are mis-rotated. Restage under new stage names (W4D owner); old ones stay reproducible with `W4_SRT_VERSION=1`. W4D's "cliff still lets the player in" residual is very likely this. |
| Town parts (`p1_tt01–09`, `p1_tc01–03`, Mesagoza variants; swap/za) | **Yes, when next used** | Same `W4_city` path. |
| `p1_az0b` (W4Z) | No | It installs the same order and its own component SRT (see the scale note above). |
| Static reports: BB_stage, BC_assets, BZ_transitions, CH_census, W4D_probe | Rerun only if they depend on multi-axis objects | Positions of multi-axis objects change. |

## Static results

- **Self-tests.**
  - `W4C_ground_models.py --self-test`: hole decode, hole rule, components and cover rule; shared component SRT and Ry·Rx·Rz (also against `srt_matrix`); surfaces; `model_y`; `ground_point` integration (lid/near_y, hole, source snap, BJ non-strict, raise); exact holed cells; degenerate splice; index order.
  - Also passed: `W4_height_test.py` (6, with holes and models stubbed), `W4_area_import.py --self-test`, `W4_collider_convert.py --self-test`.
- **Trainer sites (`--sites`, all 273):**
  - 234 heightfield.
  - **35 resolved on SV model collision within 2 units**: all 12 on 01_02 (9 cave sites under the lid, 3 void sites on sea cliffs), 06_01 void, the 05_06 mountain and caves, 02_06, 07_06, and the rock/ledge sites.
  - **4 unresolved:**
    - 06_07 `sch_girl_1`: 3.8 above a bridge deck.
    - 02_06 `dragontamer`: 3.7 above a flat model top.
    - 04_06 `dragontamer`: 2.4 below a slope; nearest within 1.5 units is 1.96.
    - 07_04 `dragontamer_1`: 161.7, with no static model under it; the nearest static ground model, `region01_cliff57_04`, peaks near 140. It probably stands on a non-static or other-scene object.
  - These keep the old `source_y` rule.
- **Tile checks (`--check`, in memory, no writes).** In every case all replaced sealed files matched the regenerated W4 bytes.

  | Tile | Hole texels | Chunks cut / total | Ground | W4C blocks | Replaced files | Helper material |
  |---|---|---|---|---|---|---|
  | 01_02 | 1,258 | 41 / 1,150 | 4 sub-meshes, 2,508 triangles degenerate | 771 | 45 | `area06_cave01.trmtr` |
  | 05_06 | 11,123 (9,643 cut; the 1,480-texel seabed hole is kept) | 170 / 1,402 | 6 sub-meshes | 884 | 176 | |
  | 04_04 (crater) | 244,635 | 258 / 304 | | 1,123 | 274 | |

  - **01_02:** 75 placements vs the detail layer's 30.
  - **05_06:** the collider and ground cuts drop the same 19,282 triangles (independent paths, same rule).
  - **04_04:** the crater walls and SV's 23.8 collision plane supply the ground.
- **Census (`--census all` → `private/claude2/w4c/W4C-census.json`):**
  - **Holes:** 33 of 100 tiles have SV holes: 90 components, 1,157,766 texels.
    - 86 components (1,129,989 texels) are cut.
    - 4 seabed components without model ground are kept.
    - 2,414 sealed chunk colliders are replaced.
    - The largest are the crater tiles 04_04, 04_05, 05_04 and 05_05 (193–254k texels each), then 03_04, 02_06, 05_03, 03_05 and 04_06.
  - **Model collision:** 4,962 static components (4,957 placements) on 1,210 collider files, all decoded with no AABB fallback; 1.88 M triangles; about 22.5k Z-A blocks over the whole map. 597 components on non-static roots (templates, scripted objects) are skipped, matching what is drawn.
  - **Ground models per tile:** see `ground_models` in the census JSON. Caves are on 01_02, 03_09, 04_01, 05_03, 05_07, 06_09, 07_06 and 08_07; tunnels on 00_04, 01_04, 02_03 and 04_05; the mountain on 05_06; region03 caves on 07_05, 07_06 and 08_06; bridges on 01_04, 01_08, 02_06, 03_07, 03_08, 04_02, 04_07, 05_07, 06_06, 07_04, 08_04 and 08_07.
- **Collider budget.**
  - **Estimate:** base terrain plus W4C (detail visual-only), worst 3 × 3 window **≈ 19,050 at 07_06**, about 6 % over the proven 18,000 (p1_reg1, 17,965).
  - **Breakdown around 07_06:** the `s` band (small rocks) is about 1,900 blocks, `m` about 2,670, `l` 42.
  - **Fallback:** if compose warns or the run shows load trouble, restage with `W4C_COL_BANDS=m,l,xl,xxl`. That window is then about 17,100, but small-rock collision is lost.
  - **Index:** the private ground index always keeps every band.

## Native run order (lead slot; hidden, muted, private save copy, ordinary lock)

1. **`unified-za-w4c-wrld-st01-spec.json`**: slot job, 3,600 s, heavy and resumable; rerun the same spec if it times out. **BF lint: OK.**
   - Restages W4V detail visual-only (`env W4V_DETAIL_COL=none`).
   - Refreshes the private index.
   - Builds `w4c` per tile in watched children.
   - Composes `p1_wrlv` from `lod,water,clod,detail,wmat,w4c`. lod, water and clod are rebuilt only if stale. Add `,grass` if that layer is staged and wanted.
2. **`unified-za-w4c-cave-0102-a01-spec.json`** (QA label `w4c-cave-0102-a01`): 14 captures, stop 14,100, 1,800 s.
   - Runs `W4C_ground_models.py --run`, which uses the W4 area mount with the sealed assets hard-linked (BU a03 method).
   - **BF lint:** the only problem is the not-yet-staged `p1_wrlv` overlay manifest, which step 1 creates.
   - **Start:** solid ground at the Area Six cave mouth on 01_02, (645.51, 162.971, −1153.32), rim 161.47. A walk search over SV's model ground finds a 160-unit route on foot (≤ 45° steps, passing under the heightfield) into the cave to y 204.94 at (778.3, −1127.9). That is exactly the `area06_trainer_sch_boy_1` floor under the 300.3 lid.
   - **Inputs:** stand through the dawn reload, look 180° and back, then 4 out-and-back legs (up/right/down/left, 8 s each way). The arrival facing is not controlled.
   - **Pass:**
     - The cave mouth is open, with no terrain sheet across it.
     - The player walks onto the cave floor and back.
     - The player is never lifted onto the lid and never falls through.
     - Rocks and cave walls block.
     - Inside, cave walls and ceiling show as in SV, with no solid helper sheets.
   - **Why not 05_06:** its canyons and pits are entered from below through cave mouths. A walkable rim descent does not exist; the best route there climbs 65 units.

## Open points

- **LOD.** W4's far LOD tiles (and W4L's tiers) still show the heightfield inside holes. They are seen only from far away; the crater interior sits under the sea plane.
- **xl/xxl streaming.** These parts stream with the tile group (600-unit extent); SV streams xl further.
- **Collider budget.** The estimated worst window is about 19.05k at 07_06 (see Static results). The compose window report is authoritative. Knob: `W4C_COL_BANDS=m,l,xl,xxl`.
- **Ground placement.** W6C/W6T `ground_y` could now pass `near_y` or use `model_y` for the 35 model sites instead of the raw SV height.
- **Not verifiable statically:**
  - Z-A's handling of hole edges against the model seams;
  - BGLayerDepthFade looks inside the caves;
  - whether Z-A's camera clips the cave ceilings.
