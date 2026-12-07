# W13 follow-up 4 · Compass doubles → Z-A multi-opponent battles (plan, data-only)

*Claude child of Claude-lead (T3), 2026-11-30. Static research only: no game, native job, compiler or lock. Every finding below comes from the stock Z-A 2.0.2 files in `private/w9/za/files` and `private/riding/za-main.flat`, read on D:. Nothing was written to any stage. W6T was not edited.*

> **Superseded 2026-11-30 (user decision): "I'd rather just rework all double battles into singles."** Variants A and B (two-opponent rows, companion NPC) are dropped and will not be built. W6D implements `W6T_trainers.py --doubles singles` instead: every SV/Compass double is one ordinary single battle with the full party. See [W6D_doubles.md](W6D_doubles.md). The stock-data findings below remain valid as research.

## Question

Pokémon Compass turns 72 of W6T's placed Paldea trainers into SV double battles (`battleType _2vs2`). W6T's Compass profile (`private/w6t-c01`) currently keeps each of them on its **stock single team** (`team_source: stock_fallback_compass_double`). Can Z-A's real-time battle system run a trainer battle with more than one opponent, and can an SV double be converted into one with data only?

## Answer: yes, Z-A ships native 2-opponent trainer battles on the same data path W6T already writes

### Evidence (stock Z-A data)

1. **`ik_event/bin/event_trainer_battle_data/trainer_btl_data_global.bin`** has 320 rows. W6C/W6T already append rows to this table through `W6C_flat`. Its field use:

   | Shape | Rows | Fields |
   |---|---:|---|
   | 1 opponent | 275 | `s1` trid, `s2` npc, `s14` lose msg, `s20` battle type |
   | 1 opponent + ally | 2 | adds `s7` ally trid and `s8` ally npc (`Ev_m06_multi` + `multi_npc_main_co_boss`) |
   | **2 opponents, no ally (1-vs-2)** | **17** | adds **`s3` second trid, `s4` second npc, `s15` second lose msg**, e.g. `btr_Ev_sub_124_001`: `Ev_sub_124_001_megax_m` / `npc_sub_124_001` + `Ev_sub_124_001_megay_m` / `npc_sub_124_002`, type `btl_2on2_sub124` |
   | 2 opponents + ally (2-vs-2) | 26 | all of the above plus `s7`/`s8`, e.g. `btl_Ev_d00_1010_01_kusa` (`2on2_npc_main_nu_boss_m` + `2on2_npc_main_ga_leader` vs the player + `multi_npc_main_rival_m`), type `btl_2on2_01` |

