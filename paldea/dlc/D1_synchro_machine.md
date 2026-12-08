# D1 Feature Spec — The Synchro Machine

## 1. Overview & Unlock
- **Location**: Terarium Central Plaza (`p1_dlc2`).
- **Unlock quest**: Side event `s2_sub_041` (talk to the Synchro researcher at Central Plaza).
- **Flags**: `FEVT_S2_SUB_041_GUIDE_TALK` (intro spoken), `FEVT_S2_SUB_041_TUTORIAL` (tutorial roam & auto-battle complete), **`FSYS_SYNCHRO_POKEMON_ENABLE`** (permanent Synchro Machine unlock).
- **Reader script**: [readers/d1_synchro_reader.py](readers/d1_synchro_reader.py)

## 2. SV Source Assets Read Dynamically
- `script/lua/bin/release/main_dynamic/main_dynamic.blua`: `s2_sub_041` tutorial sequence & flag writes.
- `message/dat/English/script/s2_sub_041.tbl` (32 tutorial/NPC message labels) and `message/dat/English/script/synchromachine.tbl` (4 runtime UI prompt labels).
- `effect/appli/synchro_machine/synchro_start/synchro_start.trtml` (+ `synchro_start.ptcl`, `_0.trsot`, `_1.trsot`): activation transition effect.
- Note: Unlike Ogre Oustin' or the Item Printer, SV stores Synchro Machine locomotion/camera states directly in native code (`synchro_long_{l,ll,m}_{,fly,swim,sleep,drunk}` in `exefs/main`) rather than a standalone `world/data/` FlatBuffer table.

## 3. Core Rules (SV Contract)
- **Eligibility**: Available anywhere in the Terarium (`p1_dlc2`) after `FSYS_SYNCHRO_POKEMON_ENABLE` is set; uses the lead healthy party Pokémon.
- **Activation**: Hold `L` + press `R` (or quick-slot trigger) to transfer camera and direct movement control from the trainer to the lead Pokémon; trainer remains stationary at the anchor point.
- **Actions while synchronized**:
  - Direct movement (walk/run/swim/fly according to species locomotion tags).
  - Attack / auto-battle wild Pokémon (`Y` / attack buttons) without entering a turn-based screen; wild Pokémon fainting yields EXP & drop items; **shiny wild Pokémon cannot be KO'd** in Synchro auto-combat (safety rule preserved).
  - Emote / cry action (`A` / face button).
- **Return to trainer**: Press `L + R` again (or exceed max tether/zone boundary, or trigger a story/menu interrupt) to cleanly restore camera and input to the trainer at the saved anchor pose.

## 4. How the Synchro Machine Plays in Z-A
- **Stock search result** ([README.md](README.md)): Z-A 2.0.2 has 0 `synchro`/`letsgo`/`poke_control`/`possess` packs — no stock Z-A Synchro mode.
- **Direct integration with existing crossover Synchro workstream**:
  - The project ALREADY has a native Z-A Synchro host implementation (release 57; see `paldea/.pc-work/Synchro_teaser_play.py`, `Synchro_attack_evidence.py`, and `test_synchro_attack_evidence.py`) that hands movement and real-time attacks to the controlled Pokémon while tracking `[synchro-body]` handles (`controlled`, `slot`, `trainer`) and `[dash-accepted]` / `[synchro-preview]` damage telemetry.
  - **DLC wiring required for D2/D4**:
    1. Stage `s2_sub_041` researcher NPC at Central Plaza (`p1_dlc2`) with W7S-converted talk labels from `s2_sub_041.tbl`.
    2. Gate activation of the native Synchro host hook on `FSYS_SYNCHRO_POKEMON_ENABLE` (set once `s2_sub_041` tutorial completes).
    3. Use Z-A's native real-time move dispatch while synchronized (matching `Synchro_attack_evidence.py`: verifies damage > 1, forward dash displacement for dash moves, and trainer-vs-controlled separation for ranged moves).
    4. Enforce clean recovery to trainer control on cancel, area warp, or battle start, plus shiny-protection guard on wild KOs.
