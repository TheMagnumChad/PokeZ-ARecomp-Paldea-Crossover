# UT · Team Star bases (Operation Starfall)

Static only (2026-12-02). Sources: SI's decoder over the private Violet 4.0.0 Lua (`SI_sv_event_decode.py dump ajito_<crew>_0[1-6]0 team_0010..0190 dan_*`, outputs and summaries in `D:/Games/Paldea/temp/si/` and `D:/Games/Paldea/temp/ut-sum-*.txt`), SV English script banks (read in place, `D:/Games/Paldea/temp/ut-text.txt`), EG's private fixture (`private/chatgpt/EG/star_barrage.json`), Violet `trdata` through W6T (stock profile), BB's Violet region meshes (`private/chatgpt/BB/map-travel-01/host/place.json`), and HU/IJ's `tm_split.json`. Nothing from the games is in this file beyond names, IDs, counts and coordinates.

"Decoded" = read from a decoded call or literal. "Inferred" = ordering or role taken from labels or speakers, with no direct link in the decoded body.

## 1. Bases

Province names come from point-in-mesh tests of every EG pop point against Violet's own region meshes. All points of each crew fall in one province and its "Squad's Base" sub-region. Three of these differ from the brief's guesses.

| Order (levels) | Crew / type | Base | Province (Violet mesh) | Leader / trainer IDs | Gate trainer | Pop points | W7 clear literal | First-clear TM (SV item → TM, Z-A item) |
|---|---|---|---|---|---|---|---|---|
| 1 (10–15) | Dark (`aku`) | Segin | West Province (Area One) | Giacomo `dan_aku_boss_01` (rematch `_02`) | `dan_aku_01` (grunt, star_f) | 48 | `WEVT_DAN_AKU_CLEAR` | 389 → TM062 Foul Play, 2891 |
| 2 (15–20) | Fire (`honoo`) | Schedar | East Province (Area One) | Mela `dan_hono_boss_01` | `dan_hono_01` | 40 | `WEVT_DAN_HONOO_CLEAR` | 365 → TM038 Flame Charge, 2172 |
| 3 (20–30) | Poison (`doku`) | Navi | **Tagtree Thicket** | Atticus `dan_doku_boss_01` | `dan_doku_01` (student) | 32 | `WEVT_DAN_DOKU_CLEAR` | 2162 → TM102 Gunk Shot, 2168 |
| 4 (30–40) | Fairy (`fairy`) | Ruchbah | **North Province (Area Three)** | Ortega `dan_fairy_boss_01` | `dan_fairy_butler_01` (butler "jentle") | 47 | `WEVT_DAN_FAIRY_CLEAR` | 406 → TM079 Dazzling Gleam, 693 |
| 5 (40–50) | Fighting (`kakutou`) | Caph | North Province (Area Two) | Eri `dan_kakutou_boss_01` | `dan_kakutou_01` | 31 | `WEVT_DAN_KAKUTOU_CLEAR` | 2227 → TM167 Close Combat, 382 |

- Order is SV's level order (AjitoCommonLevel Easy rows). The story does not force it. The post-base calls are chosen by **how many** bases are cleared, not which one (section 3).
- Segin and Schedar each have two gates (`dark_ajito_gate_A/B`, `fire_ajito_gate_A/B`) and two start triggers (`event_aku_start`, `event_aku_start2`). The other three have one. Gate battle positions: `dark_ajito_gateA_btpos`, `fire_ajito_gateB_btpos`, `poison_/fairy_/fighting_ajito_gate_btpos` (decoded).
- Gate cameras from `dan_tutorial_event` (decoded world XYZ, same X/Z frame as Z-A `p1_wrlv`): Segin A (1333.3, 204.2, −2500.1), Segin B (1421.8, 201.3, −2615.3), Schedar A (3674.0, 116.7, −2005.7), Schedar B (3548.9, 116.3, −2124.2), Navi (3180.6, 146.1, −3246.9), Caph (4179.6, 255.6, −3733.3). Ruchbah's is in the same function after Caph. Giacomo's arrival spot in `ajito_aku_030` is (1469.14, 202.71, −2517.53). Clive's spot in `ajito_aku_040` is (1498.11, −2556.11) in X/Z.

## 2. One base, in order (Segin decoded; other crews have the same event skeleton)

