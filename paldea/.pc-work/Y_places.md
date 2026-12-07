# Task Y · Levincia and DLC scene sources

Levincia’s unnumbered `town_c03_field_streaming_l`, `_m` and `_s` members are all 84-byte scenes with zero root objects in both original revisions. The positioned geometry is in the numbered `town_c03_01`, `_02` and `_03` sections under `world/scene/parts/field/unity_output/`. The current static geometry filter accepts all 165 roots below.

| Section | Scene sizes with accepted roots | Accepted roots |
| --- | --- | --- |
| `town_c03_01` | `_l`, `_m`, `_s` | 3, 16, 19 |
| `town_c03_02` | `_m`, `_s` | 19, 37 |
| `town_c03_03` | `_m`, `_s` | 26, 45 |

The accepted positions occupy Paldea tiles `08_04` (24 roots) and `08_05` (141 roots). The patch `Y_w4_city.diff` selects the same seven exact members for both `W4_city.donors()` and `W4_batch_towns.object_tiles()`. It applies cleanly in a dry check and keeps the existing static geometry filter and all other place lookups. No shared W4 source was edited. Area composition and native arrival remain untested.

The private `chatgpt/Y/place_sources_01.json` inventories the exact decoded Kitakami `field_1` and Blueberry `field_2` root, resident environment, resident events, area collision and map-change scenes. They use `world/scene/parts/field/main/field_{1,2}/field_main_/field_main_0.trscn` and its numbered children. Kitakami has 60 collision roots and four map-change roots. Blueberry has 57 collision roots and ten map-change roots, eight of which are ScenePoints. The child lists give exact regional area and subarea IDs without a separate town streaming reference. Broad exact archive-key scans found Paldea controls and no supported DLC town streaming paths in the tested namespaces. Both separate DLC town streaming families remain unresolved.

The same private index records source members for Kitakami terrain `20_03` and `21_03` in its own coordinate frame, plus separate `99_98` and `99_99` candidates. Region IDs, collision subareas and terrain filenames serve different lookup roles. Tile frames must come from source bounds before drawing a map or staging a travel destination.
