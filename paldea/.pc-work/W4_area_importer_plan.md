# W4: generic Violet area importer (Claude-2)

Status 2026-11-29: inventory done, design written, no importer code yet, no native run. Static only.

## Why this is the critical path

The three Paldea areas in Z-A were each built by hand:

| Area | Builder | What it actually imports |
|---|---|---|
| `p1_home` bedroom | `za_violet_opening_bedroom.py` | One room model and collider blocks composed into a stock Z-A room envelope. |
| `p1_acad` lobby | `za_academy_independent_scene.py` | Stock Z-A room envelope `t1_i001` + 1 Violet model (388 renderer files) + 17 collider blocks, area label rewritten to `p1_acad`, Hotel subscene links cleared, registry row added (`za_academy_area_registry.add_academy`). |
| `p1_poco` | `za_poco_independent_scene.py` + `violet_poco_heightmap_patch.py` | A **9×9-sample heightmap patch** (HALF=4 on a 512-interval / 500-unit tile, heights u16 × 1000/65535) converted into one 6,588-byte collider, plus visible surface and spawner experiments. It is a few metres of ground, not Poco Path. |

All three share the same recipe: take a stock Z-A scene envelope, compose Violet components into it, rename the area, give every file a fresh logical path that cannot collide with the Z-A catalogue, add an area-registry row, then mount through the private overlay. That recipe is general. What is not general is that every step is pinned to exact SHA-256s of one area and one run label, so nothing can be reused for a second area.

## Inventory of Violet 4.0.0 field data (read-only, `W4_violet_area_inventory.py`)

Full list on D: `private/claude2/W4-violet-area-inventory-01.json`. Counts only here:

- 23,589 named packs; 6,895 match field/world/scene words.
- **Open-world terrain is a tile grid:** `field_graphic/terrain/terrain_XX_YY/`, 137 tiles: Paldea 00–09 × 00–09 plus extra tiles 20_03, 21_03 and 99_97–99_99 (likely DLC/test; corrected 2026-11-29: the DLC grids are 10_00..13_03 = Kitakami and 20_00..23_03 = Blueberry, so 20_03/21_03 are Blueberry tiles). 2,581 packs, about 1 GB: 1,859 `.trmdl`, 209 `.trmbf`, 113 `.trlgt`, 97 `.trins` (per-tile instance placement, 0.2–1.8 MB each), 78 `.tracr`, 76 `.tracp`, 38 `.trtrr` (tile descriptors; 8.6 KB = empty/sea tiles, large = real terrain).
- 19 named `.trcol` packs (DLC caves, Area Zero ground, a few town collision objects). Most field collision lives in grouped packs, not named singly.
- 153 named `.trscn` packs: room interiors (`fieldroom/a_c01_*`, `a_com_house_*`, `a_com_building_*`, `a_sch_*`, 17 raid arenas `a_raid_*_area_col`), gym course scenes, streaming instance roots (`unity_output/town_t07_field_streaming...`).

## Design: one data-driven importer

`W4_area_import.py <area-spec.json>` produces a private overlay directory and a registry row, with no per-area code.

Area spec (authored, no game data):
```
{ "area": "p1_s01", "label": "PLACENAME_p1_s01", "region": "paldea",
  "envelope": "world/ik_scene/field/area/t1_i001_/t1_i001_0.trscn",   // stock Z-A envelope to reuse
  "rooms": ["world/scene/parts/field/room/a_c01_..."],                // optional interiors
  "terrain_tiles": ["03_05", "03_06"],                                  // open-world tiles
  "arrival": [x, y, z], "fly_point": true }
```

