# XA: collider ground attribute for imported Paldea (2026-12-04, static)

## What the attribute drives in Z-A
`world/ik_data/field/landscape/field_landscape_attribute_table` has one row per collider material name. Each row carries these fields:
- `AttrKey`
- `SoundTag`: the footstep sound class, e.g. sand, grass, rock or soil.
- `PlayerEffectNormal` / `PlayerEffectAbysmal`: actor effect keys such as PL_RUN_SAND, PL_LAND_SAND, PL_RUN_GRS and RDP_DASH_SAND. These are the dust, footprint and landing effects for the player and for ride Pokémon.
- `ForceSlipSlope`, `ClimbableSlope`, `ClimbableWall`, `Hidden`
- `AiTag`

`field_landscape_terrain_layer_table` maps splat and material names to `AttrKey`. It already lists all 70 SV Paldea splat names.

I found no encounter table keyed by these attributes. Every W4 collider is named `t1_gate_building_col01`, which has no row, so all of the above fall back to nothing.

## What SV says
- **Terrain.** The SV terrain colliders are not stored as triangles. Each `field_graphic/terrain/terrain_XX_YY/ter_XX_YY.trhf` holds the tile's material list in field 15 and a 256 x 256 u8 index map, reached through field 8's table, field 1.
  - The map has the same orientation as the heightfield: row = +z, column = +x.
  - Tile 05_01 has these materials: grass01/02, sandy_beach01, lead_grass01, cliff_a_01/02, path01_01/02, river_bottom01, sea_bottom01.
  - The court cell is sandy_beach01.
- **Object and town colliders.** These name SV materials (`attr_*`) directly. The Poco court collider `objects_un_t01court01_col` is `attr_ishidatami` (stone paving).

## Layer `private/xa-col-attr-02` (tiles 04_01 and 05_01 plus town t01; 3,460 colliders; `--check` 0 errors)
| SV source | Z-A row | Blocks |
|---|---|---|
| splat000/001 grass, 044 lead grass | attr_shiba | 1,259 |
| SV model/town collider attr_iwa | attr_iwa | 1,206 |
| splat053/054 cliff, 099 river bottom | attr_iwa | 655 |
| splat041 sandy beach | attr_suna_sunahama | 208 |
| splat102 sea bottom, 083 path | attr_tsuchi | 120 |
| attr_ki_karui | attr_ki_karui | 8 |
| attr_ishidatami (the court, p1nt01m_terrain0001) | attr_ishidatami | 2 |
| attr_shiba (town) | attr_shiba | 2 |
| no SV ground under the block (W4C placeholders) | kept | 13 |

## Rule for all tiles (`XA_col_attr.py build --pin <run>/vp-shared.json --tiles ... --towns ...`)
1. **Terrain block `p1_XXYY_terrain`:** use the majority `.trhf` material over the block's vertex footprint, then Z-A's own terrain-layer table to get the key, then the attribute row for that key.
2. **Model block `p1cXXYY` and town block `p1n<code><band>`:** use the SV collider placement holding the most block vertices, then its most frequent `attr_*` name.
3. **SV-only keys** take the nearest row: hate_tsuchi→tsuchi, hate_iwa→iwa, hate_kusa→shiba, kawasuna→jari, denkiishi→iwa, tanbo→doro, cube→purasutikku.
4. **Names over 22 bytes** drop `_climwall` / `_forceslip`. This is a shortcut that loses the climb and slip flags on those blocks.
5. Only the name bytes change. Each name is NUL-padded in place.

## Unverified
- Nothing has run.
- The SV layer→splat index for the visible splat array was not needed, because the `.trhf` carries the collision material map.
- A multi-material SV collider gets one name, its most frequent material.
- The other town bands read near the court (p1nc01r, p1nt02m, p1nc03l) are not mapped. Pass more `--towns` to include them.