| # | SV event | What happens | Evidence |
|---|---|---|---|
| 0 | `team_0020/0040/0060/0080/0100` (by bases-started count) | Clive (`nelke`) meets the player at the base start position (`event_<crew>_start[2]`) and explains. Cassiopeia also speaks in 0020, 0040 and 0100. Branches on the start position. | decoded speakers + position names |
| 1 | `ajito_<crew>_010` | Gate grunts talk (Segin: `sitappa_a`, `sitappa_b`). Two SELECTs, "Maybe I am / You've got it all wrong!", then "I'll take you on! / I'll get out of your hair...". BlackFade, then `TRAINER_BATTLE(actor, 'dan_aku_01', '', dark_ajito_gateA_btpos, 1)` and win dialogue. Fire's 010 adds Clive and 5 `poke` lines. Poison uses students, Fairy a butler, Fighting has Eri on the megaphone. | decoded |
| 2 | `ajito_<crew>_020` | Incoming call. Cassiopeia: "I see you took care of the guards…", the crew name, and the Star Barrage rules. | decoded + SV text |
| 3 | `dan_tutorial_event` | Gates open (`*_gate_A_open`), camera on the gate, and Clive's tutorial (`dan_tutorial_neruke_01..05`, first base only per branch). Megaphone noise (`PLAY_GMK_DAN_MEGAPHONE_NOISE_LP`), then grunt and boss start lines `dan_start_NN_*`. Audio state `TEAM_RUSH_BATTLE_READY_A`. | decoded |
| 4 | Star Barrage (native: main proto 2532387 starts the countdown, 2537752 uses `dll_danbattle`) | The player's party slots 1–3 auto-battle against crew units. 10 minutes. `clearPokemonNum` = 30. Segin units are level 10–15, from 17 story roster units with 8 species. Recover at the vending machine or Clive. Timeout or a full squad wipe fails (`dan_rush_lose_event`, `dan_rush_to_fan_lose_event` are empty Lua shells). `dan_rush_after_event` is an empty shell. | EG fixture + decoded class list |
| 5 | `ajito_<crew>_030` | The leader arrives at the base centre. Giacomo: "You've done a real number on us, party crasher! … I'm Giacomo! … DJ Vice". | decoded + SV text |
| 6 | `dan_boss_event`, `dan_battle_event` (empty Lua shells) → `dll_danbattle` | Leader trainer battle `dan_aku_boss_01`: singles, 1 Pokémon (Pawniard) in stock Violet. It runs straight into the **Starmobile** fight: Revavroom form 1, `DanCarBattleData` Dark Easy L20, hpCoef 2, Wicked Torque plus three moves. | trdata + EG `car_violet` |
| 7 | `ajito_<crew>_040` | Aftermath. The five crew bosses appear in a flashback crossfade. The leader gives the TM (`GIVE_ITEM(389,1)`, item jingle), then the clear write `WEVT_DAN_AKU_CLEAR` and `EventDanFade`. Clive (`nelke`) walks in and talks (2 lines). | decoded |
| 8 | `team_0030/0050/0070/0090/0110` (by bases-cleared count) | Phone call. Cassiopeia thanks the player and pays LP through `ADD_MONEY(kind 1)`: **5,000 / 6,000 / 7,000 / 10,000 / 20,000** for clears 1–5. Penny (`botan`) then visits for clears 1–4, and the 2nd–4th calls add a `legend` line. The 5th call has Clive instead of Penny. Position branches `event_<crew>_clear[2]`. | decoded |
| 9 | `ajito_<crew>_050/060` | After the clear: base grunts' idle talk (`ajito_aku_event_npc`) and the boss's post-game spot talk (`tr0320_d_eviil`). | decoded |
| 10 | `team_0115` → `team_0120` → `team_0130` | After all five: Clive reveals himself as Director Clavell and battles you at the school gate (`clavel_01_<starter>`). Cassiopeia's call follows. Then **Penny** in the schoolyard (`botan_01` @ `sch_ground02_btpos`). `team_0140`–`0190` are the epilogue and Penny's later scenes (SL stages `team_0190_pre_start`). | decoded |

## 3. State and rewards

- Durable: `WEVT_DAN_<CREW>_CLEAR` (one per crew; the bases-cleared count drives the team_00x0 selection). In Z-A, DD maps these to `CROSSOVER_SV_DAN_<CREW>_CLEAR` (DD `STAR_BASES`). W9/DG/PG key the Starmobile victory on `spn_pld_star_<base>_01`. `WEVT_DAN_HONOO_BATTLE_FIRST_POKEMON` is Fire-only, in `ajito_honoo_030`.
- Rewards per base: the leader's TM (table above) and Cassiopeia's LP by clear count. AjitoCommonLevel has `lpCoefficient` = 50 for every crew. No decoded story event spends it, so it most likely applies to the post-game 50-KO repeat rush (unverified). The barrage itself gives no item in the story path.
- Penny's finale needs all five clears (SL reads the five CROSSOVER flags).

