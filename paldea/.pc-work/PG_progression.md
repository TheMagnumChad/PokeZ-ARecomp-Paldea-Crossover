# PG: battle outcomes to quest progression (story gaps #1 and #3)

*Claude implementation child (T3). Static only: no game, native job, compiler or lock; nothing committed; no pinned file or sealed stage changed. The cut-off PG child had left no files, so this starts fresh. Decode scratch and stages are on D: under `private/chatgpt/PG/`.*

## What Violet writes (decoded from its Lua)

**Gym leader** (`main_dynamic`, one function per gym): the script returns right after the battle call on a loss, so a loss writes nothing. A win gives the TM and then clears `WEVT_GYM_<K>_CLEAR`. The badge dialogue is picked by badge count. Money is the battle's TrainerData `moneyRate`.

| Gym | mushi | kusa | denki | mizu | normal | ghost | esper | koori |
|---|---|---|---|---|---|---|---|---|
| SV item (TM) | 348 | 347 | 375 | 349 | 352 | 2174 | 2180 | 2184 |

**Nemona** (`champ_0060` / `0110` / `0128`, trainers `rival_04/05/06_<starter>`): her lines place these before the third, fifth and seventh gyms (2, 4 and 6 badges). The battle completes on a **win or a loss**, and both paths give the item: Full Heal ×3, TM171 Tera Blast ×5, Max Potion ×3. The 2/4/6 thresholds come from her dialogue; the event trigger data that starts these scenes was not decoded.

**Team Star** (the `WEVT_DAN_<crew>_CLEAR` scenes): TM item 389 (Segin), 365 (Schedar), 2162 (Navi), 406 (Ruchbah), 2227 (Caph), then the crew's clear work.

**Titans:** a small function per Titan clears `WEVT_NUSHI_<K>_CLEAR`. No bag item was found on that path.

`--source-check` re-reads the gym, Star and Nemona item ids from the Lua and passes.

## How stock Z-A handles win-dependent results

- `trigger_trainer_battle_global`: **kind 12** is victory and **kind 13** is defeat, keyed by battle id. Boss finishes are **kind 20** in `trigger_boss_battle_global`.
- A branch's conditions are the once-only guard (stock quest rows test a work, then set it to 255).
- Commands: 8 sets a flag, **9 sets a work**, 25 gives an item.
- A loss with no own row hits the default row: `GameOverEventBegin`, 21, `GameOverEventEnd`, a debug flag, `SYS_GAMEOVER_RESET` (whiteout).
- A battle that continues after a loss uses `61 [x,y,z,yaw]` plus `27 [BATTLE_LOSE_STAY]` (stock sub-quest 61).

## What PG stages

`pg-progress-01-tf7-<qa-open|production>/{stock,compass}`: all four are built and pass `--check`. It layers over the W25 `-tf7` field releases (DK, W6T and W6C `-09` under them), 46 files plus 2 boss files.

- **Leader win:** a row ahead of DK's sets the DK won flag, the DD badge flag, `WEVT_GYM_<K>_CLEAR=1` and one TM. It also sets `CROSSOVER_PG_BADGES_2/4/6` from the badges already held. Guards require both won and badge to be clear; otherwise it only closes the talk and pays nothing.
- **Leader loss:** an explicit copy of the stock whiteout row, with no writes. DK's talk still starts the battle, so retry works.
- **Nemona:** one NPC at each of the eight gym exteriors, present only while a battle is due (placement conditions plus Fix 7 trainer and court). Talking starts the singles battle for your starter, earliest unfinished first. Win or loss sets `CROSSOVER_PG_NEMONA_0N_DONE` and gives the item once. Compass uses the option 1 teams.
- **Works:** `system_work.bin` is W7's `w7-sv-work-01` table, unchanged.
- **Bosses** (`boss/romfs`, over `w9-boss[-c]-cu01-dg01`): a Titan finish sets `FEVT_NUSHI_<K>_EVENT_END`. A Starmobile win sets DG's mirror, `WEVT_DAN_<K>_CLEAR=1` and the TM. All are once-only and a loss writes nothing. It needs `w7-sv-flags` mounted.