Stages, each a pure function with a self-test:
1. **Resolve**: Violet pack directory → member bytes for every listed scene/tile (reuse `probe_world_resources.read_metadata`, `violet_scene_dependencies.Archive`, `violet_scene_room_family.read_member`).
2. **Closure**: literal-path walk of scenes and models (`violet_scene_dependencies.literal_paths`, `model_mesh_refs`) to collect every model, mesh buffer, material and texture.
3. **Terrain → collider**: generalize `violet_poco_heightmap_patch.build_patch` from 9×9 samples to whole tiles (512×512 intervals per 500 units), emitting Z-A `.trcol` sections in chunks under the collider size the native reader accepts. This is the largest new piece.
4. **Compose**: `violet_scene_compose.compose_scene_batch` into the envelope; rename area label; clear inherited subscene links (`za_academy_independent_scene.clear_hotel_dependencies` generalized to any envelope).
5. **Rename paths**: give every file a unique `p1_<area>` logical path and check zero overlap with the Z-A catalogue (same check as `za_academy_independent_scene.prepare`).
6. **Registry**: append the area row (`za_academy_area_registry.add_academy` generalized to `add_area(spec)`), plus place name and Travel Spots/fly row (`za_poco_private_destination.py` pattern).
7. **Write**: overlay under the private QA data folder via `violet_scene_station_assets.write_files` + `copy_renderer`.

Spawns and encounters stay with W5 (ChatGPT Task C/D); this importer only reserves the area key they bind to.

## First target and test request

First target: the tiles around Mesagoza's south gate / South Province Area One (tile ids to be fixed from the place-name → tile mapping; the Los Platos sign and Area One banner were already reached in original Violet runs, see `WORLD-INTEGRATION.md` lines 565–583).

When the importer exists, the lead runs one hidden muted Z-A run on a private save copy: travel to the new area via the Poco-style Travel Spots row, walk 10 s in four directions, Save, fresh Continue. Pass = no fall-through, area id retained in the save, same party.

## Risks

- Whole-tile colliders may exceed what the Z-A collision reader or streamer accepts; chunking per 64×64 samples is the fallback.
- Z-A's streamer is city-scale; a full Paldea tile set may need a custom streaming root rather than one envelope.
- Visible terrain uses Violet terrain shaders/materials that Z-A may not have (Poco needed a visible-surface workaround).

## Status update 2026-11-29 19:45 UTC

Built: `W4_area_import.py` (tile → heightfield → adaptive colliders through the verified 128-primitive encoder), `W4_area_scene.py` (area scene + registry row), `W4_area_mount.py` (overlay mount). Staged area `p1_0501` (whole tile 05_01, 922 colliders, max error 0.49 units) on D:. Test request TR-W4-1 is in `CLAUDE-2-HANDOFF.md`.

Visible terrain, two options (not started):
- (a) Same trick as `za_poco_visible_surface.py`: rewrite a donor model's mesh buffer per chunk with the chunk's vertices. Quick, but one draw per chunk with a borrowed material (flat colour), and the donor has a fixed vertex capacity.
- (b) Import Violet's own terrain renderer for the tile (`ter_XX_YY.trmtr` TerrainMaterial with HeightMap + detail maps, `.trins` instances for trees/rocks, `clod_*` cliff models). Correct look, but needs Z-A to have or accept the Terrain shader. First check: does Z-A's shader archive contain a `Terrain` shader (the Violet material names `shader_labels == ['Terrain']`).
Recommendation: check (b)'s shader question first (static); fall back to (a) for a walkable preview.
- Shader check (read-only, 2026-11-29): neither named standard shader library (Z-A `env_ikkaku/material/standard.bnsh`, 18.5 MB decoded; Violet `env_titan/material/standard.bnsh`, 12.0 MB) contains a "Terrain" program name; Violet's Terrain program sits in an unnamed grouped pack. Inconclusive for (b). Next step for (b): resolve the shader reference inside `ter_05_01.trmtr` to its pack, then look for the same program hash in Z-A. Until then use (a) for a walkable preview.

## UI
UI, 2026-12-02. Navmesh and AI influence map (imap) generator for the imported areas. Static work only: no game, compiler, lock or commit. Game data was read from the user's local copies, and every output is under `D:`. Code: `.pc-work/UI_hktag.py` (Havok tagfile reader/writer) and `.pc-work/UI_navmesh.py` (generator, validator, stage, mount hook). Follows UB_area_coverage (gap 4) and JR_navmesh.

