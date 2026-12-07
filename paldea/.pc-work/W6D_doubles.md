# W6D · SV double battles as Z-A singles

*Claude child of Claude-lead in T3, 2026-11-30. Static work only: no game, native job or compiler was started, no lock was touched, and nothing was committed. All staging is new and on D:. No sealed or existing stage was changed.*

## Decision

The user decided on 2026-11-30: "I'd rather just rework all double battles into singles."

W13's two-opponent plan (variants A and B in [W13_doubles_plan.md](W13_doubles_plan.md)) is **dropped**. No two-opponent battle row, companion NPC or `event_battle_type` clone is built.

## What `--doubles` does (W6T_trainers.py)

| Mode | Effect | Stage names |
|---|---|---|
| `singles` (default) | Each SV/Compass double becomes an ordinary single trainer battle. It uses the same W6T path as every other trainer: one NPC, the normal single `trainer_btl_data` row cloned from `npc_trainer_rankV_rankup`, a kind-1 talk trigger, a won flag and a kind-12 victory trigger. | `w6t-ds01` (stock), `w6t-c-ds01` (Compass), `w6t-dlc-ds01`, `w6t-dlc-c-ds01`. Every stage name ends in `-ds01`. |
| `skip` | The pre-W6D policy. Stages reproduce byte-for-byte. | Unchanged: `w6t-03`, `w6t-c02`, `w6t-dlc-02`, `w6t-dlc-c02` |

`--run` and `--dry-check` read the mode from the control's stage name (`-ds01` means singles) when no `--doubles` is given. The mode is also passed through `W6T_DOUBLES`. This means CQ's and CM's existing skip-mode specs still mount their own stages.

For each converted double, `project_trainer(..., doubles='singles')` does the following:

- **Party.** The whole SV party goes on the one TrainerData row in SV slot order (poke1..poke6). The same admission rules as singles apply: species and forms, moves, items and Tera dropped.
- **Trainer.** The class, model, name label, `moneyRate` and AI flags come from the trainer itself. `aiDouble` is forced off.
- **Flag.** The won flag is the same, and there is no rematch.
- **Manifest.** The record carries `double_as_single: true`, and the manifest has a `doubles` block.

**Merging and trimming.** Every placed SV double, in Paldea, Kitakami and Terarium and in both profiles, is one trainer actor that joins exactly one `trdata` row. Its party has 2 to 6 members. No two-trainer double exists, so no merge was needed and no party went over 6 (`merged_two_trainer_doubles: 0`, `trimmed_over_6: []`).

**Fallback.** Some Compass doubles have a party member in a form that is not ported yet (`form_review`). Each of these keeps its **stock single team**, exactly as before W6D, so it stays in the world. The manifest records them as `team_source: stock_fallback_compass_double` with a `double_fallback_reason`. 14 Paldea trainers fall back:

| Trainer | Unported form |
|---|---|
| area06 researcher | Electrode f1 (DEV_MARUMAIN) |
| area09 sch_senior_f_1 | Floette f2 |
| area09 tanpan_1 | Vivillon f7 |
| area11 waiter | Raichu f1 |
| area12 model | Zoroark f1 |
| area12 sch_senior_m | Slowking f1 |
| area12 waiter | Avalugg f1 |
| area17 mountain_3 | Lycanroc f2 |
| area17 sch_child_f | Typhlosion f1 |
| area19 karate | Tauros f3 |
| area19 researcher | Florges f2 |
| area22 artist | Toxtricity f1 |
| area22 sch_child_m | Arcanine f1 |
| area24 model | Floette f1 |

These convert to full-party singles automatically once W12 ports those forms.

## Counts (Violet fixture)

| Profile / area | Placed doubles | Singles with full party | Stock-single fallback | Skipped |
|---|---:|---:|---:|---:|
| Compass Paldea | 77 | **59** (parties 2×14, 3×21, 4×11, 5×9, 6×4) | 14 | 4 (stock team also has a form: Tauros f3, Gastrodon f1, Shellos f1, Oricorio f2) |
| Compass Kitakami | 9 | **8** | 0 | 1 (exact form model) |
| Terarium (Compass) | 60 | **43** | 0 | 17 (exact form model) |
| Terarium (stock) | 60 | **45** (parties 2×24, 3×11, 4×10) | 0 | 15 (exact form model) |
| Stock Paldea and Kitakami | 0 | 0 | 0 | 0 |

The 77 Compass Paldea doubles are W13's "72" plus the ones W13 did not count. Of them, 4 are skipped in both modes.

## Stages (new, on D: `private/`; `--check` clean: 0 mismatches, manifest equal)

