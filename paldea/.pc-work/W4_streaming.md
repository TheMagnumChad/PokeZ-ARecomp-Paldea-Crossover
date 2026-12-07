# W4: Paldea as one streamed open world, with LOD horizon (Claude-2, 2026-11-30)

The user set two requirements for Paldea (2026-11-30 02:45 and 02:50 UTC):

1. It is **one seamless open world**. There are no loading transitions while travelling, except where SV itself has them: Area Zero, Mesagoza, interiors and other separately loaded places. The 8-region fade split is rejected; `p1_rg01..08` stay as test fixtures only.
2. There are **no harsh tile cutoffs**. Distant terrain and places render as LOD, so the horizon has no visible tile edges, holes or pop-in.

This replaces the monolithic `p1_wrld` (one 112 MB scene, 79,957 colliders, still loading at t=318 s after about 864 MB) and the region split. Everything below is static: no game was launched, nothing was compiled and no lock was taken.

## Evidence: how Z-A and SV stream and do LOD

Tools (read-only): `W4_streaming_tree.py`, `W4_streaming_dump.py`, `W4_scene_write.py` (a `.trscn` reader/writer that round-trips stock Z-A and Violet scenes byte-for-byte in structure). Raw outputs are on D: `private/claude2/W4-tree-{za-t1,za-blocks,violet-paldea,violet-tiles}.json` and `W4-streaming-packs-01.json`.

### The scene container (identical in both games)
- **Root:** label, default group `"---- Default ----"`, `objects[]`, dependency literals `deps[]` (the SubScene paths), and flag 1.
- **Object:** `{type, payload (nested FlatBuffer), children[], id u64}`.
- **SubScene payload:** `{relative literal, group name}`. The group name controls loading:
  - `---- Default ----` is always loaded;
  - `Streaming` belongs to the scene's ConditionalStreamingGroup;
  - `GridStreamingGroup` belongs to the scene's grid.
- Literal `x_/x.trscn` loads file `x_/x_0.trscn`.

### Z-A Lumiose (`t1`)
- **Root.** `area/t1_/t1_0.trscn` holds 9 SubScenes: imap, mob, field_area (133 resident colliders), event_battle_area, zone, streaming_sound and others.
  - `field_` holds 39 SubScenes, one per city block `t1_bkNN` plus the env.
- **Block scene `t1_bk21`.** It is always loaded and contains:
  - `trinity_ConditionalStreamingGroup "Streaming"`, whose children are:
    - `trinity_ConditionalStreamingArea`, decoded as: byte f0 = 2 (shape: box); f1 = centre vec3, e.g. (-100, 0, -100); f2 = load extent (200, 200, 200); f3 = unload extent (205, 205, 205). The blocks sit on a 200-unit grid.
    - SubScene → `unity_output/t1_g21_` (ground) and SubScene → `t1_b21_` (buildings), both with group `Streaming`.
  - `trinity_CombineLODEntity`: the **HLOD**. It names a merged clod model `field/model/t1/t1_clod/t1_clod21_1/t1_clod21_1.trmdl` (plus `_light.tracn`), with draw distance 12000. `t1_bk03_replace01` has a plain single-model form, which W4 clones.
  - So Lumiose shows each block as one combined LOD model until the player is inside the block's box, and then loads the full ground and buildings.
- **Small things use grid groups.** For example, `t1_streaming_s_`/`_m_` hold a `trinity_GridStremingGroup` (sic), decoded as:
  - f2 = grid centre (-500, 0, -500);
  - f3 = sizes [1000, 10000];
  - f4 = subdivision [5, 5];
  - f5/f6 = load/unload radius 250/255;
  - `OverrideSensorData` (250, 255, max, max).
- **Per-model distance rules.** `common_resident` has 59 `trinity_ModelCullingSetting` entries (path regex → cull distance 65/130) and `trinity_ModelLodSetting` entries.

### SV (Violet 4.0.0)
- **Two field roots.**
  - `field/outside/field_0/field_outside` holds every terrain tile and town: `streaming_field` (5 bands), `resident_field`, `streaming_event`, `streaming_sound`.
  - `field/main/field_0/field_main` → `streaming_field` contains **only `c01_both_01` (Mesagoza city)**.
  - Mesagoza is therefore its own field in SV's data. This matches the user naming it as a transition.
