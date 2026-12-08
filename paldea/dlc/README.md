# Paldea DLC Campaigns (Roadmap Phase P5 — Stages D0 & D1)

This directory contains the self-contained specifications, story beat tables, read-only local data readers, and synthetic unit tests for **The Teal Mask** (Kitakami), **The Indigo Disk** (Blueberry Academy), and **Mochi Mayhem** (Epilogue).

No game files, keys, saves, screenshots, dialogue text, or dumped tables are committed here. Every reader script reads from the developer's own local Violet/Scarlet 4.0.0 + DLC and Legends Z-A 2.0.2 + Mega Dimension copies, and every unit test runs purely on small made-up fixtures.

## Contents

### Stage D0 — Story Beat Tables
- [D0_teal_mask.md](D0_teal_mask.md) — Complete Kitakami main campaign (`sdc01_0000`–`sdc01_0490`, `sdc01_side01_010`–`030`, `sdc01_3gods_a/b/c`) plus Kitakami post-game & side arcs (Loyal Three captures `s1_sub_011/012/016`, Ogre Clan `s1_sub_017`, Bloodmoon Ursaluna `s1_side02_0000`–`0060`, Billy & O'Nare `s1_sub_003/006/009`).
- [D0_indigo_disk.md](D0_indigo_disk.md) — Complete Blueberry Academy & Area Zero Underdepths campaign (`sdc02_0000`–`sdc02_0370`, `sdc02_4kings_a/b/c/d_01`–`04`) plus post-game arcs (Crystal Pool Professor coda `s2_sub_042`, Perrin's Area Zero Paradoxes `s2_side02_0000`–`0030` covering both editions, Snacksworth's 25 legendaries `s2_sub_012`, Meloetta `s2_sub_003`, Blueberry Pokédex diploma `s2_sub_010`).
- [D0_mochi_mayhem.md](D0_mochi_mayhem.md) — Complete Mochi Mayhem epilogue (`s2_side01_0000`–`s2_side01_0200`) ending with Pecharunt capture (`su2_dokutarou`) and `FSYS_SCENARIO_LAST_EPISODE_CLEAR`.
- [readers/d0_story_reader.py](readers/d0_story_reader.py) — Extracts and cross-checks campaign beat metadata, flags, trainer rosters (with doubles-only move flagging), and event battles directly from a local SV 4.0.0 RomFS.

### Stage D1 — Minigame & Feature Specs + Readers
| Feature | Spec | Reader Script |
|---|---|---|
| Ogre Oustin' | [D1_ogre_oustin.md](D1_ogre_oustin.md) | [readers/d1_ogre_oustin_reader.py](readers/d1_ogre_oustin_reader.py) |
| The Loyal Three Fights | [D1_loyal_three.md](D1_loyal_three.md) | [readers/d1_loyal_three_reader.py](readers/d1_loyal_three_reader.py) |
| Blueberry Quests (BBQs) | [D1_blueberry_quests.md](D1_blueberry_quests.md) | [readers/d1_bbq_reader.py](readers/d1_bbq_reader.py) |
| The Item Printer | [D1_item_printer.md](D1_item_printer.md) | [readers/d1_item_printer_reader.py](readers/d1_item_printer_reader.py) |
| The League Club Room | [D1_league_club_room.md](D1_league_club_room.md) | [readers/d1_league_club_reader.py](readers/d1_league_club_reader.py) |
| The Synchro Machine | [D1_synchro_machine.md](D1_synchro_machine.md) | [readers/d1_synchro_reader.py](readers/d1_synchro_reader.py) |
| The Four Elite Trials | [D1_elite_trials.md](D1_elite_trials.md) | [readers/d1_elite_trials_reader.py](readers/d1_elite_trials_reader.py) |

## Standing Rules Applied Across All Beats & Specs

1. **Stock Z-A mechanisms first**: Talk windows (`ik_message/dat/<lang>/script/*` via W7S message conversion + `ik_event` talk rows), pre-battle call (`-tf21`: `API.SFF1F87E112A4234D(7)` before command `23`), trainer battles (`za_trainer_btl_data_global.bin` / `trigger_trainer_battle_global.bin`), Rogue-Mega-style bosses (`boss_btl_data_global.bin` / `trigger_boss_battle_global.bin` / W9 command `39`), multi-phase final bosses (`last_btl_data_global.bin` / `trigger_last_battle_global.bin`), scripted field captures (`wild_btl_data_global.bin` / W5 fixed wild spawners), cutscenes (`world/ik_data/demo/demo_player/demo_player_array.bin` + `ik_demo`), flags/work persistence (`ik_event/bin/flag/{system_flag,event_flag}.bin` + `ik_event/bin/work/system_work.bin` via W7).
2. **Real-time singles**: Every SV `_2vs2` double battle becomes Z-A real-time singles. Ally-only / doubles-only moves (`WAZA_TEDASUKE` Helping Hand, `WAZA_DEKOREESYON` Decorate, `WAZA_IKARINOKONA` Rage Powder) are stripped from trainer loadouts. Abilities are omitted except hard-wired passives (W22): **Ogerpon** (mask-locked Tera types & Embody Aspect stat boost) and **Terapagos** (Tera Shift form change, Tera Shell full-HP mitigation, Teraform Zero).
3. **No version exclusives**: Both Scarlet and Violet encounters are enabled on the same save (Underdepths barrier guardians Sandy Shocks + Iron Thorns; Perrin's Gouging Fire + Raging Bolt + Iron Boulder + Iron Crown; all 25 Snacksworth legendaries).
4. **SV animations preserved**: All SV cast members retain their SV model & motion packs via W24 (`tr1000`/`tr1001`/`tr1002` Kieran, `tr1010`/`tr1011` Carmine, `tr1020` Perrin, `tr1030` Briar, `tr1050` Drayton, `tr1060` Cyrano, `tr1070` Amarys, `tr1080` Lacey, `tr1090` Crispin, `tr1350`/`tr1360` Grandparents, `tr1390` Caretaker, plus Paldea cast `tr0040`/`tr0050`/`tr0070`/`tr0080`/`tr0170`/`tr0190`/`tr0880`).

## Z-A 2.0.2 + Mega Dimension Stock Mechanism Search Audit

Per the rule *"Before writing 'Z-A has no X', show the search you ran"*, every Z-A capability and gap cited across D0 and D1 was verified by enumerating all **13,181** packs in `arc/data.trpfd` and all BFBS reflection schemas across `arc/ik_event*` (22 packs), `arc/worldik_data*`, and `arc/avalon*` from a local Z-A 2.0.2 + Mega Dimension RomFS image:

| Query family (case-insensitive substring over all 13,181 Z-A `data.trpfd` pack names + BFBS roots) | Matches in Z-A 2.0.2 + Mega Dimension | Verified Z-A Stock Mechanism or Proven Gap |
|---|---|---|
| `ik_event`, `trigger_main`, `trainer_battle`, `boss_battle`, `last_battle`, `wild_battle`, `bousou`, `demo_player`, `ik_demo`, `npc_motion` | `ik_event`=22 packs (279 members in `dimension_task_point_rate.bin.trpak` incl. `system_flag.bin`, `event_flag.bin`, `system_work.bin`), `bousou`=104, `boss_battle`=2, `last_battle`=23, `trainer_battle`=3, `wild_battle`=2, `demo_player`=1, `ik_demo`=209, `npc_motion`=1 | **Stock available**: Full story triggers, talk rows, `-tf21` trainer battle dispatch, Rogue Mega boss phases, multi-phase final boss, scripted wild encounters, cutscene player, NPC motion presets. |
| `quiz`, `question`, `trivia` | `quiz`=7 (`worldik_sceneeffectfieldeventquiz*`, `ik_effectdatafieldeventquiz*`, `t1_g11_substationquiz_replace01.imap`), `question`=0, `trivia`=0 | **Stock available (partial)**: Z-A has stock field quiz event effects & choice-talk windows; no 3D bone-pointer camera picker (so Lacey's quiz maps cleanly to Z-A talk-choice + stock `quiz` field feedback effects). |
| `mresearch`, `dimension_task`, `royale_card`, `mission` | `mresearch`=11 (`uidatamresearch*`), `dimension_task`=1 (`ik_event/bin/dimension_task_point_rate/dimension_task_point_rate.bin`), BFBS `ik.fb.royale_card.RoyaleCardTableDataDBArray` in `area_config_data.bin.trpak` | **Stock available**: Z-A has Mable's Research tasks, Hyperspace Dimension timed tasks, and Royale bonus cards — direct fit for Blueberry Quests (BBQs) and repeatable objectives. |
| `cook`, `donut`, `flavor`, `sandwich`, `picnic`, `recipe` | `donut`=101 (`uidatadonut_shop*`, `bag_donut_top`), `cook`=11, `flavor`=12 (`worldexldonutflavor_lottery/flavor_lottery.bin`), `sandwich`=0, `picnic`=0, `recipe`=0 | **Stock donut/flavor menu; no SV sandwich builder**: Z-A Mega Dimension ships a stock flavor-crafting UI (`donut_shop_cooking` + `flavor_lottery`), while W26 already replaces SV's sandwich minigame with a recipe/ingredient picker. |
| `lottery`, `gacha`, `printer`, `item_machine`, `capsule` | `lottery`=10 (`sd8010_lotterygate` cutscene + `flavor_lottery.bin` + `DimensionZoneLottery` / `DimensionSpecialLottery` / `DimensionUniqueLottery`), `gacha`=0, `printer`=0, `item_machine`=0, `capsule`=0 | **No stock item-printer UI**: Z-A has lottery tables & `sd8010_lotterygate` celebration demos + `uidatamsg_itemget`, so the Item Printer runs as a W25C-style talk/menu interaction + Lua weighted roller + stock `msg_itemget` presentation. |
| `balloon`, `oniballoon`, `ogre`, `dango`, `mochi` | `balloon`=0, `oniballoon`=0, `ogre`=0, `dango`=0, `mochi`=0 | **No stock balloon-popping minigame**: Ogre Oustin' must be staged in Kitakami (`p1_dlc1`) using Z-A's `hud_ryl` timer HUD + breakable `wazagimmick` targets + wild spawners for Skwovet/Greedent/Munchlax/Snorlax thieves + `W8` ride dash. |
| `flight`, `glide`, `race`, `ring`, `course`, `time_attack`, `timetrial` | `glide`=1 (`ef_chara_glide.ptcl`), `ring`=4 (cosmetic ring/evo ring/springbone only), `flight`=0, `race`=0, `course`=0, `time_attack`=0, `timetrial`=0 | **No stock aerial ring time-trial system**: Amarys's Flying Time Trial reuses W8 ride flight/glide + Z-A's `hud_ryl` timer + placed ring checkpoint triggers (same timed-gate pattern staged by DZ for Glaseado). |
| `club`, `remodel`, `furniture`, `interior`, `decor`, `room_custom` | `interior`=1, `club`=0, `remodel`=0, `furniture`=0, `decor`=0, `room_custom`=0 | **No stock room-remodeling UI**: League Club Room uses EB's imported Club Room (`p1_b2_club`) + Z-A's `ik.fb.map_replace.MapReplaceDataDBArray` / layout swap per style flag + W25C menu for the League Club PC board. |
| `synchro`, `letsgo`, `poke_control`, `possess` | `synchro`=0, `letsgo`=0, `poke_control`=0, `possess`=0 | **No stock Z-A Synchro mode**: Handled by the existing crossover Synchro host hook (`paldea/.pc-work/Synchro_teaser_play.py`, `Synchro_attack_evidence.py`, release 57). |

## Running Tests & Readers

Run all synthetic tests (requires no game files and no Oodle DLL):
```sh
python -I -B -m unittest discover -s paldea/dlc/tests -p "test_*.py"
```

Run any reader against your own local Violet/Scarlet 4.0.0 `romfs.bin` (or unpacked `romfs/` directory) with `ooz.dll` built from `third_party/ooz`:
```sh
python -B paldea/dlc/readers/d0_story_reader.py --sv /path/to/violet/romfs.bin --ooz /path/to/ooz.dll
python -B paldea/dlc/readers/d1_item_printer_reader.py --sv /path/to/violet/romfs.bin --ooz /path/to/ooz.dll
```
