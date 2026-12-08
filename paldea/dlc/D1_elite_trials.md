# D1 Feature Spec — The Four Elite Trials (Blueberry League)

## 1. Overview & Unlock
- **Location**: The four Terarium Biome Plazas (`p1_dlc2`): Savanna (Crispin), Canyon (Amarys), Coastal (Lacey), Polar (Drayton).
- **Entry fee**: `50 BP` per trial attempt (charged by the plaza receptionist once enrolled in `sdc02_0130`).
- **Clear counters**: `WEVT_SDC02_HONOO_CLEAR_NUM`, `WEVT_SDC02_HAGANE_CLEAR_NUM`, `WEVT_SDC02_FAIRY_CLEAR_NUM`, `WEVT_SDC02_DRAGON_CLEAR_NUM`.
- **Reader script**: [readers/d1_elite_trials_reader.py](readers/d1_elite_trials_reader.py)

## 2. SV Source Tables Read Dynamically
All 6 trial tables live in pack `arc/worlddatabb_challengehonoo_challenge_confighonoo_challenge_config_array.bin.trpak` (plus `trdata_array.bin` for trial trainer teams):
- **Crispin (Fire)**: `world/data/bb_challenge/honoo_challenge_config/honoo_challenge_config_array.bin`, `honoo_challenge_area/honoo_challenge_area_array.bin`, `honoo_challenge_npc/honoo_challenge_npc_array.bin`.
- **Amarys (Steel)**: `world/data/bb_challenge/hagane_challenge_course/hagane_challenge_course_array.bin`.
- **Lacey (Fairy)**: `world/data/bb_challenge/fairy_challenge_questionInfos/fairy_challenge_questionInfos_array.bin`, `fairy_challenge_targetInfos/fairy_challenge_targetInfos_array.bin`.
- **Drayton (Dragon)**: Script `sdc02_4kings_d_02` (`FEVT_SDC02_DRAGON_CHALLENGE`) + `dragonchallenge_01..03` in `trdata_array.bin`.

---

## 3. Trial-by-Trial Rules, Tables & Z-A Implementation

### A. Crispin — Super-Spicy Sandwich Trial (`sdc02_4kings_a_02`)
- **SV rules & tables**:
  - Bounded Savanna Plaza arena (`RangeRadius = 33.0`, `LimitRangeRadius = 35.0`, pushback `25.0`), pick `ITEMID_RANCHIPIKKU20`.
  - **9 student NPCs** (`honoo_challenge_npc`, `FEVT_SDC02_HONOO_FINISH_01..09`):
    - **3 Battle NPCs**: `npc_01` (`honochallenge_01`, Mayonnaise; strip ~~Helping Hand~~ on Pyroar), `npc_02` (`honochallenge_02`, Potato Salad), `npc_03` (`honochallenge_03` OR `50 BP` bribe `EnableBride=true`, Jalapeño).
    - **6 Trade NPCs** (`npc_04..09`): Egg/Olive Oil/Vinegar (free starter), Chorizo (for Egg), Marmalade/Mustard (for Vinegar, `FEVT_SDC02_HONOO_SELECT_06`), Jalapeño (for Olive Oil + Prosciutto), Onion/Cucumber/Prosciutto (for Potato Salad), Chili Sauce/Ketchup (for Cucumber, `FEVT_SDC02_HONOO_SELECT_09`).
  - Goal: Assemble a sandwich whose spicy flavor passes Crispin's taste check (e.g. Chorizo + Jalapeño + Chili Sauce + Mustard).
- **How it plays in Z-A**:
  - Place all 9 student NPCs inside Savanna Plaza with W7 `FEVT_SDC02_HONOO_FINISH_01..09` flags, W25C trade/bribe menus, and `-tf21` singles battles for `honochallenge_01..03`.
  - Per our Z-A audit ([README.md](README.md): 0 `sandwich` packs; W26 replaces sandwich stacking with a recipe/ingredient picker), talking to Crispin opens a W25C / W26 ingredient-assembly picker that evaluates the player's collected trial ingredients for the required spicy threshold and unlocks `hono4_02_01`.

