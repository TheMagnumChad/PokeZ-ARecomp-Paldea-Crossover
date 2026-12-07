# TI · W22 passives status (static, 2026-12-02)

User list: Palafin (Zero to Hero), Paradox mons (Protosynthesis/Quark Drive, Booster Energy NOT consumed), Terapagos, Ogerpon. Sand Force on Mega Flygon is data only.

Module: W22 rev 3 (`W22_passives3.c`, build `W22_build3.py`, ledger `W22_ledger.json`, 26 species, JQ_abilities.md). Host label: carried by every merged host mh-10 .. mh-45 (newest manifest `MH_mh-45-manifest.json`, key `w22`; mh-46+ only have build specs/plans and also chain it). Release switch: env `LARECOMP_W22_PASSIVES=on` (`trace` = log only). Terapagos/Ogerpon Tera behaviour also needs `LARECOMP_W9T_TERA` (tera) and `LARECOMP_W20H_MOVES=on` (weather/terrain state) in the same chain.

| Passive | Species (Z-A slots) | Native status |
|---|---|---|
| Zero to Hero | Palafin 934 | NOT verified. Only mh-08 `w22-palafin-a01` ran: install line only, no `bind` (subject never took the field). Hero model `pm1038_12_00` absent (held-no-model: stats only). |
| Protosynthesis | 978-985, 803, 799, W18 881-883 | NOT verified (`w22-booster-a01`/`trace-a01` on mh-08 installed, no bind). Sun path covered only by the unrun `w20h-sun-a01`. |
| Quark Drive | 986-993, 797, 798 | NOT verified (Iron Bundle Speed x3/2 never logged). Electric Terrain path unrun. |
| Tera Shift/Shell, Teraform Zero | Terapagos 796 | NOT verified. Forms 1/2 model ready. QA/QD specs (mh-35) never ran. |
| Embody Aspect | Ogerpon 832 | NOT verified. Masks 832-4..7 have no catalog rows until W12 -03b (stats only, `held-no-model`). |

Nothing has a verified run label; the only runs under private/runs are the three mh-08 w22-*-a01 installs.

## Scope audit
- Not in list but staged: none active. Koraidon 998/Miraidon 999 are in `excluded` (not implemented). Sand Force: no code anywhere (only a Levitate id poke in AS_run_w18_mega.py, test data). W20H_moves3.c comment says Z-A has no Levitate handler (no ability code).
- In list but missing: none; ledger has exactly 26 = 934 + 13 Proto + 10 Quark + 796 + 832.
- Stale text to fix (no code effect): `W22_ledger.json` rule strings for protosynthesis ("Booster Energy (consumed ...)") and W22_passives.md rev-1 sections/`W22_run.EXPECT` a01 entries still say consumed. Rev 3 code and JQ/TI verdicts use never-consumed (item stays held, spent for the rest of the battle after the first switch-out). Verify live that no `consumed` line exists.
- Note: rev 3 spends the Booster boost after first switch-out for that battle (JQ choice); the user said only "not consumed" - confirm that is wanted.

## New specs (TI_run.py, host za-mh-45; `--check` passed incl. 26-species scope, 26 fixtures; lint --deep OK)
Listed in D:/Games/Paldea/temp/ti-new-specs.txt. Fresh labels (no private/runs entry). Plans = proven source plans with label changed only; function_profile none (<=1400).
- `ti-booster-a01`: Tusk `booster active held`, `boost stat=atk x13/10 source=booster applied`, `used-up held` at R/ZR f6720, `spent-this-battle` at L f7600, `end reason=battle-result item=2850`, Iron Bundle Spe x3/2, no `consumed`. Frames: 5620-9680.
- `ti-palafin-a01`: `leave species=934`, `form to=1 zero-to-hero applied`, `bind logical=1`, Atk `logical=1 wrote`; Tusk booster held.
- `ti-terapagos-a01` (W22+W9T tera+W20H): `form to=1 tera-shift model=ready`, `shell wrote x1/2`, `[w9t] tera type=Stellar source=lock`, `form to=2 teraform-zero`.
- `ti-ogerpon-a01`: `tera species=832`, `form to=6 embody-aspect`, `boost atk x3/2 source=embody`, Atk wrote, no Booster source, W9T type Honoo lock.
Not covered (needs further specs/data): Quark Drive via Electric Terrain, Protosynthesis via harsh sun (`w20h-sun-a01` exists, Sunny Day->ClearSunny); Ogerpon other masks; Hero/Tera mask models (W12 -03b).

## Lead requirements / fixes
- Build and smoke za-mh-45 (no za-mh-4x dir exists yet; newest built is mh-25 on disk). To rebase to a later chain host change `HOST_DIR/HOST_JOB` in TI_run.py.
- No code/data fix is needed to run. Optional: W22_ledger.json rule text cleanup (stale "consumed").