**Z-A format (reversed from stock t1_i001, t2, t3 and t4_01 x6).**
- `.trnm` is a trinity container: u32 count, then for each entry a (u32 len + name) followed by (u32 len + blob). The entries are `TypeCompendium`, `RootLevelContainer`, `GroupNames`, `GroupFaceTables`, `ManualUserEdges` and `ConnectUserEdgeToExternalNavmesh`. TypeCompendium is a `TCM0` with TCID ids and a TYPE section (TST1/TNA1/FST1/TBDY/TPAD). Each other blob is a Havok `TAG0` (SDKV `20220200`, DATA, TCRF = compendium id, INDX/ITEM with no PTCH).
- DATA uses the compact tag layout: arrays and pointers are a u32 item index. ITEM rows are (type | flags<<24, offset, count), with 0x10 for objects and 0x20 for arrays.
- The RootLevelContainer holds NamedVariants `NavMesh` (`hkaiNavMesh` v19: Face 12 B, Edge 20 B, hkVector4 verts, faceData stride 2 (all zero), edgeData stride 1, `up`, erosionRadius 0.1, aabb = vertex domain ±0.1 with w = ∓0.1), `Graph` (`hkaiClusterGraph`: positions, nodes, edges (cost hkHalf16 = bfloat16 path length, neighbour index), featureToNodeIndex per face, about 15 faces per cluster) and `TraversalAnnotation`.
- `cachedFaceIterator` → `hkcdStaticAabbTree` → Impl {nodes Aabb6BytesCodec, domain}. The node box is relative to its parent: min += hi²·ext/226 and max −= lo²·ext/226 per axis nibble. For an internal node (hi&0x80) the right child is at i + 2·leaves(left). For a leaf, data = face index. This was verified with zero containment failures on t1_i001 and t3.
- Stock `t2` holds **2 NavMesh/Graph/Traversal sections** in one trnm, so Z-A supports multi-section navmeshes. `t1_navmesh.trnm` is linked by `t1_resident` but is not a romfs member under that name.
- **Link:** a `<n>_resident` sub-scene contains SceneObject `navmesh` with `trinity_NavmeshComponent` (name, `field/navmesh/navmesh/<n>_navmesh.trnm`, 1000.0). A `<n>_imap` sub-scene contains SceneObject `imap_00_00` with `trinity_GluePlugin` (`ai_influence[1]/<n>_00_00.imap`, a 32-hex id), one object per tile. There is one navmesh per area, not one per streaming block.
- **imap:** the 0xC0 header is three 64 B blocks. Block 1 holds the tile index (i, j). Block 2 holds: u32 0x40, u32 grid size, u16 8, i16 origin x/z in **3 m cells**, u16 168×168, u16 levels. Then come u16 cells = record<<2 | 1, then a record table (0x40 header: size, 24, count). Each 24 B record is 16 B attribute bits, f32 ground height and f32 second level (−FLT_MAX = none). Neighbouring tiles step by 167 cells. The most common ground attribute is `24100c805000c7010000ffffffffffff`.

**SV.** `field_graphic/terrain_global/ti_world/ter_navmesh.trnm` (70.8 MB) is a plain TAG0 (SDK 2021.1) with **196 hkaiNavMesh sections** on a 500 m grid, z offset by 166.1 m from the W4 tiles, plus 196 `hkaiDirectedGraphExplicitCost` graphs. It uses the same Edge/vertex layout, a Face of 16 B (adds clusterIndex) and erosion 0.5. It is in the SV world frame, which is the W4 frame. **Convertible, so a converter was written; no generation from heightfields is needed.** Cross-section seams are T-junctioned (139 unmatched open edges on z = −1166.1 alone), so `merge()` welds only exact matches. Splitting edges at seams is v2.

