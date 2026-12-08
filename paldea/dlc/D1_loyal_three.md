# D1 Feature Spec — The Loyal Three Fights

## 1. Overview & Unlock
- **Story fights (`sdc01_0360`, `0400`, `0410`, `0420`, `sdc01_3gods_a/b/c`)**: Unlocked after Mossui village clue gathering (`FEVT_SDC01_0380_CLUE1..3`). The three Titan-sized mask bosses can be challenged in any order; each clears its own work counter (`WEVT_S1_INU_CLEAR_NUM`, `WEVT_S1_SARU_CLEAR_NUM`, `WEVT_S1_KIZI_CLEAR_NUM`).
- **Post-story catchable rematches (`s1_sub_011`, `012`, `016`)**: Unlocked once `FSYS_SCENARIO_GAME_CLEAR_SU1` is set; each sets a one-time capture flag (`FEVT_S1_SUB_011_CAPTURED`, `012`, `016`).
- **Reader script**: [readers/d1_loyal_three_reader.py](readers/d1_loyal_three_reader.py)

## 2. SV Source Tables Read Dynamically
- `world/data/battle/eventBattlePokemon/eventBattlePokemon_array.bin` (`EventBattlePokemonArray`): 11 Loyal Three rows — initial Munkidori skirmish (`SDC01_dokuzaru_01` + `_strong`), 3 Titan-sized story bosses (`SDC01_onitaizi_dokuinu`, `SDC01_onitaizi_monkey`, `SDC01_onitaizi_bird` + `_strong`), and 3 post-story catchable encounters (`SDC01_get_dokuinu`, `SDC01_get_dokuzaru`, `SDC01_get_dokukizi`).
- `world/data/trainer/trdata/trdata_array.bin` (`TrdataMainArray`): Carmine's SV raid-ally team (`sister_onitaizi` / `_strong`, omitted as an active battler in Z-A real-time singles but retained for field companion presence).
- `world/data/field/fixed_symbol/fixed_symbol_table/fixed_symbol_table_array.bin`: repopulation = `0` after capture.

## 3. Encounter Rules & Scaling (Read from Violet 4.0.0)
- **Normal vs. Strong selection**: If `FSYS_SCENARIO_GAME_CLEAR` is unset, story fights use regular rows (Lv30 initial Munkidori, Lv35 Titan bosses). If set, `_strong` rows apply (Lv70 initial Munkidori, Lv85 Titan bosses).
- **Story boss loadouts** (exact moves & items read dynamically by `d1_loyal_three_reader.py`):
  - **Okidogi (`DEV_DOKUINU`)**: Lv35 (Bite, Poison Fang, Low Kick, Brutal Swing) / Lv85 `@Liechi Berry` (Crunch, Close Combat, Brutal Swing, Poison Jab), Poison Tera, giant scale, uncatchable.
  - **Munkidori (`DEV_DOKUZARU`)**: Skirmish Lv30/70; Titan boss Lv35 (Confusion, Clear Smog, Psybeam, Spite) / Lv85 (Psychic, Sludge Wave, Shadow Ball, Nasty Plot), Poison Tera, giant scale, uncatchable.
  - **Fezandipiti (`DEV_DOKUKIZI`)**: Lv35 (Quick Attack, Wing Attack, Poison Jab, Dazzling Gleam) / Lv85 (Cross Poison, Play Rough, Dual Wingbeat, Dazzling Gleam), Poison Tera, giant scale, uncatchable.
- **Post-story catchable encounters**: All three spawn at Lv70 with default level-up moves (`wazaType = DEFAULT`), normal scale, catchable (`repop = 0` on capture; respawns if defeated without capture).
- **Doubles-only moves / abilities**: Zero doubles-only moves across all 11 rows. Toxic Chain is omitted per Z-A's no-abilities rule (only Ogerpon and Terapagos keep hard-wired passives).

## 4. How the Loyal Three Play in Z-A
- **Stock mechanism**: Directly uses Z-A's stock Rogue Mega boss pipeline (`ik_event/bin/event_boss_battle_data/boss_btl_data_global.bin` + `trigger_boss_battle_global.bin` + W9 command `39`), matching the team's existing `DS_dlc_bosses.md` architecture (`w9-ds-oki03` probe already validates Okidogi's cfg/arena pipeline).
- **Story Titan fights**:
  - Giant-scaled Rogue Mega boss bar, capture-prohibited flag on boss phase, real-time singles combat in Kitakami (`p1_dlc1`) at each boss's SV scene coordinates (`sdc01_0400` / `0410` / `0420`).
  - Carmine (`tr1010`) stands at the arena edge as a non-combat companion NPC using her SV animation pack.
  - Defeating the boss writes its `WEVT_S1_*_CLEAR_NUM` counter, plays the mask recovery beat, and despawns the boss spawner.
- **Post-story captures**:
  - After `FSYS_SCENARIO_GAME_CLEAR_SU1`, three W5 fixed wild spawners activate at the bosses' Kitakami lairs (`SDC01_get_*`, Lv70, catchable).
  - Catching a species sets `FEVT_S1_SUB_011/012/016_CAPTURED` and disables that spawner permanently; defeating it without capture allows respawn on area reload.
