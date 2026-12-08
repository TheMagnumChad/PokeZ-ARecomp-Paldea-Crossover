# D1 Feature Spec — Blueberry Quests (BBQs)

## 1. Overview & Unlock
- **Unlock**: Enabled upon joining the League Club (`sdc02_0089`, flag `FSYS_CLUB_BBMISSION_ENABLE`).
- **Level progression flags**: `FSYS_CLUB_BBMISSION_LVUP_01`, `FSYS_CLUB_BBMISSION_LVUP_02` (unlock Intermediate and Advanced pools as Blueberry story progresses).
- **Reader script**: [readers/d1_bbq_reader.py](readers/d1_bbq_reader.py)

## 2. SV Source Tables Read Dynamically
All tables live in pack `arc/worlddataclubMissionDifficultyWeightAdvanced.bin.trpak`:
- `world/data/club/MissionInfo/MissionInfo_array.bin` (`MissionInfosArray`, 64 mission definitions)
- `world/data/club/MissionSettings/MissionSettings_array.bin` (`MissionSettingsArray`, 159 parameterized text/target variations)
- `world/data/club/MissionDifficultyWeight/Beginner.bin`, `Intermediate.bin`, `Advanced.bin` (`MissionDifficultyWeight`)

## 3. Core Rules, Categories & Odds (Read from Violet 4.0.0)
- **Three quest grades (64 total rows in `MissionInfo`)**:
  - **Normal (Blue, 28 rows)**: `20–40 BP` reward, `10 BP` reroll cost. 3 active slots shown at once.
  - **Bonus (Red, 15 rows)**: `100–200 BP` reward, `50 BP` reroll cost. Spawns after every 10 completed Normal BBQs.
  - **Team (Gold, 21 rows)**: `400–600 BP` reward, `99 BP` reroll cost. Spawns after every 3 completed Bonus BBQs (in SV requires Union Circle multiplayer).
- **Difficulty draw weights**: `Beginner = 30`, `Intermediate = 10`, `Advanced = 60` (normalized `30% / 10% / 60%`). Within a grade + difficulty bucket, each mission is drawn proportionally to its `weight` field.
- **Categories (3)**: `Field` (27 rows — walk 500 m, pick up 10 items, craft TM, wash Pokémon, hatch egg, sandwich/cooking, Ditto blocks), `Battle` (23 rows — sneak back-attack, catch any/typed Pokémon, auto-battle 10/30, Tera raid, Terastallize, silhouette quiz), `Camera` (14 rows — photo of flying/swimming/biome/typed Pokémon, selfie).
- **Snacksworth link**: Every 10 solo BBQs (and every 1 Gold/Bonus milestone) awards a Snacksworth Legendary Treat (`s2_sub_012`), unlocking all 25 legendaries offline.

## 4. How Blueberry Quests Play in Z-A
- **Stock Z-A mechanism** ([README.md](README.md)): Z-A 2.0.2 already ships **Mable's Research** (`uidata/mresearch/mresearch_top.arc`), **Hyperspace Dimension tasks** (`ik_event/bin/dimension_task_point_rate/dimension_task_point_rate.bin`), and **Royale bonus cards** (`ik.fb.royale_card.RoyaleCardTableDataDBArray`).
- **Z-A implementation**:
  - Reuse Z-A's Royale bonus-card / Dimension-task HUD tracker to display the 3 active Normal BBQs plus the active Bonus/Gold slot while in `p1_dlc2` (Terarium).
  - Track BP wallet & completed-BBQ counters in W7 `system_work` keys (persisted across Save/Continue).
  - **Offline & Z-A compatibility filter** (implemented in `d1_bbq_reader.py`):
    - Multi-player-only Team tasks (`TAKE_PICTURE_WITH`, 4-player `COOK_4STAR`) are replaced in the Gold rotation with **solo-playable Gold BBQs** (`METAMON_BLOCK` Ditto-block hunt, `QUIZ` silhouette/hint catch, `TAKE_SELFIE`, solo `COOK_4STAR` via W26 recipe picker) so every Gold BBQ reward and all 25 Snacksworth treats are 100% earnable offline.
    - `ITTEKOI` (Let's Go auto-battle 10/30) maps to defeating wild Pokémon in Z-A real-time field combat or Synchro mode.
    - `SANDWICH` / `INGREDIENT_COUNT` / `COOK_4STAR` map to W26's recipe picker (no SV sandwich-stacking minigame).
    - `POKE_WASH` maps to a Z-A picnic/pet interaction or auto-filtered out when picnic wash is unavailable.
    - Reroll action (10 BP / 50 BP / 99 BP) exposed via the League Club PC menu or quick-card menu.
