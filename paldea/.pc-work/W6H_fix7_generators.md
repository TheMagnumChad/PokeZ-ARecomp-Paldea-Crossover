# W6H: W6C Fix 7 in every trainer generator (`-tf7` stages, checker rule, held specs)

*Claude implementation child (T3), 2026-11-30. Static only: no game, native job, compiler or shared lock. Nothing committed. Restarted after a rate-limit cut; the earlier child had added the `-tf7` code paths and the W6F_check rule and had staged 6 W6T stages and DK `league-01-tf7/stock`.*

## What `-tf7` is

`--tf7` (or `W6_TALK=tf7`) = `-tf6` (Fixes 4–6, `sorted_trdata`) on W6C **-09** plus Fix 7: every placed talk-started trainer gets `placementNpcInfo {trainerId: btl s1, battleAreaId: court}` on its spawner entry (`W6T.trainer_info` → `B.build_placement(trainer_info=)` → `B.with_trainer_info`). Runs infer `-tf7` from the control's W6T stage name. Default / `-tf4` / `-tf6` behaviour is unchanged.

| Generator | `-tf7` |
|---|---|
| W6T | `append_trainers` passes `trainer_info` when TF7; base W6C -09; manifest `fix6.w6c_base` -09 + `fix7` receipt |
| DK / DW | DK places the 14 league actors with `w.trainer_info`; DW and `DW_platforms` follow `w.TFX` (platforms byte-identical to -tf6) |
| W25 | trainers (non-Pokémon) get `w.trainer_info`; `W25_run` labels `-tf7`, stop capped at 15800 |
| W25b | **new:** the 5 Sunflora "trainer" Pokémon NPCs (`gym_kusa_test_*`, W25b `pokemon_tables`) get `B.with_trainer_info` too; `W25b_run` labels `-tf7`, stop cap 15800, routes that do not fit are skipped (see below) |
| DZ | `W25_glaseado --tf7` builds on W25 `production-field-tf7`; control `dz-controls/dz-glaseado-run-a03-tf7.json` |
| EC | via `w.append_trainers`; stage `chatgpt/EC-tf7`. **Fixed a Fix 4 breach:** EC re-appended its 21 talk rows to `trigger_global` although `append_trainers` already put them in map_t2. `-tf7` keeps map_t2 only (`-tf6` unchanged so it reproduces). `EC_fixture --tf7` checks this and Fix 7 |
| CM | specs only, on W6T `dlc-*-tf7` |
| CH | no battle (cmd 22): no `-tf7` stage needed |
| CV / CL raids | **no trainerId.** Command 39 takes no TrainerData; in stock, cmd 39 appears only in main-script result rows, never on a talk row and never with `placementNpcInfo` (all 55 stock blocks are cmd-23 trainers). W6F_check on CV `1s-03-tf6` / CL `poco-fixture-01-tf6`: 0 talk-started battles, Fix 7 passes. Their `-tf6` stages and specs stay valid |

**Not stock-proven:** no stock Pokémon NPC carries `placementNpcInfo` (0 of 284 rows with `encountId`). The W25b Sunflora battles use it by analogy with placed trainers. If `w25b-kusa-a01-tf7` stalls at the battle while human trainers work, check that block first.

## W6F_check Fix 7 rule

`check_trainer_info`: for every new kind-1 talk row (map_t2/main/sub) whose command 23 starts a new `trainer_btl_data` row, if its NPC is placed by a new placement row, then some appearing condition must carry `placementNpcInfo.trainerId == s1`. A `trainerId` that is not in the effective TrainerData produces a warning.

- `--self-test` passes: -09 passes all checks, -08 fails Fix 7 only, -07/-06/-05 as before, plus 4 synthetic breaks (including a wrong trainerId).
- All `-tf7` stages pass all four rules: W6T ×10 (216–334 battles), DK/DW ×4, W25 ×7, W25b ×9, DZ ×2, EC (layered on its W6T base), with 0 missing and 0 warnings.
- The `-tf6` controls fail Fix 7 only: W6T 257/257, DK 290/290, W25 306/306, EC 311/311.

## Stages (all under `D:/Games/Paldea/pc-agent-20261114/private/`)

