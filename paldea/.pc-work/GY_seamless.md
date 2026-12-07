# GY · Seamless-world audit of the W4T st02 Paldea build (Claude child, 2026-12-01)

This was a static audit. I didn't launch the game, compile anything, take the lock or commit. The only writes are this file, two spec pairs (`GY_gy-mw*`, `GY_gy-e65*`) and `D:/Games/Paldea/temp/gy-ready.txt`.

**User rule:** Paldea is one open world. A load or fade is allowed only where SV itself has one: the Area Zero descent, Mesagoza, building interiors, and the separate DLC fields.

## Bottom line

- **No outdoor-to-outdoor warps.** The composed st02 world (`claude2/w4-staging/p1_wrlv/overlay`, composed 2026-12-01 09:44 UTC) is a single area root, `p1_wrlv`. It has 100 streamed blocks and the `lod, water, clod, detail, wmat, w4t, w4c, town` layers. Towns are streamed blocks inside that root, and the overlay contains no Z-A map-change or door component. As built, no outdoor-to-outdoor warp remains.
- **Where we are stricter than SV:** most doors are closed CE stubs. That is a missing feature, not a seam violation.
- **Where we would add fades SV doesn't have:** see items 4 and 8 below. These are CE/DY placeholder transitions plus the legacy split areas and the install pipeline.

## SV ground truth (from the player's Violet 4.0 data on D:)

The source is the BZ census (`private/chatgpt/BZ/BZ_sv.json` and `BZ_transition_table.csv`, 372 rows). I re-tallied it for this audit.

- **The Paldea exterior (`field_outside`) streams continuously.** Every `ter_XX_YY` tile and every outdoor town except the Mesagoza city is a streaming subscene. No scene-changing volume sits between two outdoor places.
- **Scene changes in Paldea are limited to these:**
  - 38 doors and 45 position warps. These are building, gym and shop interiors and their exits. All have `fadeType` black, and the gyms use `gym`.
  - The Mesagoza boundary. Its four directed gate pairs use `event_map_c01_enter*/exit*` with black fade and `PLAY_TR_DOOR_HUGEGATE_*` sound, and land at `destOffset z+2`. Two examples:
    - one pair at enter (2392.52, 98.98, −1390.95) → exit (2392.48, 108.92, −1499.95);
    - the west pair at enter (2062.84, 119.26, −1659.63) → exit (2168.82, 119.26, −1661.16).
  - Three Area Zero descent volumes plus one return.
- **113 Paldea "Door interaction" rows have no scene change.** Each is a shop menu with a `shopId` and an empty destination. Outdoor Pokémon Centers are also in-field services.
- **Area Zero** (`a_w23_field`), **Kitakami** (`field_1`) and **Terarium** (`field_2`) are separate fields. Inside each field, outdoor places stream:
  - Kitakami: Mossui and the Kitakami Hall area;
  - Terarium: Central Plaza, Chargestone Cavern and Torchlit Labyrinth.
- **The 10 Underdepths drop volumes reposition the player within the same scene.** They do not change field.

## Boundary audit