- **Five distance bands**, one GridStreamingGroup each, all on a grid centred (2500, 0, -2500), size 5000, 5×5 cells:

| band | load / unload radius | content (field_outside) |
|---|---|---|
| s | 220 / 275 | 72 `ter_XX_YY_streaming_s` (plants, `.trins` instancers), 27 plan tiles, town small parts |
| m | 660 / 715 | 72 `ter_*_streaming_m` (cliff instancers, fences), town parts, env/effect areas |
| l | 1870 / 1925 | 74 `ter_*_streaming_l`, **44 `ter_*_clod_streaming_m`** (near cliff LOD), town l + town clod |
| xl | 3135 / 3190 | 78 `ter_*_streaming_xl`, **47 `ter_*_clod_far_streaming_m`**, 12 town `clod_far` |
| xxl | 6110 / 6165 | 5 `ter_*_streaming_xxl`, 5 `ter_*_clod_far_streaming_l` |

- **The terrain itself is resident.**
  - `ter_XX_YY_resident` = `trinity_TerrainEntity` + `trinity_TerrainCollision` for all 100 tiles.
  - SV's terrain renderer does its own heightfield LOD. Z-A has no Terrain shader or entity, which is why W4 bakes the ground into Standard meshes.
- **SV CombineLODEntity** (Violet schema, e.g. `ter_04_04_clod_far_streaming_m`):
  - model `field_graphic/terrain_clod/clod_terrain_04_04_clod_00N.trmdl`;
  - f3 = position;
  - f4/f5 = switch distance with hysteresis, e.g. 680/620 or 500/480 (cliff clods).
- **Map grid.** 10×10 tiles of 500 units. Tile `XX_YY` covers x 500·XX..+500 and z −500·YY..−500·(YY+1).
- **Doors** are `obj_template/objtemp_replace/map_change/*door*` ObjectTemplates (65 in W4-event-census-01).

### What this means for Z-A
- Z-A cannot use SV's resident TerrainEntity.
- It does have exactly the Lumiose pattern: always-loaded block scenes, each with a box-triggered `ConditionalStreamingGroup` for full detail and a `CombineLODEntity` for the far view.
- That pattern maps one-to-one onto SV's tiles.

## Design: `p1_wrld` as a streamed world (`W4_streamed_world.py`)

```
area/p1_wrld_/p1_wrld.trscn            t1_i001 envelope + sky + 100 (+12) SubScene links (default group)
 └ p1_wrld/sub_scene/p1_bkXXYY_         per tile, always loaded (clone of stock t1_bk03_replace01):
     ConditionalStreamingGroup "Streaming"
       ConditionalStreamingArea  centre = tile centre (y 500), half extent 600 / 1500 / 600, unload +40
       SubScene "Streaming" -> unity_output/p1_gXXYY_   full detail: terrain colliders, full-res ground
                                                         (16 meshes), plants + cliff instancers
     CombineLODEntity -> field_graphic/p1/p1_wrld_lod_tile_XXYY/a_sch_studio01.trmdl   (LOD 'combine')
 └ p1_wrld/sub_scene/p1_bpTNN_          per Violet town exterior (12, added after the town bisect):
     same group, box = footprint + the same 350 margin, SubScene -> unity_output/p1_pTNN_
 └ p1_wrld/sub_scene/p1_wrld_lod_       LOD 'under' fallback only: 100 LOD meshes always loaded
```

### Streaming
- **Half extent 600** (`W4_STREAM_EXTENT`). The player always has 4–9 tiles of full detail loaded, and the next tile is ready **350 units** before its edge.
- **Load budget.** `--plan` checks the worst case on a 25-unit grid over the whole map. The maximum is **9 tiles / 15,033 colliders** at (3650, −3150), counting town estimates. That is under the proven 17,965 of p1_reg1.
  - The terrain total is 80,012 colliders, but no more than about 15k are ever loaded at once.
- **Fallback if the extent is a full size rather than a half extent.** The edge run would show the neighbour loading late (romfs read order and pop-in). Then set `W4_STREAM_EXTENT=1100`, which gives the same 350-unit lead; the plan's budget check re-validates it.

### LOD and the horizon (`W4_lod.py`)
- **Mesh.** Every tile gets a 64×64-cell mesh (7.8 units per cell, 4,481 vertices, 9,216 triangles, about 415 KB including a 128×128 baked albedo). It samples the same heightfield as the colliders.
  - A 12-unit **skirt** on all edges hides cracks against a neighbour at the other detail level.
  - All 100 tiles cover the map, so there is no hole and no edge at any distance.