## 4. Z-A coverage

| Piece | Status before UT | UT (Segin only) |
|---|---|---|
| Terrain | `p1_wrlv` heightfield tiles 02_04/02_05/03_04/03_05 | reused, no new geometry |
| Base props (tents, gates, barricades, vending machine) | not imported. No W4/W4Town source names an ajito part. | **gap**: the gimmicks `dark_ajito_gate_A/B[_open]` are owner names only. The scene that holds them was not located. |
| Gate grunts (W24 SV models) | none | `tr0610_tribef` grunt at gate A (Fix-21 `dan_aku_01`, singles, all source slots) and a second grunt for the barrage-start menu |
| Cassiopeia call / Clive tutorial / Clive pre-base | none | not staged (text-only stand-ins are possible via W25C; voice and phone UI are not) |
| Star Barrage | EG data + C draft, FW p1_wrld observation yard | 48 Segin yard spawners on a dedicated `p1_wrlv_wild_ut01` carrier, gated by the start flag, with the 8 Segin roster species at Lv 10–15. Host timer and KO counter as a module source (`UT_star_barrage.c`, MH label requested). The yard KO observer is still unresolved. |
| Leader battle | W6C/DK data only | Giacomo `dan_aku_boss_01` on the Fix-21 path (stock Violet party, singles) at the 030 arrival spot, gated by the barrage clear |
| Starmobile | W9 `btl_ect_pld_star_segin_01` / `spn_pld_star_segin_01` rows in `paldea-bosses`, with no field spawner | one field spawner at the arrival spot, gated by Giacomo's win and the clear flag being off |
| Clear + rewards | PG `boss_rows` / DG mirror results (QA stages) | boss result: `CROSSOVER_SV_DAN_AKU_CLEAR` + `WEVT_DAN_AKU_CLEAR` work + TM062 once. LP 5,000 is recorded as a host/W7 request (Z-A has no LP). |
| Post-base Cassiopeia/Penny/Clive | none | not staged |

Other four bases: the same UT builder takes a crew key. Their gate/leader IDs, candidate W24 packs (`tr0280_fire`, `tr0300_poison`, `tr0310_mr` (unconfirmed for Ortega), `tr0330_karate`), arrival spots and province rows are listed above. Only Segin is staged and specced.

## 5. UT stage (Segin), status 2026-12-02

- [UT_team_star.py](UT_team_star.py) `stage` writes the private `chatgpt/UT/segin-01` stage (3 actors, 48 yard points, 862 verified members), and `check` rebuilds it byte for byte. Placement: the gate grunt stands 8 units from the decoded gate-A camera toward the nearest pop point, the barrage grunt 3 units beside it, Giacomo at the decoded `ajito_aku_030` spot, and the Starmobile 8 units from him toward the yard centre. Y comes from the W4 heightfield. The real gate actor poses and the base props are still unresolved.
- Flow: gate grunt (`dan_aku_01`, Fix-21 singles), then talk to the barrage grunt and pick "Bring it on!" → `FEVT_UT_SEGIN_RUSH_ACTIVE`. The yard spawns 8 Segin species at Lv 10–15, gated on ACTIVE && !CLEAR. The host sets `FEVT_UT_SEGIN_RUSH_CLEAR`, which opens Giacomo (`dan_aku_boss_01`, Fix-21). His win opens the Starmobile spawner (W9 `btl_ect_pld_star_segin_01`). `spn_pld_star_segin_01` then writes `CROSSOVER_SV_DAN_AKU_CLEAR`, `WEVT_DAN_AKU_CLEAR` and TM062 once.
- Host: [UT_star_barrage.c](UT_star_barrage.c) / [UT_build.py](UT_build.py) (static `check` passes) / [UT_merge.md](UT_merge.md), with an MH label requested. The KO observer, HUD, three auto-battlers and LP are pending (listed in UT_merge.md).
- W21: optional step `ut-team-star` (`W21_UT_STAR=1`, Violet reference only). It is composed in `W21_runtime` right after SL and is in the bh-handoff dependencies. W21_install_test (35 tests) passed, as did `W21_install.py --check` (109 steps) and `runtime-handoff --check`.
- QA: the [ut-segin-a01 spec](UT_ut-segin-a01-spec.json) (gate already won in the seed → barrage start → first KOs, verified by the authenticated RUSH_ACTIVE flag and captures) passes `BF_spec_lint --deep`. The list is at `D:/Games/Paldea/temp/ut-new-specs.txt`. Nothing has run natively: the walk direction, menu input timing, yard spawning and the field KO are unverified.