## Round 7: v2 = per primitive, full names, whole region (`XA_col_attr2.py`)
- **Format.** Z-A's `hknpMeshShape` takes a palette of `hknpMaterialDescriptor` plus a sorted `ShapeTagTableEntry{meshPrimitiveKey, shapeTag}` run table, where key = section << 9 | primitive << 1. Stock t1_i001_col has 7 names and 96 runs.
  - Our template TAG0 has no PTCH, because items reference each other by index. So the new strings, the descriptor array and the run table are appended to DATA and their ITEM rows repointed or added.
  - Every other item stays byte-identical. `verify()` checks this on every 500th file, and `--check` re-decodes every file.
  - This removes the 22-byte name limit. `_climwall`, `_forceslip` and `_climslope` are kept whenever Z-A has that row; for example `attr_ki_karui_climwall_forceslip` and `attr_ishidatami_climwall` are both kept.
- **SV per-triangle materials.** Each legacy hkcdStaticMeshTree section has PrimitiveDataRun{u16 tag, u8 first, u8 count}, and section tail[9] is the first run. `sv_tri_tags()` emits them in the same order as `legacy_triangles`; on tile 05_01 the lengths match for every collider.
  - Sanity check: on the Poco cliff colliders, triangles tagged `attr_shiba` average |ny| 0.87–0.94 (flat tops), and those tagged `attr_iwa` average 0.24–0.41 (walls).
  - Each of our primitives takes the material of the nearest SV triangle within the smallest placement box that holds it.
- **Visible consumers (row fields).**
  - `PlayerEffectNormal`: sand → PL_SAND_NORM, grass → PL_GRASS_NORM, iwa/tsuchi → PL_SOIL_NORM, kusamura → PL_LEAF_NORM. Stone paving, concrete and water have NONE.
  - `PlayerEffectAbysmal`: PL_*_ABSM. On stone this is PL_RAIN_ABSM, so it is probably the wet or rain variant.
  - `ForceSlipSlope` (*_forceslip) and `ClimbableWall` (*_climwall).
  - `SoundTag` and `AiTag`.
  - Pokémon-side templates are `world/ik_obj_template/parts/pokemon/effect/poke_sandsmoke` and `poke_splash`.
  - Effect files come from packed `arc/` reads, so no romfs path read singles them out.

## Round 8: verification and running job (2026-12-04)
- **SV palette order.** For each SV collider, `XA_col_verify.py order` compares the descriptor-referenced names (u32 item reference per 12-byte row; `decode_items` omits null item 0) with the appearance order used before. They agree on **227/227** multi-material colliders across 13 tiles and 6 towns, once names are normalised to their `attr_*` part (`ground_un_region00_cliff11_attr_iwa`, `attr_ishidatami1`). `sv_tri_tags` now uses descriptor order.
- **Slope sanity on stratified examples.** When a collider pairs a floor-type material with a wall-type one, the floor-type is the flatter in every clear case:
  - cliffs ×4: shiba 0.79–0.96 vs iwa 0.22–0.28
  - flowerbed: grass 0.96 vs marble 0.39
  - observatory: vinyl floor 1.0 vs steel 0.45
  - central bridge: carpet 0.73 vs steel 0.43
  - river: pond 1.0, river 0.75

  The inconclusive cases are:
  - a cave puddle (0.57) vs rock (0.58);
  - two Mesagoza building exteriors, where carpet is steeper than steel.
- **Terrain.** `XA_col_verify.py terrain` compares the `.trhf` collision material with the dominant visual splat layer, cell by cell, over 5 tiles (327,680 cells). The weighted agreement is **96.4%**, and the 37 materials map one-to-one to layers (beach 31, sea bottom 59, grass01 0, snow01 29, river bottom 58).
- **Map.** `D:/Games/Paldea/temp/xa/attr-map-04_01-05_01.png` is a top-down view at 1 m per pixel, built from xa-col-attr-poco-03.
- **Running job.** `xa-col-attr-all-01` is being rebuilt by PID 39468 at BelowNormal priority, single process.
  - Log: `D:/Games/Paldea/temp/xa/all-01.log`.
  - Progress: line count of `xa-files.jsonl` out of 105,898.
  - Stop: `Stop-Process -Id 39468`. Re-running the same build command resumes it.