**Checks (all pass).**
- `UI_navmesh.py roundtrip`: stock t1_i001 is decoded and re-encoded **byte-identical**, so it serves as the writer template. t3 is not identical because the writer does not emit its 26 traversal annotations.
- `imap-check`: imaps rasterised from the stock navmeshes match the stock imaps. Cell Jaccard is t1_i001 1.0, t3 0.999 and t4_01 0.984, with a median height error of 0.002–0.15 m.
- `validate`: reads our output with the same reader as stock and checks face loops, opposite-edge symmetry, uniform stock winding, cluster ranges and that the tree covers every face. It found 0 errors.

**v1 output (new stage `private/ui/nav-p1_wrlv_uinav0501-02`).**
- One SV section (x 2499..3001, z −1167..−665), clipped to the box 2505,−1160..2905,−760. The box holds the house cliff (fk-poco) and the PI/PP Poco arrival.
- Mesh: 6,923 faces, 24,742 edges, 8,966 verts, 576 clusters (12.0 faces each), 125 components (largest 57%), boundary 0.29, 21.7 faces per 1000 m².
- Stock comparison: t3 has 1,886 faces, 12 components (83%) and 18.1 faces/cluster. t4_01 wild_01 has 955 faces, 24 components (56%) and 15.2. SV terrain faces are much larger than Lumiose street faces.
- imap: one tile, origin (834, −388), 21,838 cells, 4,434 records. 67 cells of large faces that reach outside the box are left unset.
- Files: trnm, imap, and the resident + imap sub-scenes under `p1_wrld/sub_scene/p1_wrlv_uinav0501_{resident,imap}_/` (`.trscn` and `_0.trscn`). The sub-scenes are the stock t4_01_dim_wild_01 pair renamed byte-for-byte to an equal-length name. Faces SV tags with faceData 2 (11%, meaning unknown) are kept; Z-A faceData is zero.

**Mount and specs.** `UI_navmesh.mount` is the `ui_ingredient` layer. It runs PP_run's sealed Compass stack (FT world, W12 models, W16 v7-mn, wrlv-02 spawns) and then adds the two links to every mounted p1_wrlv root. The root is unlinked before it is written, so sealed stages are never written through. `nav: false` gives a control. `run --dry-check` passes (PP root 144 → 146 links) and `BF_spec_lint --deep` is OK.
- Specs `ui-nav-poco-a01` (nav) and `ui-nav-poco-c01` (control) are in `D:/Games/Paldea/temp/ui/specs/` and listed in `ui-new-specs.txt`.
- The player stands still at Cabo Poco from f9960. There are 4 camera blocks of 4 captures, 300 frames apart, with trace_reads on.
- No actor position-trace module exists, so wandering is judged from frames plus trnm/imap reads in the trace.

**Unverified / next.**
- Nothing has run natively. Not yet known: whether Z-A accepts a 6.9k-face SV-derived mesh, whether wanderers actually path, and whether faceData/attribute bits matter.
- v2: split seam edges (or keep SV sections as Z-A sections, as t2 does) for the whole p1_wrlv; write multi-tile imaps; give rooms a flat mesh from collision floors (SV has no room navmeshes).

## UQ
UQ, 2026-12-02. This is v2 of the UI navmesh and imap converter. It converts whole SV areas and joins the section seams. It was static work only: no game, compiler, MH_build, lock or commit. Game data was read from the user's local copies, and every output is on `D:`.
- Code: `.pc-work/UI_navmesh.py` (the `# v2 (UQ)` block and the commands `world` and `stitch-check`).
- Probe scripts: `D:/Games/Paldea/temp/uq/s1..s16`.
- Log: `D:/Games/Paldea/temp/progress-UQ.txt`.
- Reports: `D:/Games/Paldea/temp/uq/report-<name>.json`.

**1. How SV splits and links its navmesh, and what Z-A does.**

SV has one hkaiNavMesh section per 500 m tile:

