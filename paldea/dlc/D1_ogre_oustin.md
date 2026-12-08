# D1 Feature Spec — Ogre Oustin'

## 1. Overview & Unlock
- **Location**: Kitakami Hall Festival Grounds (`p1_dlc1`).
- **Story intro**: Festival of Masks (`sdc01_0130`–`sdc01_0200`); permanently unlocked on the Kitakami map when `FSYS_YMAP_ONI_BALLOON` is set.
- **Reader script**: [readers/d1_ogre_oustin_reader.py](readers/d1_ogre_oustin_reader.py)

## 2. SV Source Tables Read Dynamically
All 8 tables live in pack `arc/worlddataoniballoonojama_pokemon_common_paramojama_pokemon_common_param_array.bin.trpak`:
- `world/data/oniballoon/game_base_param/game_base_param_array.bin` (`GameBaseParamTableArray`)
- `world/data/oniballoon/score_base_param/score_base_param_array.bin` (`ScoreBaseTableArray`)
- `world/data/oniballoon/ojama_pokemon_common_param/ojama_pokemon_common_param_array.bin` (`OjamaPokemonCommonTableArray`)
- `world/data/oniballoon/ojama_pokemon_unique_param/ojama_pokemon_unique_param_array.bin` (`OjamaPokemonUniqueTableArray`)
- `world/data/oniballoon/reward_action_param/reward_action_param_array.bin` (`RewardActionTableArray`)
- `world/data/oniballoon/reward_level_param/reward_level_param_array.bin` (`RewardTableArray`, 48 level-reward rows)
- `world/data/oniballoon/result_demo_param/result_demo_param_array.bin` (`ResultDemoTableArray`)
- `FirstRewardParamArray` (pack-resolved first-clear rewards for Easy and Normal; Hard first-clear awards Shiny Munchlax via event gift)

## 3. Core Rules & Parameters (Read from Violet 4.0.0)
- **Round timer & carry cap**: `TimeLimit = 120` s per stage; `PlayerHoldFruitsMax = 30` berries held at once; `BalloonAutoRepopTime = 45.0` s.
- **Difficulty tiers**: Easy (`3` stages), Normal (`6` stages), Hard (`10` stages), with solo quota scaling `BaseFruitsNeedNum = 10` × `AdjustMemberNums[0] = 1.0` (multiplayer slots 2–4 scale `1.6 / 1.8 / 2.0`, unused in offline Z-A).
- **Berry-stealing ("Ojama") Pokémon**: 4 species (`Type 0..3` = Skwovet, Munchlax, Greedent, Snorlax) spawn at berry tables when `OblationPopTimingMin..Max` (`45–50%` quota) is reached. Each waits `StartEatSeconds = 3.0` s before consuming berries within `TargetRadius` (`1.5–3.0` m) up to `EatLimitNum` (`3–15`); player chases them off using a roar cone (`RoarDistance = 8.0` m, `RoarAngle = 75.0°`).
- **Scoring formula**: `OblationPoint = 5` per deposited berry, `CrashBalloonPoint = 1` per popped balloon, `LevelClearPoint = 500` per cleared stage, `RemainTimePoint = 25` per remaining second.
- **Rewards & odds**:
  - **Mochi rewards**: `RewardTableArray` (48 rows) rolls by difficulty weight (`DifficultyRating[0..2]` for Easy/Normal/Hard) to award EV/Fresh-Start Mochi (`ITEMID_KIBIDANGO*`), scaled by `RewardDangoNumsAtDifficulty`.
  - **Action bonus rewards**: `RewardActionTableArray` rolls weighted bonus items (EV berries, mints, feathers, Tera shards) using `ActionRewardRate = 30`, `LotteryCrashBalloonCountRate = 100`, `LotteryOblationCountRate = 50`, `RemainTimeRewardRate = 50`.
  - **First-clear rewards**: Easy (3× Nugget + Air Balloon), Normal (Clever Feather + Big Nugget), Hard (Shiny Munchlax gift).

## 4. How Ogre Oustin' Plays in Z-A
- **Stock search result** ([README.md](README.md)): Z-A 2.0.2 has 0 `balloon`/`oniballoon`/`ogre`/`dango` packs — there is no stock balloon-popping minigame.
- **Z-A implementation**:
  - **Entry**: Talk NPC at Kitakami Hall opens a W25C difficulty menu (Easy / Normal / Hard, unlocked sequentially via W7 clear flags).
  - **Arena & controls**: Runs in Kitakami Hall grounds (`p1_dlc1`) using W8 ride dash (`Koraidon/Miraidon`) for traversal and Z-A's `uidata/hud_ryl` countdown timer HUD for the 120 s stage clock.
  - **Balloons & berry tables**: Balloons are staged as Z-A breakable `wazagimmick` targets (color-tagged red/blue/green/gray) that increment the player's berry inventory up to `PlayerHoldFruitsMax`; approaching the central berry-table trigger deposits carried berries and updates quota progress.
  - **Ojama thieves**: Spawned as W5 field Pokémon (`pm0819` Skwovet, `pm0446` Munchlax, `pm0820` Greedent, `pm0143` Snorlax) with target-table patrol; pressing R (or ZL call) triggers the 8 m / 75° roar cone to scatter them.
  - **Payouts**: Stage completion invokes the Lua reward roller backed by `d1_ogre_oustin_reader.py`'s schema contract and presents earned Mochi/items via Z-A's stock `uidatamsg_itemget`.
  - **Offline balance**: Because Z-A is strictly offline, Hard mode (10 stages) uses solo `AdjustMemberNums = 1.0` quotas so a single player can clear all 10 stages without multiplayer.