- **`combine` (default): Z-A HLOD.** The tile's CombineLODEntity is patched in place from stock (same-width 59-character model path; verified by `--check`).
  - Lumiose's behaviour is: LOD drawn while the block's group is not loaded, hidden once it is. If that holds, near tiles never draw both meshes.
  - Draw distance 12000 covers the whole 7,071-unit diagonal.
- **`under` (fallback): LOD always loaded, sunk beneath the detail mesh.**
  - Each vertex is lowered by the worst local rise of the LOD over the true surface, capped at 4 units (`W4_LOD_SINK_CAP`).
  - Crater walls rise about 200 units inside one cell (04_04 max error 200, 05_05 196), so an uncapped sink would drop rims visibly.
  - With the cap, 0.4–2 % of texels near cliffs can poke through the detail mesh (05_01: 1,611 texels, worst 18 units). That is why `combine` is the default.
  - Measured with `W4_lod.py --measure`: p99 error 4–47 units, mean sink 0.4–1.3 units.
- **Far places (step 2, after the town bisect).** SV's own `ter_*_clod(_far)_streaming_*` cliff clods and `town_*_field_clod_far_streaming_m` town clods are ordinary `.trmdl` models.
  - They join the tile LOD as extra CombineLOD entries (cliffs) or as always-on carriers (town silhouettes).
  - They use the W4_city closure, but **only after** the bisect shows which Violet materials Z-A accepts.

### Full detail per tile
Each tile uses `W4_area_scene.build(part=True)`: the same proven recipe as p1_reg1 (terrain colliders, full-resolution visible ground, plants), with no envelope, registry or sky. Town parts use `terrain=False` and only the place roots, plus Z-A-converted colliders.

### Allowed transitions (`transitions` in the plan and overlay manifest)

| id | target | evidence | trigger |
|---|---|---|---|
| mesagoza | `p1_mesa` (city = `c01_both_01`) | SV's separate `field_main` root | gate volumes on the `town_c01` exterior (positions from its map_change templates at stage) |
| area_zero | `p1_zero` (future) | SV loads Area Zero below the Zero Gate | Zero Gate door |
| interiors | per door (`p1_<room>`) | 65 Violet `map_change` door templates | door position (SRT) |
| kitakami / blueberry | `p1_dlc1` / `p1_dlc2` | separate SV fields | story travel or fly menu, never a world edge |

Nothing else in Paldea fades. The crater rim tiles stay in the world.

## Native hook needs (static design, nothing compiled)
1. **None for streaming itself.**
   - Streaming uses stock Z-A scene components (ConditionalStreamingGroup, ConditionalStreamingArea, CombineLODEntity), driven by the engine's own player sensor.
   - The first runs prove whether a custom area scene's blocks are evaluated the same way as Lumiose's.
2. **QA observability** (host QA build only; extends the pose reader the W4 border watcher X3 needed). Every 60 frames it logs `[w4-stream] f<frame> pos x y z tile XX_YY`. Load timing comes from `romfs-reads.log` order (columns: path, offset, size, sequence, …), e.g. when `unity_output/p1_gXXYY_` and its `p1_XXYY_terrain*.trcol` are first read relative to the tile crossing.
3. **Transitions.**
   - Preferred: Z-A's own door/map-change ObjectTemplates (`t1_map_change_gimmick` pattern: ObjectTemplate + ScenePoint + trigger collision), retargeted to the Paldea area id. These need no hook.
   - Fallback: the existing kind-7 room request in `W4_region_cross.c`, triggered only inside a listed transition volume (`w4_cross_tick` checks the pose against `transitions.json` boxes instead of the region border table).
   - The region border watcher X3 is dropped; X1/X2 stay as the door/gate request test.
4. **Wild spawns (W5).** Zones key on the area id, which is now `p1_wrld` for all of Paldea. W5's `<area>_zone` subscene goes under `world/ik_scene/field/area/p1_wrld/sub_scene/p1_wrld_zone/` (W4 never writes there).

