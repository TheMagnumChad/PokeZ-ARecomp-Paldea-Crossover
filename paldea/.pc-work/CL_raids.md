# CL · Crystal-triggered real-time raids

CL stages an original solo raid for the existing Z-A host. The private fixture has four authored crystal sites and a six-tier encounter pool.

Native qualification requires W6C `npc-proof-01` and the W9 story-arena `_bousou` fix. Claude owns the native window.

## Native route

W6C's placement leaf keeps GluePlugin type `c9a177e998aa44e4873c43e9ab57ba9e`. A kind-1 talk row dispatches command 39 with the new boss ID and an existing arena marker. The proof uses a talkable attendant beside the crystal. Interaction directly on the crystal and a Paldea-local arena require their own native work. The existing arena provides a controlled admission test.

Stock Rogue rows have two scripted ally pairs (`s2/s3` and `s4/s5`), both used in DLC. There is no third ally slot in this layout. A generic AI helper assignment also needs event and actor definitions. The fixture runs solo. [W9 boss mapping](W9_boss_map.md)

## Placement and encounters

- Two authored offsets use the Poco anchor in `p1_wrld`. One each uses the W4D arrival in `p1_dk1b` and `p1_db2b`. The builder samples each area's heightfield after translating the offsets. Horizontal distance selects `cl_meadow`, 5.5 units along −Z from the Poco start. The crystal is at `(2544.064, 70.893, −975.933)` and the attendant stands 1.3 units to its east. DLC sites are table entries awaiting scene and collision qualification. [Site and tier definitions](CL_raid_data.py) · [Private placement table](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CL/poco-fixture-01/placement.json)
- The authored pool has badge thresholds `0, 2, 4, 6, 8, 8`, with story clear also required for tier six. Solo HP ranges from ×2.8 to ×8.6. Tiers three through six define a shield at 45%, 55%, 60% and 65% HP. The W9 shield pattern uses the second heat-up phase and its Reflect/Light Screen actions. The native fixture emits tier one, a level-18 Steel Tera Garchomp. Higher tiers currently exercise the progression selector and shield data in fixtures. [Private encounter table](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CL/poco-fixture-01/encounters.json)
- The W19 crosswalk resolves fixture item 4 to the active Z-A Poké Ball row. A boss-keyed kind-20 trigger encodes the grant and then sets the completion flag. The same flag gates admission and the reward for a completed site. Native result callbacks, payout, repeat talk and return after victory or loss need separate verification. [W19 crosswalk](W19_items.md)
- The stock audit resolved all six base enemy tiers. The Compass audit resolved 24 members through `sv_source.compass()` and `read_layered()`. W13 records two more changes in `raid_trainer_04/05`, whose changed schemas need a typed port. Both audits report source availability. The stage uses the authored pool. [W13 audit](W13_compass_integration.md)

## Private stage and replay

The stage contains 14 native files and two fixture tables. Its manifest pins W4's two roots, the W19 crosswalk, W9's Steel Tera presentation and the Garchomp `_bousou` fix. The replay hard-links sealed W4 non-scene assets and the 332 W9 dependency members. It patches only the single-link copies of the W4 roots. The W6C placement, talk, boss, encounter, transform and reward additions use fresh IDs. [Private manifest](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CL/poco-fixture-01/manifest.json) · [Build and mount](CL_raids.py)

Run `paldea-unified-za-cl-poco-raid-01` after `w6c-npc-proof-01` visibly shows the new NPCs and `w9-absol-t1cfg-09` visibly reaches and fights Garchomp past the white fade. The wrapper checks both slot and native completion receipts. The lead confirms the visible criteria. The plan uses the private `lumiose-open-01` seed copy and internal pad inputs. It captures 14 frames, stops at f15500 and allows 2400 seconds. Check for the Steel marker and attendant after arrival, then the arena, Garchomp model, intro and active battle after talk. Use the RomFS trace to distinguish admitted battle with a stalled intro from a talk or placement failure. [Lead spec](CL_cl-poco-raid-01-spec.json) · [Control](CL_cl-poco-raid-01.json)

The marker uses W9's staged Steel den glow. Direct interaction requires a crystal field-object route. This proof uses the attendant and the existing arena because the cross-area return and new arena bindings remain unqualified. The capture plan ends before a reward result is required.

Stock `trigger_global.bin` row 4 is a candidate for the direct route. Its kind-4 interaction key `pos_t1_i001_2_bed_000` invokes `BedEvent`, and the same kind dispatches the `pos_bg_message_*` entries. The room's `map_change_gimmick` child contains the kind-3 door. The scene member that registers the bed interaction point is still unidentified. The trigger table SHA-256 is `2b89c19a3deb03093ccf3d0e9842ca1bd07eaa08ae0140e3d9db82d6aec5e622`.
