# GW · trainer-battle stall that follows the lead's moves (a20–a22)

*Claude implementation child (T3), 2026-12-01. Static only: no game, native job, compiler or lock. Nothing was committed.*

## Result

- **Our move data is not the cause: these runs mount none.** The a22c QA copy mounts only `w12-sv-pokemon`, `w16-overworld-behavior` and `w6c-paldea-trainers` (`game.log` `[fs] mod:` lines). The W6C layer builds the same stack for the other a20–a22 runs.
- None of those mods overrides `avalon/data/waza_array.bin`, `WazaParam`, `PersonalWazaParam`, `AttackParam`, `BulletParam` or any `ew####` timeline. These are stock Z-A bytes. W20 `moves-03` is not mounted.
- W12 does override `oyabun_waza.bin` (Alpha moves). It is mounted in battling and stalling runs alike.
- **No broken record was found, so there is no move-conversion fix stage and no fixed-Spinarak spec.**

## Stock records (2.0.2 `romfs.bin`)

- Checked: Water Gun 55, Bubble Beam 61, Absorb 71, Infestation 611, Rock Throw 88, Rock Blast 350, Shadow Sneak 425, X-Scissor 404, Tackle 33, Growl 45, Gust 16, Quick Attack 98.
- Each has 2 `WazaParam` rows, 2 or 3 `PersonalWazaParam` rows and 2 or 4 `AttackParam` rows.
- Every `BulletID` in each timeline exists in `BulletParam`.
- All 46 timeline and bullet-template references resolve (templates are stored as `<name>_/<name>_0.trsot`).

How Infestation differs from the moves that battle (a difference, not a proven cause):

| Field | Infestation | Water Gun / Bubble Beam |
|---|---|---|
| `playWazaMoveType` | 1 | 3 |
| `wazaRangeMin`–`Max` | 0.5–2.0 | 1.0 or 0.5 – 99 |
| `effectTime` | 20 | 0 / 8 |
| Ailment | `sickID` 8, 100 %, `valueEffectRatio` 8 | none |
| Attack tags | includes `まとわりつく用交代不可` (clinging, no switching) | water (small / medium) |

Stock `Ev_m03_1300` (a22a) carries this same Infestation record.

## Reads after the battle's `cmn_pokeball_dummy_00` (a22c vs a20c)

- The only battle-asset difference is the move timelines: a22c reads `ew0611`, `ew0088`, `ew0350`; a20c reads `ew0055`. Both read `ew0061`.
- a22c also reads a few character files that a20c does not read after that point.
- All three of a22c's move timelines are read, followed by the same `cmn_*`, `es020` and field reads as a20c. The trace shows no missing load.
- `game.log` shows no error line that separates the runs.

## What the run results support

- Infestation leads every stalling party (a22a, a21b, a22c) and no battling one (a20c, a22b).
- Rock Throw and Rock Blast appear only in a22c.
- The stall/battle verdicts are the lead's; I did not re-review captures.

## Bisect specs

Ready list: `D:/Games/Paldea/temp/gw-ready.txt`, a22f first. Each is a22c with only `poke1`'s moves changed.

| Spec | Stage | Binacle L16 moves | Readout |
|---|---|---|---|
| `W6C_w6c-yng1-a22f` | `paldea-w6-trainers-22f` → `private/w6c-22f` | Infestation, Water Gun | Stalls: Infestation alone triggers it. Battles: Infestation alone is not enough. |
| `W6C_w6c-yng1-a22e` | `paldea-w6-trainers-22e` → `private/w6c-22e` | Rock Throw, Bubble Beam, Rock Blast, Water Gun | Battles: the rock moves are cleared. Stalls: one of them stalls too. |

a22f also has two moves instead of four. a20c already battles with two, so the count should not confound it.

**If a22f stalls:** the data is stock, so look at how the game or the recompiled runtime handles Infestation at send-out, not at the move conversion. An unmodded stock run of a trainer with an Infestation lead would separate our setup from the runtime; none is recorded here.

## Build and checks

- Generator: `W6C_build.py`, additive only (`TRAINER_STAGE_22E/22F`, `GW_MOVES`, same `fix20_trdata` path as -21c). It is a shared, already-modified file.
- `--check` is clean on -22e and -22f; sealed -21a, -21b and -21c still reproduce.
- Against -21c, only `trdata_array.bin` differs, and only in our row's `poke1` moves.
- `W6F_check.py --self-test`: 43 checks, none failed.
- `BF_spec_lint.py --deep`: OK on both, with the existing 254-character `MAX_PATH` warning (< 260).
- `W6C_t1_run.py --dry-check`: passes on both.
- The spec JSON files were copied from a22c's; `W6C_t1_run.py` was not changed.