| Folder | Stage | Trainers | Files | Event flags used / 2,048 | Manifest SHA-256 |
|---|---|---:|---:|---:|---|
| `w6t-c-ds01` | `paldea-w6t-trainers-compass-ds01` | 210 (skip mode: 209) | 560 | 1,737 | `bc27c6e0d64e103e90777fa79a573282dfcfdad19a021ae57929046467fb6a7b` |
| `w6t-dlc-ds01` | `paldea-w6t-dlc-ds01` | 327 (250 + 32 Kitakami + 45 Terarium) | 860 | 1,854 | `e45b37fc8579f4e09b088852f107944ad61604cb79c1d673bf115a51706113e4` |
| `w6t-dlc-c-ds01` | `paldea-w6t-dlc-c-ds01` | 283 (210 + 30 + 43) | 760 | 1,810 | `a4371f78fe04e203c401f659f3f77e2bf6676ce345ef01b29078ddfe07b8641b` |

- The Files column counts romfs files. The folder also holds `mod.json` and `overlay-manifest.json`.
- Stock Paldea has no doubles, so `w6t-ds01` would equal `w6t-03` and was not staged.
- Mount one W6T stage at a time, as before.

## Verification (static)

- `W6T_trainers_test.py`: 15 tests OK. The new `test_double_as_single` checks three things:
  - skip mode still refuses a double;
  - singles mode keeps all six members in slot order, with `aiDouble` off and money unchanged;
  - a single trainer projects identically in both modes.
- `--doubles skip --check` on all four current stages (`w6t-03`, `w6t-c02`, `w6t-dlc-02`, `w6t-dlc-c02`): 0 mismatches and the manifests are equal. The old outputs reproduce byte-for-byte.
- `--compass --dry-check` on the probe control: 560 files, both `p1_wrld` roots patched in memory (21,748 → 22,228 B), 2 travel tables, 210 trainers.
- `BF_spec_lint.py` on the probe spec: OK.

## Native probe (lead slot; GATED)

**[W6D_w6t-compass-double-ds01-spec.json](W6D_w6t-compass-double-ds01-spec.json)**

- **Run:** label `paldea-unified-za-w6t-compass-double-ds01`, control `W6D_w6t-compass-double-ds01.json`.
- **Gate:** run only after W6C `npc-proof-02` (CQ) shows the new NPCs and the stock `w6t-trio-a03` passes.
- **Harness:** hidden and muted, on a private `lumiose-open-01` save copy, with W4 assets hard-linked. 18 captures, stop 17200, timeout 2400 s, codex 3.12 python.
- **Anchor:** `area07_trainer_sch_girl_1` (Student, schoolkids_f). It is the converted double nearest the Poco start, 438 units away. Its Compass party is Flamigo (DEV_HURAMINGO) Lv26 and Hypno (DEV_SURIIPAA) Lv27. The start is 2 units +x, at (2751.773, 93.39, −1188.288).
- **Script:** the same as the trio: talk → EventBattle `btl_pld_w6t_area07_trainer_sch_girl_1` in `bae_pld_w6t_0051` → fight → win → talk again → pan and walk.
- **Pass:**
  1. The NPC is visible.
  2. Talking starts a **single** battle against one opponent.
  3. The opponent sends out the Compass party in SV slot order.
  4. The field returns after the win.
  5. The second talk does not battle (`CROSSOVER_W6T_AREA07_TRAINER_SCH_GIRL_1_WON` set).

**DLC probes:** `W6T_trainers.py --dlc [--stock] --doubles singles --specs` writes fresh `cm-*-{c,s}-ds01` controls. The Terarium plaza now has converted trainers. They are not generated yet, because the W4D DLC stages are still pending.

## Open points

- None of this is native-verified. W6C placement must pass first.
- A party of 3–6 in a real-time single battle may outlast the scripted fight window. The battle start and send-out order are the checks.
- Doubles-only SV AI and spread-move behaviour is not ported, by design.

## Corrections to W13's research (for any later two-opponent work)

These came from reading the stock tables before the course change:

- The 1-vs-2 donors `btr_Ev_sub_124_001` and `btr_Ev_sub_198_010` have **no** kind-96 rows. Kind 96 and command 140 (`chara_*`, `BTL_STRID_STD_NPCtag_*`) appear only on the 2-vs-2 story rows that have an ally.
- In those donors, `s13` is the u32 `20`. `W6C_flat.wguess` misreads it as an offset into the `s20` battle-type vector. A clone must pin `s13 = {'_s': 'I', 'v': 20}`.
- `event_battle_type` `btl_2on2_05` is a stock generic 1-vs-2 type with no class tag, used by `btr_Ev_sub_198_010`. It needs no new row.