2. **`event_battle_type.bin`** has `btl_2on2_00..05` and `btl_2on2_sub124` rows: their own intro (`ee354` / `ee290`), VS (`ee353`) and music, and `MSG_TRTYPE_TAG_01..04` as class labels. A converted battle clones one of them, as W6T clones `tr_rankV_rankup` today.
3. **Each opponent is an ordinary `TrdataMain` row with its own party.** `Ev_sub_124_001_megax_m` and `_megay_m` each hold one Raichu. `Ev_d00_1000_01` and `_02` each hold three. `aiDouble` is false on all of them, so the 2-opponent battle needs no double-battle AI flag. Z-A's `TrdataMain` has no `battleType` field. The `trainer.BattleType {_1vs1,_2vs2}` and `DataType MULTI` enums survive only in the schema.
4. **`trigger_trainer_battle_global.bin`**: 100 of its 842 rows name these battles. Kind 96 rows are keyed `[btl, "2", "<opponent index 0|1>"]` and run command 140 (`["0", "chara_005_nu_n", "BTL_STRID_STD_NPCtag_01"]`): per-opponent battle text. The kind 12 victory row is still keyed by the one `btl` id, so W6T's won flag works unchanged.
5. **Executable** (`za-main.flat` strings): `NpcPutoutPartnerOrder_2vs2` (the NPC send-out action for this battle form), `L_ball_set_00/ptn_2vs2` (the battle HUD's two-ball pattern), and `BTL_STRID_STD_NPCtag_*`. Separately, `BossAlertMinionBattleUsually` / `BattleUsuallyDelayTimeGroupMinion` (boss + minion wild groups) and `Add_Player_Hate_For_Coop` / `AimAlliedPartner` (co-operative wild aggression) show that the real-time engine handles several hostile Pokémon against the player's one. The Rogue Mega boss table (`event_boss_battle_data`) has `*_multi` variants with an ally NPC (`multi_npc_main_rival_m`, `_friend_f/m`, `_korrina`, `_detective`).

So "one player vs two trainers, each with one active Pokémon" is a stock Z-A battle form. That is how an SV double plays: two enemy Pokémon active at once.

### What does not exist in Z-A

There is no stock row where **one** NPC fields **two** Pokémon at once. Every 2-opponent row names two different NPC actors (`s2 ≠ s4`). Every SV double W6T places is one trainer (dragontamer 8, mountain 5, sch_girl 5, sch_young_f 5, karate 4, …). That is the only gap, and it decides the profile below.

## The 72 Compass doubles

The Compass TrainerData came through the W13 layer (`compass-delta-01`). All 72 are in `w6t-c01`. Party sizes: 2 → 14, 3 → 23, 4 → 17, 5 → 10, 6 → 8. Every one has at least two Pokémon, so every one can be split.

## Conversion (data-only; W6T's existing writers)

Per double `T` (Compass row `R`, W6T ids `trid`, `npc`, `btl`, `flag`, `court`):

1. **Split the party.** An SV double leads with slots 1 and 2 and refills each side from the back. Write `trid_a` = slots 1, 3, 5 and `trid_b` = slots 2, 4, 6 of `R`, through W6T's own TrainerData projection: moves, levels, items, `changeGem` kept in the manifest, `aiDouble` dropped. Use `zaRank`, money, AI and view/hearing as W6T sets them for singles. Split money so the total payout equals one SV payout. `moneyRate` goes on `trid_a` only and `trid_b` gets 0, until the payout rule is verified.
2. **Battle row.** Clone the donor `btr_Ev_sub_124_001` (2 opponents, no ally) instead of `btl_npc_trainer_rankV_rankup`:
   - `s0 = btl`, `s1 = trid_a`, `s2 = npc`, `s3 = trid_b`, `s4 = <second actor, see profiles>`;
   - `s12 = court`; `s14`/`s15` = lose messages; `s16 = "100"` as in the donor;
   - `s20` = a new `event_battle_type` row cloned from `btl_2on2_sub124`, with `f12` = the trainer's own `MSG_TRTYPE_*` (W6T's mapping).
3. **Per-opponent text.** Two kind 96 rows `[btl, "2", "0"|"1"]` cloned from the donor's, pointing at the trainer's model name and W6T's battle messages.
4. **Victory.** The existing W6T kind 12 row `[btl]` → command 8 sets `flag`. It is unchanged.
5. **Court.** W6T's `bae_pld_w6t_*` court must hold two opponent slots. Stock 2-opponent courts (`bae_Ev_sub_124_001`, `bae_Ev_d00_1000`) carry their own anchor layout in `s13` (`vec32`/`vec8` blobs). W6T's courts clone a single-trainer donor court. The court donor must switch to `bae_Ev_sub_124_*`, which is a scene edit of the same kind W6T already does.

### Profiles: dropped

Variants A (same actor) and B (companion actor) and the two-probe recommendation were removed on the user's decision. Option C's stock-team fallback survives only for Compass doubles whose own party has an unported form (W6D).

### What is not data (and not needed for this plan)

- SV double-only move targeting (spread moves hit both foes and the ally). Z-A real-time moves have their own area rules. The plan keeps Z-A's.
- SV `aiDouble` behaviour (focus fire, protect partner). Z-A's per-trainer AI runs once per opponent. No port is planned.
- Ally-side doubles (SV multi battles with a partner) are not in the 72. Z-A's `s7`/`s8` ally fields cover them later (Blueberry tag battles, K_gyms_league_star Montenevera/Ryme). Ryme's gym double is one trainer: profile A or B again.

## Next steps

Replaced by W6D: `--doubles singles` stages `w6t-c-ds01`, `w6t-dlc-ds01` and `w6t-dlc-c-ds01`. The probe is `W6D_w6t-compass-double-ds01-spec.json`. See [W6D_doubles.md](W6D_doubles.md).

[W13 integration record](W13_compass_integration.md) · [F field map row 22](F_trainer_mapping.md) · [W6T](W6T_trainers.md)