### B. Amarys — Flying Time Trial (`sdc02_4kings_b_02`)
- **SV rules & tables**:
  - Unlocks Ride Flight (`FSYS_OPTION_RIDE_FLIGHT_RELEASE`), tracks `WEVT_SDC02_HAGANE_FAILD_COUNT`.
  - **5 Courses** in `hagane_challenge_course` (`SmallBonusTime = +5s`, `LargeBonusTime = +3s` per ring):
    - `1001` (`hagane_course_elementary` story trial): `30s` clear timer, `0 BP` (unlocks `hagane4_02_01`).
    - `1002` (`hagane_course_elementary` repeat): `30s`, `50 BP` first / `10 BP` repeat (`FEVT_SDC02_HAGANE_CLEAR_ELEMENTARY`).
    - `1003` (`hagane_course_intermediante`): `20s`, `100 BP` first / `20 BP` repeat.
    - `1004` (`hagane_course_advanced`): `20s`, `200 BP` first / `30 BP` repeat.
    - `1005` (`hagane_course_superlative`): `20s`, `500 BP` first / `50 BP` repeat.
    - *(Plus `2001` `hagane_course_check` 30-min debug course, excluded from gameplay.)*
- **How it plays in Z-A**:
  - **Stock search result** ([README.md](README.md)): Z-A has 0 `flight`/`race`/`course`/`time_attack` packs (`glide`=1 particle only).
  - Reuses W8 Miraidon/Koraidon flight/glide controls + Z-A's `uidata/hud_ryl` countdown timer HUD + placed ring sphere triggers along Canyon Biome (same timed-gate architecture DZ uses for Glaseado slope run). Passing through small/large rings adds `+5s` / `+3s`; crossing the finish gate before `0.0s` clears the trial and unlocks `hagane4_02_01`.

### C. Lacey — Cute Pokémon Quiz (`sdc02_4kings_c_02`)
- **SV rules & tables**:
  - 5 sequential questions (`fairy_challenge_questionInfos` + `fairy_challenge_targetInfos`, tracked by `WEVT_SDC02_FAIRY_CLEAR_QUESTION` and `FEVT_SDC02_FAIRY_QUIZ_PERFECT`):
    - **Q1** (`question1`, 13 body nodes): correct nodes `su_challenge_cheeks01`, `su_challenge_cheeks02` (Pikachu cheeks).
    - **Q2** (`question2`, 13 body nodes): correct nodes `eff_eye01`, `eff_eye02` (Venonat eyes).
    - **Q3** (`question3`, 3 targets): correct target `waist` (authentic Sinistea / mark check).
    - **Q4** (`question4`, 7 targets): correct target `waist` (Minior core).
    - **Q5** (`question5`, 9 targets): correct target `waist` (Granbull / Lacey's cute pick).
  - Wrong answer triggers a fallback guard trainer battle (`fairychallenge_01..05`, Lv75 `_2vs2` → singles, zero doubles-only moves) before retrying.
- **How it plays in Z-A**:
  - **Stock search result** ([README.md](README.md)): Z-A 2.0.2 HAS stock field quiz effects (`world/ik_scene/effect/field/event/quiz/*`, 7 packs) and talk-choice menus, though no 3D bone-raycast pointer UI.
  - Present each of the 5 quiz Pokémon on the Coastal Plaza podium, display the distinct candidate body parts/choices from `fairy_challenge_targetInfos` via Z-A's stock talk-choice menu, play Z-A's stock `quiz` field effect on correct/wrong selection, and dispatch `-tf21` `fairychallenge_01..05` on misses. Clearing Q5 unlocks `fairy4_02_02`.

### D. Drayton — Terarium-Only Trainer Challenge (`sdc02_4kings_d_02`)
- **SV rules**:
  - Sets `FEVT_SDC02_DRAGON_CHALLENGE`. Before each of the 3 trial battles, the game validates that **every Pokémon in the player's active party was caught inside the Terarium** (origin met-location check; eggs/gifts/Paldea/Kitakami/Lumiose catches are rejected; evolutions of Terarium-caught Pokémon are allowed).
  - **3 Trial Battles** (SV `_2vs2` → Z-A singles, zero doubles-only moves):
    1. `dragonchallenge_01`: Rampardos Lv68, Bastiodon Lv68
    2. `dragonchallenge_02`: Dewgong Lv68, Alolan Sandslash Lv68
    3. `dragonchallenge_03`: Zebstrika Lv68, Magnezone Lv68
  - Restriction lifts immediately after defeating the 3rd student; Drayton (`dragon4_02_01`) can be fought with the player's normal team.
- **How it plays in Z-A**:
  - Receptionist/Drayton talk row sets `FEVT_SDC02_DRAGON_CHALLENGE`.
  - Each of the 3 Polar Plaza students runs a pre-battle party met-location check (`origin_area in TERARIUM_AREAS`) before calling `-tf21` command `23`; if any party member fails, a talk prompt asks the player to adjust their party. Defeating all 3 clears the restriction and unlocks `dragon4_02_01`.