## Town stall (folded in, `W4_town_bisect.py`)
- **Status.** Both collider fixes still stall:
  - `w4-st08-a01` (swap) stalls at f7900; its last reads are t08 house textures, 2,048 reads / 342 MB.
  - `w4-zt08-a02` (za) also stalls at f7900 on the loading tip; its last place reads are `objects_un_lantern01` textures (an animated lantern with `.tracn`) and `plants_me_tree_fir01_snow_lod1` meshes.
- **Bisect.** Same tile 05_08, same start and orbit control; place colliders in za mode:
  - `p1_b008` control: no town;
  - `p1_bn08` without house roots (`W4_PLACE_DROP=objects_un_t08house`);
  - `p1_bh08` with exactly one house (`W4_PLACE_ONLY=objects_un_t08house01`, `W4_PLACE_ONLY_MAX=1`);
  - `p1_ba08` with animation pruned (`W4_PLACE_MODE=noanim`).
- The filters are new in `W4_city.static_roots`, and their counts are reported as `place_filter`.
- Streamed towns stay out of `p1_wrld` (`--col none-places`) until the bisect names the cause.

## Run order (lead)

All runs are hidden and muted, on a private save copy, through the ordinary lock.

1. **`unified-za-w4-tb08-st01-spec.json`** (static slot job, about 200 MB of D: writes). It stages the 4 bisect areas and writes their specs.
2. **`w4-tb08-ctl-a01`, `w4-tb08-nohs-a01`, `w4-tb08-hs1-a01`, `w4-tb08-noan-a01`** (orbit, 8 captures, stop 8020, 600 s each). Pass means field control, HUD and camera orbit.
3. **`unified-za-w4-wstream-st01-spec.json`** (static slot job, heavy: about 1–1.5 GB of D: writes and 1–2 h; one watched child per part with a 4 GB cap; resumable). It stages the streamed `p1_wrld` (LOD `combine`, no towns) and writes:
   - **`w4-ws-edge-a01`**: Poco start (05_01 centre), dash 60 s straight on, then Save. 13 captures, stop 9800, slot 1500 s.
     - Pass: field control, no fall-through or stall at the tile edge (any cardinal heading crosses one after 250 units), Save keeps `p1_wrld`.
     - The read log shows the neighbour's `p1_g*` part loading before the crossing.
   - **`w4-ws-long-a01`**: dash about 200 s in an up/right zig-zag across several tiles. 18 captures, stop 17200, slot 2400 s.
     - Pass: no stall or hitch to the loading screen, ground always present, parts behind unload (read log plus memory stable).
   - **`w4-ws-hzn-a01`**: start on the highest non-crater land point (computed at stage), then a 360° camera sweep. 16 captures, stop 9400, slot 1500 s.
     - Pass: LOD ground visible to the horizon in every direction, no tile edges, holes or blocks of sky.
4. **If the horizon shows LOD missing or both meshes fighting**, restage with `--lod under`; the job is resumable and parts are reused, only the blocks and root change. Then rerun `w4-ws-hzn-a01`.
5. **After the bisect names a passing mode**, restage with `--col swap|za` (adds the 12 town parts), rerun edge and long, and add the SV clod silhouettes.

## Open points (not verified natively)
- Whether a custom area's ConditionalStreamingArea extent is a half extent (assumed; the edge run decides).
- Whether CombineLOD hides when the group is loaded (horizon run decides; `under` is the fallback).
- Default model cull distance for `field_graphic/p1/...` LOD models (no ModelCullingSetting matches them). If far tiles vanish beyond some distance, add a ModelCullingSetting part with `^field_graphic/p1/p1_wrld_lod_tile.*` and distance 12000.

## Ground look (2026-11-30, Claude-2)
The flat, untextured ground and the LOD stair-steps came from the studio-wall donor bake: solid 4×4-texel BC7 blocks, a hard classifier, and an emission map equal to the albedo at 0.6.
- **Full detail.** Ground now uses `W4_ground_blend.py`: Violet's splat and 60 terrain layers on Z-A's own `GroundVertexBlend3MT` (2 layers per mesh part, weight in vertex colour R, UV = world/5).
- **LOD.** The LOD uses a 512² splat bake from the layer mean colours, with emission off.
- **Shared textures.** The layer textures are shared in `field_graphic/p1/p1_tl/`.
- **Switch.** `W4_GROUND=flat` restores the old look.
- **Details.** Evidence and run order are in CLAUDE-2-HANDOFF.md (2026-11-30, "textured ground").
