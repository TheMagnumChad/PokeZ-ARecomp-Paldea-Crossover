# EQ · Path of Legends

The W9 handoff is the final single-battle victory. For False Dragon, the Dondozo victory advances the fight to Tatsugiri. Only Tatsugiri completes the encounter. Compass keeps the selected encounter and battle parameters.

| Titan | SV key | Terminal phase | Cave zone | Herba | Feeding unlock |
|---|---|---|---|---|---|
| Klawf | IWA | 2ND | w08 | Sweet | FSYS_RIDE_DASH_ENABLE |
| Bombirdier | HIKOU | 2ND | w09 | Bitter | FSYS_RIDE_SWIM_ENABLE |
| Orthworm | HAGANE | 2ND | w14 | Salty | FSYS_RIDE_HIJUMP_ENABLE |
| Iron Treads in Violet / Great Tusk in Scarlet | JIMEN | 2ND | w10 | Sour | FSYS_RIDE_GLIDE_ENABLE |
| Dondozo and Tatsugiri | DRAGON | 3RD | w18 | Spicy | FSYS_RIDE_CLIMB_ENABLE |

For each key, Violet names the victory marker `VS_NUSHI_<KEY>_<PHASE>_FINISH_WIN`, clear work `WEVT_NUSHI_<KEY>_CLEAR`, ingredient flag `FEVT_NUSHI_<KEY>_FOOD_GET` and scene-completion flag `FEVT_NUSHI_<KEY>_EVENT_END`. A work value needs its native clear encoding before PG can write it.

## Proposed scene sequence

1. PG records the terminal win. While clear and unfinished, route to `mp_a_<zone>_nushi_cave_entrance`. The five candidate scene rows are `nushi_iwa_030`, `nushi_hikou_030`, `nushi_hagane_030`, `nushi_jimen_030` and `nushi_dragon_030`.
2. Arven finds the local herb and makes sandwiches. Record FOOD_GET at acquisition. Feed Miraidon in Violet or Koraidon in Scarlet and persist the corresponding ability for W8.
3. Select Mabosstiff’s recovery scene by the number of distinct prior EVENT_END flags plus one. On the fifth sandwich, Mabosstiff stands and returns the ball to Arven. Set the current EVENT_END after the scene completes. An interrupted cave sequence resumes from its saved milestones. Duplicate victories for completed Titans have no effect.

## Evidence and native work

Private Violet Lua prototype 0.1867 groups each food and end flag with its ride ability. Prototype 0.1868 groups those flags with the cave entrances. Prototypes 0.15751 and 0.30822 list the five 030 rows. These establish candidates for the stage plan. The exact cave dispatcher, fifth recovery cutscene identifier, clear-work numeric encoding and Compass override parity still need verification. FSYS_YMAP_SCENARIO_NUSHI_FINAL and its _02 variant occur in the map registry and do not establish a cutscene trigger.

Native integration needs the W9 final-win callback, PG/W7 persistent writes, a resumable scene runner with Arven, Mabosstiff and the edition mount, and W8 movement consumers. W8 separate-actor riding is still in design. The checker validates source identifiers and five-clear ordering across 120 permutations. Live scene timing, save reload and traversal remain untested.

## EU boss integration

EU_boss_progression.py consumes the five EQ rows and writes each Titan's clear work, food, ride and EVENT_END behind PG's finish guard. The Dragon QA spec requires all four to transition from zero to one in the private save. This is a finish-trigger fixture. The named Violet Herba scenes have no verified Z-A dispatcher here, so cave entry, scene playback and recovery ordering remain open. No native test was run.