- W6T: `w6t-{03,ds01,c02,c-ds01}-t1-tf7`, `w6t-{03,c-ds01}-t1-f3-tf7`, `w6t-dlc-{02,c02,ds01,c-ds01}-t1-tf7`
- `chatgpt/DK/release/w6t-league-01-tf7/{stock,compass}`, `w6t-league-02-tf7/{stock,compass,platforms}`
- `w25/r/{production-qa-normal,production-qa-esper,production-field,implemented-field,qa-open-field}-tf7/stock`, `{production-field,qa-open-field}-tf7/compass`, `production-dz-glaseado-v3-tf7/{stock,compass}`
- `w25/r2/talk-walk-talk/production-qa-{normal,kusa,denki,mizu,mushi,ghost}-tf7/stock`, `w25/r2/menu-walk-talk/production-qa-{normal,ghost,mizu}-tf7/stock`
- `chatgpt/EC-tf7`

Fixtures: `DK_fixture` (stock tf7 control pin), `DW_fixture`, `EC_fixture --tf7` (Fixes 2–7), and the W25/DZ stage fixtures all pass.

## Held specs: `D:/Games/Paldea/temp/held-after-yng1-a10.txt` (23 specs, plain, non `-sv`)

`W6H_specs.py` clones the plain `-tf6` controls (W6T trio ×2, W6D double, CM ×4, DK, DW) into new `-tf7` files. It recomputes the league and platform pins, checking first that the same formula reproduces the `-tf6` pins. It also adds the DZ spec, relabels the EC controls (`ec-carmine-tf7`, `ec-champion-tf7`), and BF-lints all 23 specs. W25 ×4 and W25b ×7 come from `W25_run.py` / `W25b_run.py --tf7 --specs[-menu]`.

- Stops are ≤15800 and captures ≤18. Taps within 100 frames of the new stop are dropped, so the late second-talk taps are lost, as in a10.
- BF lint is OK on all 23, except the two chained W25 specs, which only lack their seed (expected).
- Dry-check is OK on W6T, CM (W4D roots still pending), W25 and W25b. DK/DW/DZ have no dry-check: the DK/DW fixtures and the pin recomputation cover them.
- EV added both missing routes. Each Fix 7 battle window is 2280 frames for these two controls. All route actions and save checks are retained.

## W24 `-sv` on `-tf7` (not built: ~770 MB)

From the workspace root run `python -B .pc-work/W6F_specs.py --tf7` to build and lint the Fix 7 overlay variants. The default revision is v2 (`-sv`). For v3 (`-sv3`), set `$env:W24_REV = 'v3'` in PowerShell before running the same command. CH and CV retain their Fix 6 deltas. Queue the generated specs after reviewing lint results.

## Files changed

`EC_dlc_trainers.py`, `EC_fixture.py`, `W25_run.py`, `W25b_run.py`, `W25b_tests.py`. New: `W6H_specs.py`, this file, 23 control/spec pairs.

## EW Fix 8 propagation

The a10 list contained 28 specs when checked. Five passed the party-record check, their W6T runner dry-check and BF lint. The a11 list contains both W6T trios, the W6D double and both Compass CM routes. Each uses a new control label with the original stop frame and captures. Its private EW-tf8 manifest pins the sealed TrainerData table. The shared W6T mount inserts W16 after W12, and EC has the same hook after its separate form-slot mount.

The other 23 fail the party check on their W6T base. Examples include Florges form 04 (0671_04_00) and Toxtricity form 01 (0849_01_00) on the stock form-slot stack. Adding W16 alone cannot supply these records. The shared trainer-table writer now refuses affected Fix 7 builds. EW_specs.py repeats the static admission check from the original a10 list. Additional layers need their effective TrainerData checked before admission if their bases later pass.

## EZ alternate-form coverage

The 20 distinct Fix 7 TrainerData tables use 781 (dev, form) pairs, including unchanged Z-A parties. The W12 -03b slot map, remaps, Paradox and W18 additions bring the union to 891. W16 v6 lacked 18 wild records. EZ adds one from its W16 base and 17 from the approved same-species stock Z-A bases. Existing v6 records retain their hashes. EW now resolves wild and animation records independently across stock and the overlay.

Run `python -B .pc-work/EZ_w16.py --check` for catalogue and byte checks. The private revision is `w16/EZ-v6-01`. All 23 held EZ specs passed EW party admission and were appended to a11 with fresh labels and the original limits. BF lint passes 20 immediately. The Alfornada ESP continuation, Tulip and PG continuation require private saves and receipts from their preceding EZ controls before standalone lint can pass. Static checks only.
