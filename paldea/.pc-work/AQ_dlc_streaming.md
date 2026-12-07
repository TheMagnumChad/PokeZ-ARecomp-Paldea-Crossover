# AQ | DLC outdoor geometry and room sources

Violet has a separate outdoor root for each DLC at `world/scene/parts/field/outside/field_N/field_outside_/field_outside_0.trscn`. Its typed `SubScene` links reach `resident_field`, the five `streaming_field` size groups, event streaming, sound and scenario branches. The geometry groups point into `unity_output_1` and `unity_output_2`, including `ter_XX_YY_streaming_*` cell scenes and dedicated town or cave families. The alternate `main/field_N/field_main` branch scanned in AM provides resident environment, area sensors and transition anchors.

| Violet field | W4 grid | Outdoor scene graph | W4 geometry scene paths | Geometry roots | Rooms |
| --- | --- | ---: | ---: | ---: | ---: |
| Kitakami `field_1` | `10_00..13_03` · `p1_dlc1` | 122 | 52 | 800 | 2 |
| Blueberry `field_2` | `20_00..23_03` · `p1_dlc2` | 117 | 63 | 698 | 9 |

Each field’s resident geometry links a terrain scene containing 16 TerrainEntity roots for exactly its Task AI grid. The 22 Kitakami and 16 Blueberry event-stream scenes inspected use `su1_world_*` and `su2_world_*` names. Their template and event roots yield zero geometry donors under the current W4 filter.

## Place coverage

- **Kitakami.** Mossui Town uses three `town_t10_field_*` donors, with an area footprint on `12_00` and `12_01`. The Community Center exterior is identifiable in the town’s medium scene, and `a_t10_i01` supplies the separate room. The stock area ID `subarea_su01center` is Kitakami Hall. Its three `town_sl_field_*` donors occupy `12_01`. Loyalty Plaza is `subarea_su01w02`, and its plaza model resolves in the `11_01` cell. Apple Hills, Timeless Woods and Paradise Barrens have 13, 11 and 11 overlapping terrain-cell scene paths respectively.
- **Blueberry.** All four Terarium biomes have four terrain tiles each. Central Plaza uses three `town_city_field_*` donors at the grid’s four-way junction. `cave_01_field_*` and `cave_02_field_*` supply Chargestone Cavern and Torchlit Labyrinth. The field-wide resident scene supplies the dome frame, perimeter, water and outside ground. The Academy entrance scene supplies the Academy model, bottom structure and sea in room coordinates. The other eight registrations reach the cafeteria, shop, two classrooms, three dorm rooms and League Club Room. The Club Room model router references eight interior variants. The manifest records the shared floor collider and variant paths separately.

## W4 consumption

1. Read `private/chatgpt/AQ/AQ_dlc_streaming_01.json` on D: and select `fields[field].place_donor_scene_paths` for the whole outdoor grid. For targeted work, use `places[name].scene_paths` and deduplicate by logical path. Dedicated places also list neighboring cell scenes. Area footprints are source collision AABBs projected onto the grid. Cell associations cover the whole cell scene. A root’s pivot tile is a placement witness and can differ from its source cell.
2. Resolve each numbered member with `W4_area_import.resolve()` and pass it through `W4_city.static_roots()`. Keep the authored world SRT. The inspected SubScene payloads have path and streaming group fields, so no additional scene transform is supplied by these links. `outdoor_scenes[path]` holds the observed root SRTs, exact owning packs and source hashes.
3. For dependency closure, admit both numbered `unity_output_N` namespaces. The current `W4_city.donors()` only accepts a place code and its literal seed filter omits DLC instance paths under those namespaces. `W4_dlc_stage.py` currently stages terrain, plants and sky. Pair the outdoor list with its existing grid when adding scene composition. Use the room-local lists under `rooms[area_id]` for separate room registration.

The static generator reproduces the private manifest byte for byte. All 115 selected `_0` scenes match the corresponding `_1` payloads. It checks unique archive ownership for 1,280 Kitakami and 1,139 Blueberry direct geometry references and records all 117 decoded area collider bounds.

## Open for Claude-2

- Measure object, mesh and instance extents when choosing a strict streaming footprint. The manifest records source cells, source area AABBs and root pivots.
- Decide how to handle stock object switches, conditional templates, CLOD wrappers and scripted roots that the W4 filter drops. Use one Club Room variant at a time and recover the variant selector before wiring runtime changes.
- Check transitive closure, collision compatibility, atmosphere and native arrival after adding a manifest-backed W4 path. The archive and placement checks are static.
