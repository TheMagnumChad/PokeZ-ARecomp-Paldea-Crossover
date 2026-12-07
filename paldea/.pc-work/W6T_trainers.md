# W6T: every SV overworld trainer in Paldea as Z-A event-trainer data in `p1_wrld`

*Claude child of Claude-lead in T3, 2026-11-30. All work here was static. No game was launched, no compiler ran and no lock was taken. Raw data and staging stay on D: under `private/w6t/`. Nothing was committed.*

W6T scales the W6C pattern up from 5 hand-placed NPCs to all of Paldea's placed route trainers. It uses the same stock Z-A path, with no host hook and no new code path:

- a placement NPC spawner,
- a `trigger_global` kind-1 talk trigger,
- command 23 EventBattle,
- a `trainer_btl_data` row and a `bae_*` court,
- a kind-12 victory trigger with command 8.

See [W6C](W6C_trainer_battles.md) for how the path was decoded.

**Status:** the W6T stage is built and `--check` is clean. Nothing here is verified in the game yet, and W6C's own a03 native run is still pending.

## Source (read from the player's SV copy at stage time)

The generator reads its SV inputs through `sv_source.fixture_or_selected()` and `W4_area_import.resolve()`. That uses the launcher's configured Scarlet/Violet copy, or the retained Violet 4.0.0 fixture when there is no launcher config. This stage was built from the **Violet fixture**, because the machine has no `crossover.local.json`. The manifest records the source edition, the path and the SHA-256 of every input.

| Input | Use |
|---|---|
| `world/scene/parts/field/streaming_event/world_trainer_/world_trainer_0.trscn` (`_1` must agree) | 273 root ObjectTemplates with the FieldBattleTrainer script `CB48219CD428BE918`: actor (= trdata trid), template `trainer_<class>`, position, Euler rotation |
| `world/data/trainer/trdata/trdata_array.{bin,bfbs}` | Team, AI flags, `moneyRate`, `trainerType`, `battleType`. The live decode equals J's cached JSON byte for byte. |
| `world/data/trainer/trtype/trtype_array.{bin,bfbs}` | Class sex, which picks the `_m`/`_f` model family |

All 273 trainers are singles and all of them join to trdata. They spread across areas 01–26 of Paldea's three provinces.

## Conversion

| SV | Z-A |
|---|---|
| Position | Identity transform, the same as W4/W5 (`p1_wrld` uses Violet coordinates). Y snaps to the W4 heightfield when it is within 2 units of the SV height; otherwise the SV height is kept (see finding 2). Tile `XX_YY` = `x//500`, `-z//500`. |
| Rotation | Yaw only, `[0, yaw, 0]`, written into the spawner SRT |
| Class | `CLASS_MAP` (authored): SV class → Z-A trtype label, model family and `event_battle_type` row. **Every SV class has a Z-A trtype text label**, for example TANPAN "Youngster", STUDENT, KARATE "Black Belt", MOUNTAINGIRL "Hiker", DRAGONTAMER, MANIA "Poké Maniac", RESEARCHER "Scientist", CLEANING "Janitor", WORKERM "Worker", BIRDDRIBER "Driver". `TrainerData.trtype` and `trtype2` hold the project FNV-64 of the label; this is pinned against stock `Ev_m01_0070` = `MSG_TRTYPE_BACKPACKER_F`. So the class name shows with no new text. |
| Model | The family comes from stock usage where Z-A has one: the stock btl → npc → asset → model join gives WORKERM→operator_m, MODEL→tall_f, SKID→schoolkids_m, BIRDDRIBER→driver_m, and so on. Older students map to the generic adult, middle and old bodies. The face/colour variant is a stable hash of the SV id, so neighbouring trainers differ. |
| Team | Members 1–6 use AD's projection rules on the `Ev_m01_0070` donor row:<br>• species must be stock Z-A or a W12 port (W12 `species-keys-01`; slots past 1010 go through `species-remap-01`)<br>• level, sex, ball, ability slot, nature, IVs, EVs and scale are copied<br>• items with no Z-A symbol become NONE (none occurred)<br>• Tera is dropped (none set)<br>• explicit SV moves are kept only if every one has a Z-A real-time move; otherwise all four are `WAZA_NULL` (Z-A level-legal). This happened for 31 of 362 members. |
| AI, reward | The 8 `ai*` flags are copied. `moneyRate` = SV `moneyRate` (stock Z-A event rows use 12–36, so the scale matches). |
| Defeat / rematch | A victory sets `CROSSOVER_W6T_<SVID>_WON`. The talk trigger requires the flag to be unset, so there is no rematch. There are no defeat rows, so a loss takes the native default (W6C open point). |