| SV file | Sections | Non-empty | Faces | Section pairs | Connections |
|---|---|---|---|---|---|
| Paldea `ti_world/ter_navmesh.trnm` | 196 (14 x 14) | 135 | 490,290 | 245 | 6,330 |
| Kitakami `ti_world_dlc_1/ter_navmesh_dlc_1.trnm` | 25 | 21 | 122,218 | 33 | 1,299 |
| Blueberry `ti_world_dlc_2/ter_navmesh_dlc_2.trnm` | 16 | 16 | 158,059 | 24 | 1,276 |

Area Zero (`_a_w23`, `_a_w23_d10`) is in separate files and was not converted.

How the sections link:
- Sections are not welded. Seam edges stay open (opposite = NONE).
- The links are `streamingSets` → `hkaiAnnotatedStreamingSet{side}` → `hkaiStreamingSet{aSectionUid, bSectionUid, meshConnections[{a,b}{faceIndex, edgeIndex}], a/bConnectionAabbs}`. A section's uid is its ordinal among the NavMesh variants.
- Each pair is stored in both of its sections (side 0 and side 1), with identical lists. Edge indices are section-global, and both edges are open and antiparallel.
- The seams have T-junctions, and the edges wobble across the seam line. Of the 6,330 Paldea connections, 2,504 are colinear within 1 cm, 514 within 5 cm, 2,572 within 50 cm and 740 are further apart (up to about 1 m), because the two sides' simplifications differ inside the +1 m border.

Z-A has no stock cross-section link:
- Every stock trnm (t1_i001, t2, t3, t4_01 x6) has streamingSets = 0, and `ConnectUserEdgeToExternalNavmesh` is empty (92 B).
- `hkaiStreamingSet` is in no stock compendium. Only `hkaiAnnotatedStreamingSet` is, as a member type.
- The two sections of t2 do not touch (x -78..249 and 396..422) and are not linked.
- Stock Lumiose `t1` is one navmesh file for the whole area: `t1_resident` → `field/navmesh/navmesh/t1_navmesh.trnm`. That path still does not resolve as a romfs member.
- Lumiose's imap has 4 tiles. They sit under a `trinity_GridStremingGroup` (centre -500,0,-500, stock radii 1000/10000). Each tile is a `SceneObject t1_ii_jj` at the tile centre (±750/250) with one GluePlugin.

**The v2 seam join** (`stitch`, `fuzzy_pairs`, `world_mesh`):
1. Merge the chosen sections. Exact vertices are welded, as in v1.
2. For each SV connection, insert the partner's endpoints that project strictly inside an edge (T-junction split). Weld endpoints within `SEAM_SNAP` = 5 cm (along the seam) to the corner. Welds are capped at 1.5 m.
3. Rebuild the faces and re-derive every opposite edge from vertex pairs (`relink`). Drop pinched faces and faces whose winding flipped (stock rule: Newell y < 0 for all faces).
4. A second round joins seam sub-edges that are still open. It only uses sub-edges from SV-linked edges, with a twin within 1 m.

Only connections SV lists are joined. Open seam-line edges that SV never linked stay open, as in SV (698 in the 4-section Poco test).

The output is one joined section by default. `--group N` writes sections of N x N tiles instead, using the stock t2 multi-section layout. `roundtrip` now re-encodes t2 byte-identical, and t1_i001 is still byte-identical. Seams between groups stay open, as in t2. The `--group 2` run on Blueberry (`D:/Games/Paldea/temp/uq/grouptest-db2b`, a test output and not a stage) gave 4 sections with 0 validator errors and 3,783 components.