`--check` rebuilds and compares every file, then simulates: all 128 prior-badge sets per leader variant, repeat wins, loss and retry, Nemona for every site, badge count, starter and outcome, and the ten boss finishes. W6F_check passes on all four. The simulation assumes the first matching row wins; the game's behaviour there is unproven.

## Native specs (queued in `D:/Games/Paldea/temp/held-after-yng1-a10.txt`)

| Spec | Proves | Stop / captures |
|---|---|---|
| [PG_pg-badge-a01-tf7-spec.json](PG_pg-badge-a01-tf7-spec.json) | QA-open Katy win, then save: won, badge, work=1, exactly one Pounce TM, money up, no 2-badge milestone | 15800 / ≤18 |
| [PG_pg-badge-c01-tf7-spec.json](PG_pg-badge-c01-tf7-spec.json) | Continue that save and talk to Katy: no rematch pay, same badge, work, TM and money | 10580 / ≤18 |

- Run a01 first. c01 seeds from its save, so BF lint on c01 reports the missing seed until then. a01 lints OK and both pass `--dry-check`.
- Hold both until `w6c-yng1-a10` shows a Fix 7 battle.
- a01 reuses DK's Katy input, so it assumes the same approach still reaches Katy with W25's gym trainers 3 m away.
- c01's no-battle result needs a look at its captures: unchanged money and TM alone would also fit a talk that never reached Katy.

## Native unknowns

- Whether only the first matching result row runs. If DK's row also runs, a01 would show two TMs.
- Command 9 on newly registered works, and their save and Continue (this also covers W7's pending TR-W7-3a).
- Result rows with 65 branches (stock has at most 2).
- Placement NPCs appearing after a flag changes without an area reload.
- `BATTLE_LOSE_STAY` for our trainer battles, and the kind-20 row order.
- No native loss run is scripted. Loss behaviour is checked statically only.

## Differences from SV, and what is left

- **#3 is only complete on the award side.** All eight leader wins award badges. In `-tf7`, W25 `production` still lacks the Cortondo, Artazon, Levincia, Cascarrafa and Glaseado tests: the b2 field stages and DZ's Glaseado have no merged `-tf7` release. PG touches leader results only, so it carries over once that release exists (point `lower()` at it).
- Tera Blast is given once, not five times (Z-A TMs are reusable).
- `WEVT_*_CLEAR=1` is assumed; SV's value ladder is not decoded.
- Titans: the flag is set at the last battle phase, not after the picnic. `WEVT_NUSHI_*` is not in W7's work table. Herba Mystica and ride unlocks are not wired.
- Nemona has no SV dialogue or SV model yet, her Tera is inactive, and she never blocks the gym.
- Badges already on a save set no milestone; only wins after PG do.
- The boss sub-layer has no mount runner or native spec.

## Commands

```
python -B PG_progression.py --stage --check [--compass] [--gate qa-open|production]
python -B PG_progression.py --source-check
python -B PG_progression.py --specs
```
Set `BX_SV_FIXTURE=1`. Existing PG stages are never rewritten.

## EU boss progression

EU_boss_progression.py mounts the W9 stage into a fresh private QA copy, registers W7 flags and installs the combined PG/DG boss results and pinned work registry. The production mount uses w9-boss-cu01-dg01. The Dragon QA mount uses the W9 converted Absol arena chain. The five Star clears retain the DG guard, EG clear work and single TM award. Run EU_boss_progression.py --check for static trigger decoding and repeat-guard checks.

EU_dragon_clear_a01-spec.json schedules the finish, menu save and private save readback. The source is the W9 t1tc-10 rerun. Its final button presses were shortened to fit the 15800-frame cap. The new save timing is untested.