**Result:** 250 trainers converted, with 362 Pokémon at levels 4–56 (204 W12 ports, 158 stock Z-A species). 23 were skipped:

- **4** are already in W6C (`area01_trainer_tanpan`, `_tanpan_1`, `_sch_infant_f`, `_sch_girl`).
- **19** have a member in a non-zero form. These are Paldean Tauros ×7, Paldean Wooper ×2, female Oinkologne ×2, Oricorio ×2, Lycanroc ×2, Sawsbuck ×2, East Sea Gastrodon, Flabébé, and Low Key Toxtricity. They wait for W12 form ports (`species-remap-forms`).

Every skip is listed with its reason in the manifest.

## Stage (new, layered; nothing sealed is touched)

The stage is `private/w6t/overlay/mods/w6t-paldea-trainers`: 652 files, 8.6 MB. Manifest `overlay-manifest.json` SHA-256 is `391f0f5d228fbba6090f0bf1639ceaeee0994a44d2c1d816526fa2bf137f850f`.

- **Base = W6C stage.**
  - W6C's 23 files are checked against W6C's own manifest (SHA `1df5d845…2c9b`) and copied.
  - W6T rows are appended to W6C's copies of trdata, btl, talk, result, placement and asset.
  - The same readback checks as W6C apply: every existing row is unchanged and in order, and every new row reads back.
  - W6T is a superset of W6C: **mount W6T instead of W6C, never both.** The layer refuses member clashes.
- **Won flags → `event_flag.bin`.**
  - Stock has 1,527 records against a save bound of 2,048 (AI_save_bounds.md). W6T adds 250, which leaves 271 spare.
  - W7's `system_flag` overlay (W6C's carrier) has only about 151 free.
  - Stock Z-A uses event flags in both victory command 8 (102 rows) and talk `flag_condition` (17 rows).
  - Names are checked for repeats and FNV collisions across all five Z-A flag tables and the W6C/W7 system table.
- **Scenes.**
  - Container `p1_wrld/sub_scene/p1_wrld_w6t_npc` holds one empty holder (`p1_wrld_w6t_place_npc_object`, the W6C shape) and **62 per-tile spawner leaves** (`p1_wrld_placement_npc_spawner_w6t_XX_YY`).
  - Leaves are split by tile, so a failure can be bisected and the set can move later to the stock `GridStremingGroup` form.
  - The spawner donor is W6C's 24-character `t1_placement_npc_spawner_always` ObjectTemplate. Each clone gets an equal-width rename `spawner_pld_w6t_NNNNNNNN`, a new glue GUID and new object ids.
  - There is one court per trainer, `bae_pld_w6t_NNNN`, cloned with `W6C_build.court`.
- **Root patch.** At mount time, on the private QA copy only, the layer appends **two** SubScenes (the W6C container and the W6T container). Dry check: `p1_wrld.trscn` and `_0` grow from 21,748 to 22,228 B.

## Commands (codex 3.12 python, `-B`, `PYTHONIOENCODING=utf-8`)

| Command | Effect |
|---|---|
| `W6T_trainers_test.py` | 13 fixture unit tests of the pure functions: ids/widths, transform, yaw, class map, variants, moves, species, member/trainer projection, cluster pick, FNV pin. **OK.** |
| `W6T_trainers.py` | Summary from the dumps; writes nothing |
| `W6T_trainers.py --check` | Rebuilds in memory from the dumps and compares with the stage; writes nothing. **0 mismatches, manifest equal.** |
| `W6T_trainers.py --stage` | Writes `private/w6t` (refuses stale files) |
| `W6T_trainers.py --specs` | Writes the control and the lead spec below |
| `W6T_trainers.py --dry-check <control>` | Stage SHAs, root patch in memory, travel tables. **OK:** 652 files, 2 roots, 2 travel tables. |
| `W6T_trainers.py --run <control>` | Lead slot only; layer key `w6t_ingredient` |

## Native spec (lead slot; hidden, muted, private copy of `lumiose-open-01`)