**2. Face tags.** SV faceData has stride 1. Z-A faceData has stride 2 and is all 0 in stock.
- Only the values 0 and 2 occur. Paldea has 443,483 faces with tag 0 and 46,807 with tag 2 (9.5%). Kitakami has 9,490 tag-2 faces and Blueberry 25,607.
- **Tag 2 is the water surface.** The evidence:
  - 70% of tag-2 faces are flat (< 2 deg), against 14% of tag-0 faces.
  - Their heights cluster on lake and sea levels: 27 (14.7k faces), 49-50, 76, 95-97, 145 and 200.
  - SV's own imaps decode with the same format. Their water records have byte0 = 0x88 and the water level as an f32 in the record tail (27.03 on 04_01).
  - 52% of tag-2 faces sit at that stored water level, against about 2% of tag-0 faces. Per tile, tag 2 vs tag 0: 04_01 262/816 vs 71/7,242, and 06_08 593/790 vs 418/11,267. 01_03 shows the same split.
- **Z-A's equivalent.** In stock t3, all 110 imap water cells have a navmesh face at the water level, and faceData is all 0. So Z-A keeps water-surface faces in the navmesh and marks water only in the imap. It uses 0x88 records with the water level in the tail; the most common is `88000e8042ffc0010000000000000000`.
- **Mapping:** a tag-2 face is kept, with Z-A faceData [0, 0], plus an imap water record. In raster mode that record is `ZA_WATER_ATTR` with h as the water level, because the seabed cannot be read from the navmesh.

The imap layout is shared, with some details v1 got wrong:
- SV and Z-A imaps share the container, the cells and the 24 B records. A cell is a record start plus a count, where the count is the number of height levels.
- There are two cell formats:
  - Format code 3: u16 `start<<2|count`.
  - Format code 2: 3 bytes, a u8 count and a big-endian u16 start. Stock t1_00_00 uses this, and so does every large SV tile.
- Grids are padded to 4 B. Empty SV tiles are 280 B with grid size 0.
- The record tail is the water level, not a second level. Levels are separate records.
- v1's `decode_imap` sliced records 36 B wide; it now slices 24 B.
- `encode_imap_levels` re-encodes stock t3 byte-identical. t1_00_00 and t1_01_00 come back with identical cells and levels.

SV's 16-byte attribute words share only their first 4 bytes with Z-A's. For example, SV `24100c80|50000700ffff000000000000` against Z-A `24100c80|5000c7010000ffffffffffff`; the exact-match share is 0.0. The default is therefore `--imap raster`, which writes Z-A stock words on the SV tile origins. `--imap sv` (SV tiles verbatim) is an A/B option.

**3. New stages.** Every section passed the validator with 0 errors. Each stage has:
- the trnm and the imap tiles;
- a resident sub-scene: stock t4_01_dim_wild_01, renamed to an equal-length name;
- an imap sub-scene in the t1 GridStremingGroup shape (re-encoded and round-trip checked). Its tile objects are `<stem>_ii_jj` with GluePlugin `ai_influence/<stem>_ii_jj.imap` and an md5 guid. The group centre is the tile block centre, with the stock radii. `--imap-scene flat` gives the t4 shape instead, which is always loaded.

The manifest carries `area`, and `mount_nav` now links into that area's root. Stem `pw` is Paldea, `kd` Kitakami and `bd` Blueberry.

| stage (`private/ui/`) or stock | faces | edges | clusters (faces/cluster) | components (largest) | faces/1000 m2 | boundary | imap tiles / cells | size |
|---|---|---|---|---|---|---|---|---|
| `nav-p1_wrlv_uqworld01` | 473,952 | 1,685,406 | 42,492 (11.2) | 10,588 (44.5%) | 9.1 | 0.34 | 81 / 2,213,172 (19 SV tiles empty) | trnm 69.7 MB; 86 files, 101.5 MB |
| `nav-p1_dk1b_uqworld01` | 118,292 | 413,285 | 11,087 (10.7) | 3,762 (29.0%) | 27.5 | 0.35 | 16 / 399,025 | trnm 17.2 MB |
| `nav-p1_db2b_uqworld01` | 153,147 | 551,322 | 13,343 (11.5) | 3,483 (36.0%) | 29.8 | 0.28 | 16 / 419,042 | trnm 22.5 MB |
| stock t1_i001 | 85 | 343 | 7 (12.1) | 3 (96.5%) | 264 | 0.46 | 1 | |
| stock t2 (2 sections) | 3,237 | 13,155 | 180 (18.0) | 28 (38.2%) | 337 | 0.47 | 2 | |
| stock t3 | 1,886 | 7,983 | 104 (18.1) | 12 (83.1%) | 139 | 0.50 | 1 | |
| stock t4_01 wild_01 | 955 | 4,692 | 63 (15.2) | 24 (56.2%) | 85 | 0.37 | 1 | |

