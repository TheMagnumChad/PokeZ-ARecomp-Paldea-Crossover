# EX Herba, picnic and recovery scenes

## Stock Z-A dispatch

The decoded stock trigger_map_t2.bin has a kind-4 position row for pos_power_on_00. Its branch tests flag_condition (op 2, flag_lab_power_on_00), sets that flag TRUE with command 8, then calls Ev_m08_5100 with command 22. The adjacent pos_power_on_01 row calls Ev_m08_5180. This establishes a position-and-flag dispatch pattern. A converted cave would still need an actual placed position trigger, a resident table and a registered handler.

The same stock table has a kind-1 talk row for npc_t1veil01_pclady calling command 22 with PokemonCenterEvent and argument 10. W25C traces the stock event_ik.blua entry to proto 6340, whose argument reader is self[7]:f73EE8FEC(). Use a scoped handler argument for each Arven interaction as CH does for services. The EX names in the JSON are proposed routing keys. Calling an SV scene name directly from Z-A has no verified binding.

## Violet scenes checked

| Titan | Scenario | Entrance | Herba | After feeding |
|---|---|---|---|---|
| Klawf | nushi_iwa_030 | w08 | Sweet | Dash |
| Bombirdier | nushi_hikou_030 | w09 | Bitter | Swim |
| Orthworm | nushi_hagane_030 | w14 | Salty | High jump |
| Iron Treads | nushi_jimen_030 | w10 | Sour | Glide |
| Dondozo and Tatsugiri | nushi_dragon_030 | w18 | Spicy | Climb |

All five scenario names occur in Violet main.blua protos 0.15751 and 0.30822. Proto 0.1868 associates each food/end flag pair with resident_map_change and its cave entrance. The check reads each scenario's packed _0.trscn, follows its sub-scene references and records the actual template and appearance references on D:. All five have tr0070 (Arven). For Klawf the main group places the friend NPC and a field popup. The pre_start and post_end groups are only 72 bytes each. The 030 identifiers establish scenario roots and cast placement. Lua proto 0.8926 selects legend_0020, legend_0030, legend_0040, legend_0050 and legend_0060 by completion ordinal. Each English dialogue table contains the sandwich choice and all five ability announcements. Each packed scene places Arven, the ride partner and sandwich props. Scenes two through five also place Arven's Pokemon.

## Proposed playback

Use the next talk with W24 Arven at the corresponding entrance. Gate it on that Titan's clear work and unfinished EVENT_END. EU currently writes food, ride and end together at victory. For this route to work, retain only clear at victory, set food after the discovery beat, and set ride after feeding. Serialize scene interactions and resume from those milestones. Write EVENT_END when recovery finishes. For older EU saves with EVENT_END set, preserve completion. If an area-entry trigger is later placed, route it through the same guard and handler.

Use the converted SV Arven appearance and scene placements for discovery once transforms and cave assets are verified. W20 provides a visual conversion path only for compatible assets. No complete converted SV sequence has been established here. Use the ordinal picnic with the current Titan's ride flag. On the fifth, legend_0060 introduces the favorite ball. Timeline demo/ev/d100/d100.trtml binds that scene's friend_poke and legend_poke and contains tr0070, pm1077, pm1102 and pm1103. The legend_0070 dialogue continues with Arven and Mabosstiff. Complete the fifth Titan's EVENT_END after recovery. The exact timeline dispatch instruction, individual picnic clip IDs and any separate global recovery flag remain unverified.

Run EX_herba_scenes.py --check to regenerate the private plan. This is a static source and dependency check. Native dispatch, playback timing and save/resume behavior remain untested.