1. **`W6T_w6t-trio-a01-spec.json`** (`paldea-unified-za-w6t-trio-a01`, control `W6T_w6t-trio-a01.json`, 18 captures, stop 17200, timeout 2400 s, `link_readonly_w4_assets: true` as in BU a03, so the 2.35 GiB W4 copy is not made again).
   - **Trio:** this is the converted-trainer cluster nearest the Poco start and the beach, on tile 04_02, about 630 units south-west of Poco:
     - **anchor** `area01_trainer_sch_infant_m` (Student, schoolkids_m, Azurill Lv4 + Houndour Lv5)
     - `area01_trainer_cleaning` (Janitor, operator_m), 63 units away
     - `area01_trainer_mountain` (Hiker, backpacker_f), 72 units away
   - **Inputs:**
     - Start 2 units +x of the anchor, at (2276.193, 72.21, −1165.13).
     - Boot, then W6C's four-direction talk at f9200 and A presses through the intro.
     - ZL + Y/X/A/B from f10400 to f13800, then win text.
     - Second talk at f15600, a camera pan with 5 × `RSTICK_RIGHT:50` from f16150, and `STICK_UP:500` from f16650.
   - **Pass:**
     1. At f8900/f9260 the anchor is visible, and the read log has `p1_wrld_w6t_npc`, leaf `…_w6t_04_02`, holder and `tr0047…schoolkids_m`.
     2. Talking starts EventBattle (`tr_schoolkids` intro, `bae_pld_w6t_0006` court).
     3. Azurill, then Houndour, are sent out and defeated, and the field returns.
     4. The second talk does not battle (`CROSSOVER_W6T_AREA01_TRAINER_SCH_INFANT_M_WON` set in `event_flag`).
     5. The pan and walk captures (f16100–f17100) show the Janitor and Hiker models. Otherwise the read log shows `tr0035…operator_m` and `tr0056…backpacker_f`.
   - **The walk is best effort.** The camera heading after travel is unknown, so a later run starting beside `area01_trainer_cleaning` is the fallback for the second battle.
   - **Prerequisite:** run it after W6C a03, or alongside it. A W6C failure in placement or talk would fail here the same way and should be read with W6C's failure table.

## Findings

1. **Z-A already carries the SV trainer classes.** Its `trtype` message file keeps 90 labels, including every Paldea route class. No class text is needed. Names are a different matter: `TRNAME_AREA*` has no Z-A text, so the battle shows the class only. This is the same open point as W6C, and the fix is W17 text.
2. **The W4 heightfield is wrong on some tiles.** `W4_area_import.read_tile` + `tile_origin` returns heights about 300 units off (or 0) at 37 trainer sites on tiles 01_02 (12), 05_06 (5), 02_06 (4), 06_03, 06_07 and 9 others, while the SV source height is plausible. `W4_streamed_world.ground_point` uses the same lookup, so travel starts on those tiles would be wrong too. W6T falls back to the SV height there. W4 owner: check the heightmap layout or the origin for those tiles.
3. **The SV trtype sex is FEMALE for mountain, dragontamer, musician and chef.** The family follows the data: backpacker_f, elite_f, tourist_f, waitress_f. Check the look in the captures.
4. **This W6T stage uses 250 of the 521 spare `event_flag` records.** W7 should treat the remaining 271 as the reserve.

## Open points (not verified natively)

- Everything that is open for W6C: the placement loop in an added area, kind-1 dispatch for new npc ids, `flag_condition` and command 8 (here on `event_flag`), courts on slopes, and loss behaviour.
- **Load:** 250 always-linked spawners in 62 leaves. Stock spawners spawn on their `OuterPlayerTrigger`, so the cost should scale with proximity, but this is unmeasured. The fallback is the `GridStremingGroup` form (`t1_place_npc_streaming`).
- **Sight battles** (SV eye contact) are not staged, the same as W6C.
- **The 19 form trainers** wait for W12 form ports.
- **A Scarlet copy** will reproduce from its own data. Its trdata may differ in version-exclusive species; restage and `--check` on that copy.

## Fix 2026-11-30 (supersedes the stage and spec above)

- The stage above (`private/w6t`, `paldea-w6t-trainers`) and `W6T_w6t-trio-a01` are **retired**. Each spawner clone got a new GluePlugin GUID, but that string is the stock spawner glue type (`c9a177e9...`), so no NPC could spawn (W6C yng1-a02).
- The new stage is `private/w6t-02` (`paldea-w6t-trainers-02`), built on W6C-02 with the stock glue. `--check` is clean and `W6C_spawner_test.py` passes (255 spawners). The lead spec is `W6T_w6t-trio-a02-spec.json`; run it after `W6C_w6c-npc-proof-01`.
- Finding 2 is resolved: the heightfield lookup is correct. The misses are SV canyon, hole and rock models. `ground_y` now uses the shared `W4_area_import.height_at`. See the Fix section of [W6C](W6C_trainer_battles.md).
