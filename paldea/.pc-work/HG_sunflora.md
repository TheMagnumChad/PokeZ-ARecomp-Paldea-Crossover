# HG/HH Artazon: Sunflora Hide-and-Seek

## HG (static fixture)

The static hg-sf spec reads Violet's table and absolute p1_wrlv hiding spots, and all thirty IDs match. The fixture prepares ten Z-A field spawner and transform row pairs using the W9X field structure, and the W16 wild_single record supplies species behaviour. A first discovery adds the spot to an ordered escort roster, and repeating it leaves the count at one. HG's seeded "five battle + five plain" selection is superseded by the SV rule below.

## HH (2026-12-01): SV rule, new stage, spec chain

### (a) SV selection rule (read from Violet `script/lua/bin/release/main/main.blua`)

`main.blua` is Haxe-compiled Lua 5.4 bytecode with hashed identifiers. [HH_lua54.py](HH_lua54.py) is a read-only undumper, and `HH_sunflora.py rule` re-reads and pins the rule:

- **SV does not select a subset, and nothing is random.** All 30 `gym_kusa_poke` rows are live during the test.
- Each row has an int state `findFlg`, with transitions 0→arg, 1→2 and 4→5.
  - State 1 means found and following (the test), and state 2 means brought to the lawn.
  - States 4 and 5 are the same pair for the post-gym `sub_001` game.
- A find calls the activator, which sets 1 in the test and 4 in the sub-event. The lawn hand-in sets 2 or 5.
- The class constant `SDF8E24895EBE382A` is **10** (the test target). The remainder is **30 − 10 = 20** for sub_001 ("You've found all the Sunflora in town").
- The test passes on any ten distinct finds. SV's message flow:
  1. A find shows `kusapoke_01` ("…will now follow you around").
  2. At ten, `kusapoke_05` says "bring them to the Sunflora Lawn".
  3. The keeper says `keeper_02` ("you have N with you"), then `keeper_04/05` (pass, then "head back to the lobby").
  4. The player reports at the lobby, and Brassius follows.
- The five `isBattle` rows (`pk_004–008`, KIMAWARI_03/01/02/04/05) battle when found.
- Leaving Artazon retires the test (`kusapoke_10/11`).

No other code in the table class references a random source, and the row decoder carries all eleven table fields.

### (b)–(d) Stage `chatgpt/HH/r1` (new; replaces the W25b trainer-encounter Artazon; no sealed stage edited)

[HH_sunflora.py](HH_sunflora.py) layers on W25b (menu backend, CH `stock-04-gated` event, same release name so PG composes unchanged). Stages:

| Stage | Path |
|---|---|
| Combined | `HH/r1/stock-production` |
| PG | `HH/r1/pg/stock-production` (PG_ET_ROOT) |
| ET-style effective | `HH/r1/effective/stock-production` |

- **(b) Native non-battle interaction.** The 25 plain spots are stock talkable Pokémon NPCs (`npc_pokemon_sub151_1` shape, W12 Sunflora encount row). A talk is the stock kind-1 talk path, with no battle.
  - Each find sets `FOUND_PK_nnn` and the lowest unset unary counter `COUNT_01..10` in one branch, so a repeat talk cannot count twice.
  - Count lines are SV's `kusapoke_14@N` and `kusapoke_05@10`.
  - The five battle spots keep W25b's trainer-row battle. Their kind-12 victory rows do the same counting and show a HUD count notice.
  - Each spot appears only while its FOUND flag is off (placement `flag_condition` op 2, as in `DS_dlc_bosses`).
- **(c) Followers.** Z-A has no stock field mechanism that makes an NPC Pokémon trail the player. The DX companions are standing holders (AI action 0, home range 0).
  - HH therefore jumps straight to SV state 2. Thirty lawn copies stand on authored rings round SV `event_pos_gym_kusa_goal` (r 2.2/3.4), each shown while its FOUND flag is on, with its SV `ranchMessageName` line where that label exists.
  - **Open:** a true trailing follower needs a native host module, for example a W25M-style actor follow using the W16 `wild_single` locomotion. This is not built here.
- **(d) Brassius handoff.**
  1. At 10/10 the keeper plays `keeper_04/05` and sets `CROSSOVER_SV_GYMTEST_KUSA_PASSED`.
  2. That flag is appended to DK's Brassius talk row by `gate_leaders`. The field stage keeps DK's badge order.
  3. The reception then plays `030_receptionist_03`.
- **Static checks:**
  - `HH_sunflora.py check` reruns `W25_combined.check` with `W25b_fixture.scenario_kusa` replaced by `HH_sunflora.scenario`. The scenario checks no find before the keeper, the ten SV-order finds (five battles), count = i with dedupe, PASSED only at 10, an 11th find leaving the count at 10, and the Brassius unlock.
  - `check_stage` verifies all 60 appearance gates.
- **Not yet handled:** the leave-town retire and the sub_001 post-gym game for the other 20.

### Spec chain (`HH_sunflora.py specs` → `D:/Games/Paldea/temp/hh`, list in `D:/Games/Paldea/temp/hh-ready.txt`)

Each leg follows the HD pattern: [HH_run.py](HH_run.py) runs the control on HH roots, the leg travels next to its actor, and each leg is seeded from the previous leg's private save. The first leg seeds from `hd-mushi-leader`, because the field stage keeps the badge order.

| Leg | Purpose | Flags |
|---|---|---|
| `hh-k-lock` | Brassius refuses before the test | PASSED and badge clear |
| `hh-k-start` | Keeper intro | sets `TALKED` |
| `hh-k-f01` | Find 1 (pk_001), then talk again | FOUND_PK_001 + COUNT_01; COUNT_02 clear (counter and dedupe) |
| `hh-k-f02`…`f10` | The other nine of the first ten (pk_004–008 battle) | each adds FOUND + COUNT_k; PASSED stays clear |
| `hh-k-pass` | Keeper at 10/10 | sets PASSED; inspect the lawn |
| `hh-k-reload` | Continue only | PASSED + 10 finds persist across Save/Continue |
| `hh-k-leader` | Brassius battle | requires the badge |

The "find all ten" legs are a QA save chain, not one run, because the W25 QA ring has 8 slots. Nothing has been launched, and no gameplay observation has been made.
