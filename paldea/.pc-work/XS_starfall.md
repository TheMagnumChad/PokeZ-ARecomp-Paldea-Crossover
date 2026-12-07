# XS · Starfall Street round 1 (static, 2026-12-04)

Source: SI skeletons (`SI_sv_event_decode.py skel`, outputs `D:/Games/Paldea/temp/si/skel-*.txt`) of `ajito_<crew>_040`, `team_0030..0190`. Full table in `D:/Games/Paldea/temp/xs/starfall-inventory.tsv` (D: only).

## SV finale order (corrects story-gaps.md and the Penny placement note)
`team_0110` 5th-clear call (Clive, 20,000 LP, DAN_FINAL on) → `team_0115` Clavell reveal + battle `clavel_01_{hono,kusa,mizu}` @ `school_gate_btpos` → `team_0120` Cassiopeia call → `team_0130` reveal + **Penny battle `botan_01` @ `sch_ground02_btpos`** → `team_0140` classroom 1-A → `0150/0155` talk + demo d310 → `team_0160` Clavell/Penny/bosses (DAN_FINAL off, FINAL_02 on) → `team_0170` dorm (FINAL_02 off) → `team_0180` prompt (FINAL_03 on) → `team_0190` Penny's farewell, **gives item 2229 (Draco Meteor TM)** (FINAL_03 off).
The port (SL penny-01, PM oz-ap2-tf22) puts the *battle* at the team_0190 talk spot and pays the 0190 TM on the win. oz-ap2-tf22's Penny talk row has no five-clear gate (SL's has).