| # | Boundary | SV | st02 now | Fix path | Pri |
|---|---|---|---|---|---|
| 1 | **Streamed block edges** (100 blocks; load half-extent 600, unload 640) | Seamless `ter_*` streaming | No warp by construction. **Risks:** a sync-load hitch or stall at the edge, or a visible seam. BZ height deltas exceed the 12-unit skirt at 00_03↔00_04 (241.9), crater 04_04↔05_04 / 05_03↔05_04 (98.6), 07_08↔08_08 (76.8) and 06_05↔06_06 (14.4). The row-00 seabed blocks have authored Z bounds of [−5500, −5000], but their boxes are centred at −250, so the player is never inside them. Not natively verified. | Streaming LOD:<br>• keep the W4V world-space `lod` layer;<br>• tie the block boxes to the source tile bounds (row 00);<br>• deepen the skirt or add a LOD-4 apron on the four high-delta edges.<br>Verify with **gy-e65**. | P1 |
| 2 | **Town entries** (12 towns, `town` layer, `p1_nb<code><b>_` blocks) | Seamless (streamed in `field_outside`) | Streamed, so there is no warp. **Risks:**<br>• the town stall (a loading tip from missing animation companions, fixed by the W4_area_import companions and clips);<br>• the W4X `sizeIndex −1` crash (fixed in st02 by `W4T_IDX=keep`).<br>Cortondo crashed before the fix. Levincia, Cortondo and Artazon are unverified on st02 (gr-lv, gr-dt and gr-dx are pending). | Already stream-in volumes. Run gr-lv/gr-dt/gr-dx. If a tip persists, apply the AL/CI companion-closure check to that town. | P1 |
| 3 | **Mesagoza gates** | **Fade** (field swap, black) | The exterior's resident blocks (109) live in `p1_wrlv`. Without CE doors mounted, the gate is a closed stub. CE `doors-02` → `p1_msc1` (DY city-02). The `p1_wrlv` manifest's `transitions[mesagoza].target_area` still says **`p1_mesa`**, which disagrees with CE's `p1_msc1`. | Native paired door: register CE `MapChangeDoor` pairs at the four SV gate trigger positions with fade black and landing z+2, and fix the manifest target. The fade must fire only at the gate. Verify with **gy-mw**. | P2 |
| 4 | **Shop-only storefronts and outdoor Pokémon Centers** | **No load**: in-field menu (113 rows) | DY gives the 40 Mesagoza storefronts **separate floor-and-return room stubs**, and CE adds four Pokémon Center floor-and-return placeholders (Los Platos East and the three Mesagoza Centers). **These add fades SV doesn't have.** | Replace them with in-place interaction: an `InteractDisplayPoint` plus a shop or Center menu, with no area request. The town storefronts in the `town` layer must follow the same rule when doors are wired. | P1 (before release) |
| 5 | **Building, gym and house doors** (38 doors, 45 exit warps) | Fade | Closed CE stubs: no transition yet, so the doors are missing rather than in violation. Six Mesagoza rooms, the EK home and the Zero Gate are wired in CE/EK. | The CE native door pattern (`t1_map_change_gimmick` template), one pair per SV row, at the BZ coordinates. | P2 |
| 6 | **Area Zero** (Zero Gate, three rim volumes, return, stations) | Fade (separate field) | CE `p1_cezg` → W4Z `p1_az0b`. The W4Z stage is not built (W21 marks it pending). The rim and return volumes are not hooked. The crater rim tiles stay in `p1_wrlv`, which is correct. | Build W4Z. Hook the story-gated volumes as kind-7 requests inside their boxes only. Do the 10 Underdepths drops as a **same-area reposition**, not an area request. | P3 |
| 7 | **Kitakami / Terarium** | Separate fields; inside each, streaming | W4D builds `p1_dlc1` and `p1_dlc2` as one area each, which is correct. Towns and caves are not staged yet (terrain, plants and sky only). | Add Mossui, Central Plaza, Chargestone and Torchlit as **streamed blocks** in the same area, never as rooms. Only `a_t10_i01` and the Blueberry rooms keep fades. | P3 |
| 8 | **Legacy split areas and the release path** | n/a | The registry `_registry-all` still holds:<br>• the test areas `p1_rg01..08`, `p1_reg1`, `p1_0501`/`p1_poco`, `p1_t*` single tiles, `p1_vg*`, `p1_mesa` and `p1_wrld-monolith`;<br>• the `W4_region_cross.c` border watcher (`unified-za-w4-rgx-a01.json` still sets `LARECOMP_QA_W4_*`).<br>**W21 install** (`W21_steps.json` `w4v-layers`) composes `p1_wrld` with `water, clod, grass, detail, wmat` only: no `lod`, `w4t`, `w4c` or `town`. An installed game would therefore lack the streamed towns and the st02 fixes, and a later area hop to reach them would break the rule. | Make W21 compose the gr-st stack: `lod, water, clod, detail, wmat, w4t, w4c, town, grass`, plus the st02 env (`W4_SRT_VERSION=2`, `W4T_IDX=keep`, the cliff options, `W4TOWN_COL=sv`) on the single world area. Ship only one outdoor Paldea area, plus rooms, `p1_msc1`, `p1_az0b`, `p1_dlc1` and `p1_dlc2`. Keep the border watcher out of the release host. Point W7 and EK arrivals at the world area. | P1 (release) |
| 9 | **Inert SV `map_change` property sheets inside tile scenes** | n/a | The `p1_wrlv` tile scenes carry 272 `event_category_map_change` sheets as SV data, for example `p1_g0106_0.trscn` → `a_sch_entrance01`. Z-A has no handler, so they're harmless today. | Leave them inert. CE/W7 must bind doors from the BZ rows, never generically from these sheets. | note |
| 10 | **Z-A Wild Zone gates** (W5R `farea_wild_*`) | No zone gates | Spawn registration uses Z-A `WildZoneData` / `Zone_ground_Object` volumes. That is not a load, but stock zones show Z-A zone-entry UI. | Register Paldea spawn zones without the zone-gate presentation. Check this during W5R native runs. | P3 |