On stock t2, t3 and t4, the same validator reports 34, 52 and 782 opposite-edge mismatches. All of them are user edges (indices past the face edges, flag 0x10). v2 meshes have no user edges.

Effect of the seam join on the largest component's share of faces:

| Area | Before | After |
|---|---|---|
| Paldea | 0.018 | 0.430 |
| Kitakami | 0.050 | 0.281 |
| Blueberry | 0.144 | 0.349 |

Paldea join details:
- Components fell from 25,653 to 23,465. That is before islands under 3 faces were dropped; 10,588 remain after.
- 13,722 of 16,853 seam sub-edges were joined. The rest are the parts of edges with no partner overlap, so they have no twin.
- 9,908 vertices were inserted and 1,915 welded. A weld moves a vertex by 0.27 m at the median and 0.97 m at p99. The second round added 35 pairs.
- 14 faces were dropped (8 pinched, 6 flipped). No edges were ambiguous. 399 faces are non-convex by more than 5 cm.

**4. W21 install step: planned, not wired.**

Proposed manifest entry `ui-navmesh`:
- Depends on `w4-world`, `w4d-dlc1` and `w4d-dlc2`.
- Build: `UI_navmesh.py world --area {p1_wrlv|p1_dk1b|p1_db2b} --rev NN`, one argv per area.
- Check: `UI_navmesh.py roundtrip` (read-only) plus the stage manifest sha256 check in `stage_dir`.
- Outputs: `ui/nav-<area>_uqworldNN/ui-manifest.json`.
- Compass `none`, since this is terrain only. Edition: both. Scarlet should share `ti_world`, but that has not been checked.
- Tools `python`, `slot: false` (CPU only: about 25 min for Paldea and about 5 min for each DLC). Role: the `ui_ingredient` layer.

Before it can be wired:
1. `sv_member` and `za_member` cache to `D:/Games/Paldea/temp/ui/cache`, which only fits this machine's fixture. The cache must be keyed by the W21 `{cache:NAME}`/`{ws}` and `BH_stack.source_identity`, so an owned copy never reuses another copy's cache.
2. `sv_read` must resolve through the configured SV copy (AY config), not the W4 default.
3. Outputs must go under `{ws}`.
4. The release composer must mount the stage with `UI_navmesh.mount_nav` (links into each area's root), after the W4 root writers.
5. Nothing from SV or Z-A goes into the launcher package. Everything is regenerated at install from the player's own SV and Z-A copies.

**Unverified and next.**
- Nothing has run natively.
- The riskiest output is the single-section mesh: 474k faces and 69.7 MB in one section, about 150 times the stock Lumiose sizes. `--group 2` and `--group 4` are the fallbacks.
- Native A/B runs to make, each against a control with no links:
  - one section vs grouped;
  - `--imap raster` vs `sv`;
  - `--imap-scene grid` vs `flat`.
- GridStremingGroup fields f3 and f4 (sizes and subdivision) keep the stock t1 values. What they mean on a 5 km grid is unknown.
- The DLC navmeshes are assumed to be in the same frame as the W4D import, as Paldea is. This has not been checked against the W4D stage.
- Area Zero (`_a_w23`, `_a_w23_d10`) is not converted. Rooms have no SV navmesh and are not converted either.
- The v1 Poco stage `-02` writes lower heights into the record tail, which Z-A reads as a water level. Its attribute is ground (0x24), so this probably does nothing, but a rebuild of v1 should use `encode_imap_levels`.