## Layer `private/xs-starfall-flags-01` (unmounted) — `XS_starfall_flags.py check|stage|walk`
- Each Starmobile result row (PG rows and DG mirror rows, kind 20 `spn_pld_star_<base>_01`): first-clear branch + `FSYS_YMAP_SCENARIO_DAN_<crew>=FALSE` (ajito_<crew>_040); a new first branch for "own clear off and other four on" also writes `DAN_FINAL=TRUE` (team_0110).
- Penny victory row (`btl_pld_w6t_botan_01`): + `DAN_FINAL=FALSE` (team_0160).
- Held: DAN_FINAL_02 (team_0160 on / 0170 off), DAN_FINAL_03 (0180 on / 0190 off): no staged event.
- Apply after PG/DG/UT compose the boss rows (UT's mount refuses a non-DG row for segin, so XS must run after UT).

## Post-base moments (task 3)
| SV | Port today | Minimal stand-in |
|---|---|---|
| Clive talk in `ajito_<crew>_040` (2+ lines) at the base | nothing after the Starmobile win | kind-1 talk row on a Clive NPC (W24 Clavell stand-in model, alias used by RN/EK) at the 040 spot, gated `CROSSOVER_SV_DAN_<crew>_CLEAR` on, own done-flag off; bank lines `ajito_<crew>_040_nelke_*` |
| Cassiopeia call `team_0030/50/70/90/110` (by clear count) + Penny visit (clears 1-4) | nothing | Z-A has no phone UI: text-only W25C message on the same result branch, picked by count (5 branches like the XS fifth-clear branch) |
| LP 5,000/6,000/7,000/10,000/20,000 | none (UR ledger only credits Los Platos 5,000) | one flag per clear count set on the result branch + UR ledger grant table (host change, MH editor) |
| TM: leader `GIVE_ITEM` (389/365/2162/406/2227) | staged (PG cmd 25) | done |
| TM Machine tier re-check `FSYS_UI_WAZA_MACHINE_RELEASE_003/004/006` | not wired (HU decodes tiers) | set the same release flags where HU/IJ's TM machine reads them |

# Round 2 (2026-12-04)

## Penny, pinned from SV scenes and scripts
- Battle (team_0130): room `a_sch_ground01` (port `p1_eh09`, KN_rooms.md). `team_0130_always` has botan (0, 0, 3) for the talk; the battle tail sets botan (14.75, 18.5) yaw 172.87, player (16.75, -3.5), Clive (24, 7.5), then `TRAINER_BATTLE(botan_01 @ sch_ground02_btpos)`. `sch_ground02_btpos` is not a scene node in any of the 4,083 indexed SV scenes; the court centre is between the two set positions (about (15.75, 7.5)).
- Farewell (team_0190): `team_0190_pre_start_0.trsog` botan (2392.52, 142.59, -1753.48) yaw 0 (confirmed; the script re-sets (2392.4, -1753.48)); player (2390.79, -1758.16). It is the common_0225 spot, i.e. TZ's opening Penny actor. Gives item 2229 = TM169 -> `ITEMID_WAZAMASIN58` (SE_tm_rewards).
- Clavell (team_0115): principal model tr0080_00 (W24 4009) at (2392.5, -1886) yaw 0, Y 165.64; player (2392.5, -1879.8). The Clive look is tr0081_00 (W24 4010, which TZ_story calls CLAVELL).

## Stage `private/xs-finale-01` (XS_finale.py; delta over VB's tz-open-06, same wrapper pattern as VB over UY)
- Clavell at the Academy door: appears with all five clears; team_0115 lines; three trainer rows by `WEVT_COMMON_0080_FIRST_POKEMON` (kusa/hono/mizu, Compass `clavel_01_<s>_opt1`, Lv70-71) plus a kusa fallback; post-battle lines on next talk.
- Penny in the yard (p1_eh09 at the battle-tail spot): appears after Clavell; team_0130 lines (Clive's lines through TZ's yard actor); `botan_01_opt1` (Compass, Lv71-72, Eevee ace is Compass's own); win sets DAN_FINAL off. Room court container added.
- Farewell: last branch on TZ's `penny` row: team_0190 lines, TM Draco Meteor, done flag.
- Clive at five base exits (W24 4010): appears on that crew's clear, ajito_<crew>_040 nelke lines, then leaves.
- Five DD clears registered in the stage flag table. Seeds `xs_clavell`, `xs_penny`. Proof spec `D:/Games/Paldea/temp/xs/xs-finale-a01-spec.json`: lint --deep OK, `--dry-check` OK; VY_refgate n/a (needs VH_EXTRA, a VH-run key).

## Bases 2-5 plan (not built)
Parameterise UT_team_star.py by its existing `BASE`/`CREWS` key (one new XS wrapper, UT stays untouched):
| Piece | Segin today | Per-base data (SV) | Missing for 2-5 |
|---|---|---|---|
| Gate grunt | Fix-21 trainer at gate-A camera | gate trid (dan_hono_01, dan_doku_01, dan_fairy_butler_01, dan_kakutou_01), camera XYZ (Ruchbah's not decoded) | Ruchbah camera; W24 pack for butler (none) |
| Barrage | 48 yard points, 8 species, Lv10-15 | points 40/32/47/31; Lv 15-20/20-30/30-40/40-50; grunt units 16/18/18/20; quota 30 for all (AjitoCommonLevel Easy) | per-base carrier + flags (`FEVT_UT_<BASE>_RUSH_*`), menu bases |
| Leader | dan_aku_boss_01 at 030 spot | Mela/Atticus/Ortega/Eri trids; packs tr0280/tr0300/tr0310 (Ortega unconfirmed)/tr0330 | arrival spots (030 not decoded for 2-5) |
| Starmobile | field spawner, W9 row | Revavroom forms 2-5 (Fire/Poison/Fairy/Fighting), W9 rows exist | field spawners |
| Result | PG/DG rows + XS marker writes | TM 365/2162/406/2227 | none |
Open pieces: (1) KO observer: host must call `ut_rush_ko()` per defeated `ect_ut_*` encounter; needs a pinned wild-defeat outcome (TF/W9T owner, native RE). (2) Host label: UT module is mh-71 in MH_label_order.md, queued after WI/XM; the lead/MH editor merges, then a native barrage spec. (3) HUD and three auto-battlers: host work, unowned. Size: large (5 stages x native proof), data side medium.

# Round 3 (2026-12-04)
- **Bases 2-5** `XS_bases.py stage|check` -> `private/xs-bases-01/<base>-01` (UT_team_star untouched; `use(base)` rebinds its globals). SV spots (probe `D:/Games/Paldea/temp/xs/probe-ajito.txt`), Y snapped with XU_ground (all `collider`): gate = ajito_<crew>_010 grunt/butler (Navi: UT gate-camera rule), leader = ajito_<crew>_030 boss (Navi: 040 spot). Compass `dan_<crew>_boss_01_opt1` + `dan_<crew>_01`/`dan_fairy_butler_01`, singles. Carriers ut2..ut5, menu 9742..9748, banks xs_<base>. **Barrage stand-in** (Segin has none): "Bring it on!" sets RUSH_ACTIVE+RUSH_CLEAR (XS_BARRAGE=host keeps the host path). PG's boss rows are kept when present (UT's own writer refuses them).
- **Clive spots** `XS_finale_b.py` (twin of frozen XS_finale) -> `private/xs-finale-02`: SV walk targets from `ev-ajito_<crew>_040` facing the player spot, snapped Y.
- **Cassiopeia + LP** `XS_cass.py` -> `private/xs-cass-01`: first-clear branch split by the other four clears; narrator text (team_00{30..110}, leader variants a-e) + `PLD_XS_LP_CLEAR<n>`. LP ruling: own currency in UR's ledger, credited per flag (needs UR grant table).
- **Composition rule + check** `XS_compose.py <spec> [--with layer..]` (rule in its docstring). xs-finale-a01: FAIL (25 flags unregistered, no reveal); twin spec `D:/Games/Paldea/temp/xs/xs-finale-b01-spec.json` (not queued): PASS, lint --deep OK, dry-check OK.
- **Walk** `XS_walk3.py`: first blocked = team_0160 ACTIVE DAN_FINAL_02. Host asks: `D:/Games/Paldea/temp/xs/vx-starfall-host.md`.

# Round 4 (2026-12-04)
- Epilogue `XS_epilogue.py` -> `private/xs-epilogue-01` (twin over frozen XS_finale_b): team_0140 Class 1-A (Giacomo), 0150+0160 schoolyard (Clavell + Penny; DAN_FINAL off, FINAL_02 on), 0170+0180 dorm (FINAL_02 off, FINAL_03 on; 0180's door prompt folded in), 0190 farewell needs the dorm beat and writes FINAL_03 off + CROSSOVER_PATH_STARFALL_DONE. Demo d310 skipped. Absent speakers -> narrator. Twin spec `D:/Games/Paldea/temp/xs/xs-epilogue-a01-spec.json` (seed xs_ep): XS_compose2 PASS 56/56, lint, dry OK. `XS_walk4.py`: no blocked Starfall step.
- Models: Ortega tr0310_mr, Eri tr0290_battle (UT's tr0330 wrong), butler tr0840_oldm 00_03 (race01 overlay). `XS_bases2.py` -> `private/xs-bases-02` (codes u2..u5, carriers ut02..ut05; barrage modes standin|xa|host). Revavroom forms 1-5 not in W12: `D:/Games/Paldea/temp/xs/request-w12-starmobiles.md`.
- XA barrage: `XS_BARRAGE=xa` applies XA_barrage_rows after UT.mount (mount_xa); spawners `D:/Games/Paldea/temp/xs/yard-spawners.tsv`; timer flags in xs-epilogue-01's table; KO works need the work table (release).
- Proofs `XS_bases_run.py` (schedar/navi, two phases): phase a dry OK; phase b blocked: the W4 QA field lacks W9's Starmobile encounter.