## Prioritized fix plan

1. **P1, release path (item 8).** Update W21 `w4v-layers` and `w4-world` to the gr-st layer stack and st02 env on one world area. Purge the test areas from the shipped registry, and keep `W4_region_cross` and `LARECOMP_QA_W4_BORDERS` out of the release host. This is static work: edit the W21 steps, and the next stage run proves it.
2. **P1, verify streaming (items 1–2).** Run gr-st, then gr-lv, gr-dt and gr-dx (towns), then **gy-e65** (field block edge) and **gy-mw** (03_03/04_03 edge plus the Mesagoza west gate). Each one fails if it shows any loading tip, fade or `PLACENAME` change away from a gate.
3. **P1, remove the non-SV fades (item 4).** Convert DY's 40 storefront stubs and CE's four Pokémon Center placeholders into in-place menus with no area request. Write that rule into the door generator so the town layers inherit it.
4. **P2, block-edge seams (item 1).** Retie the row-00 block boxes to the source bounds. On 00_03↔00_04, the crater edges and 07_08↔08_08, add a skirt or render-only LOD apron, then re-measure.
5. **P2, Mesagoza (item 3).** Change the `p1_wrlv` manifest's `mesagoza` target from `p1_mesa` to `p1_msc1`. Place the four CE gate pairs at the SV trigger coordinates above (black fade, z+2 landing).
6. **P2, interiors (item 5).** Generate CE door pairs for the remaining 38 + 45 rows from `BZ_transition_table.csv`.
7. **P3 (items 6, 7 and 10):**
   - Build W4Z and hook its volumes.
   - Make the Underdepths drops same-area repositions.
   - Stage the DLC towns and caves as streamed blocks.
   - Remove the wild-zone gate UI.

## Test specs (lead slot; run after `gr-st`; hidden, muted, private save copy, ordinary lock)

Both copy the `gr-lv` pattern (`GR_run.py`, BC5, st02 env, seed `lumiose-open-01`, same input route, 18 captures, stop 16100). Only the label and travel position change. Ground heights come from `W4_area_import.height_at` and match SV gate Y within 0.3 units. `BF_spec_lint.py --deep` returned **OK** for both. They are listed in `D:/Games/Paldea/temp/gy-ready.txt`.

| Label | Spec | Start (p1_wrlv) | Boundary walked | Pass |
|---|---|---|---|---|
| `gy-mw` | `GY_gy-mw-spec.json` / `GY_gy-mw.json` | (1992, 119.54, −1660), tile 03_03 | Block edge x = 2000 (03_03→04_03), then the Mesagoza west gate trigger 71 units east | No fade or `PLACENAME` change at the block edge. Mesagoza walls are visible. At the gate there is either a closed stub or exactly one fade (if CE doors are mounted). |
| `gy-e65` | `GY_gy-e65-spec.json` / `GY_gy-e65.json` | (3250, 144.26, −2920), tile 06_05 | Block edge z = −3000 (06_05→06_06), height delta 14.4 > skirt | No tip, fade, stall or fall-through. 06_06 parts are read before the edge. No sky or gap at the seam. |

Arrival facing isn't controlled, so each spec runs four dash out-and-back legs; one leg crosses the edge.

## Open

- Whether the 600/640 block extents are half extents. This is W4_streaming's open point; its fallback is `W4_STREAM_EXTENT=1100`.
- Whether a sync streaming hitch shows the Z-A loading tip. Only the native gy and gr runs can show it.
