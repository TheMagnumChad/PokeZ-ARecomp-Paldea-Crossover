# IE: -tf21, the stock pre-battle call in every talk-started battle

*Claude implementation child (T3), 2026-12-01. Static only: no game, lock, compiler or host build. Nothing committed.
a23h battled natively (lead, 2026-12-01), so the -tf21 stages are staged. No -tf21 run has been made.*

## What -tf21 is
`-tf20` plus `API.SFF1F87E112A4234D(7)` before each talk-started battle. New stage names only; sealed stages are unchanged.

There are two shapes, because most generators have no talk event:

| Case | Rows | Change | Tested natively |
|---|---|---|---|
| Battle behind a W25C menu (W6C rows, EK5 Nemona, GC AI, W25b Tas show) | kind-1 `22 menu` → kind-10 `23` | the menu block makes the call (a23h's way); a mixed menu makes it only for the battle pick (`prebattle_pick`) | a23h (both picks). The pick gate is not tested |
| Bare talk battle (W6T, League, EC, PG Nemona, W25 gym tests) | kind-1 `23` | `[22 PokemonCenterEvent W25C_vs]` inserted before `23`; `W25C_vs` is a call-only key in event_ik | **No.** First batch items 2 and 4 test it |

The call-only shape is the stock `[22 Ev, 23 btl]` talk row (`Ev_m04_0030`, `Ev_m06_2960`, `Ev_m01_0110`); each of those
events makes the call itself.

**Mount rule:** the call-only key lives in the W6T mod's event_ik (inherited from `w6c-20-tf21`). A higher mod that
ships its own event_ik without `W25C_vs` (CH or HC services composed from stock) would send that command into the stock
Center code. Combined stages must compose their event_ik on top of the inherited keys (`ET/r1-tf21` does).

## The 8 stock VS-ready events without the call
Of 153 protos with `EV_CMN_VS_READY_01`, 8 lack it:

| Proto | Event | What it does instead |
|---|---|---|
| 773 | `Ev_m01_0079` | not a talk battle (runs from a battle-result row); fades with `transition_fade_inout` |
| 990 | `Ev_m02_2090` (rank Z) | its own scripted intro (camera, motions, dialogue), then kind-10 → 23 |
| 1099, 1132, 1172 | `Ev_m03_0500/1500/2500` (rank Y/X/W) | own scripted intro; kind-10 → code 27, not 23 |
| 1238 | `Ev_m04_0070` (secretary) | own scripted intro, kind-10 → 23 |
| 1868 | `Ev_m07_1100` | own fade and scripted intro, kind-10 → 23 |
| 6162 | reward menu | no battle |

All of them stage a bespoke intro. None of our events does, so none of ours needs that variant.

## Generators
| Generator | -tf21 handling |
|---|---|
| `W25C_menu` | `prebattle`, `prebattle_pick`, `call_only`, `mark_prebattle`; decode check covers all three |
| `W6C_build` | stages `-20-tf21` and `-20b-tf21`; `wrap_prebattle` (idempotent) in `build_map_talk` when `W6_TALK=tf21` |
| `W6T_trainers` | `--tf21` (all Fix 20 rules) on `w6c-20-tf21` |
| `DK_league`, `DW_league`, `EC_dlc_trainers`, `PG_progression`, `W25_gym_tests`, `W25b_tests`, `W25_glaseado`, `W25_combined`, `ET_stage`, run wrappers | `--tf21`; they get the wrap through `build_map_talk` |
| `EK5_stage`, `GC_stage` | `--tf21` or `W6_TALK=tf21`: stages `ek5-tf21`, `gc1-tf21`, call on the battle pick |
| Raids, Titans | no talk-battle event (no command 23 on a talk row in their generators): unchanged |
| `EK_stage1` (flags and speech), `FW_segin` | no battle: unchanged |
| W6C A/B stages up to -23h | historical controls: unchanged |

**Not ported:** the `-tf7` gym chain (`HD_specs`, `HH_sunflora`, `HS_levincia`, `HL_olive`, `HY_routes`, `HR_run` and their
queued specs). It pins `ET/r1`, `DK/release` and the `pg`/`effective` layouts, so moving it to -tf21 is a rebase. Their
talk-started battles will not start as they stand.

`GU_w12_restore` accepts only `tf20` paths; it needs `tf21` before a restore on these stages.

## Verification
### Staged (new D: dirs under `private/`)
- `w6c-20-tf21`, `w6c-20b-tf21`
- `w6t-{03,03-t1-f3,ds01,c02,c-ds01,dlc-02,dlc-c02,dlc-c-ds01}` `-tf21` roots (8)
- `chatgpt/FR/DK/release/w6t-league-0{1,2}-tf21` (stock), `chatgpt/EC-tf21`, `chatgpt/FR/PG/release/pg-progress-01-tf21-qa-open`
- `w25/r/{production-field,qa-open-field,production-qa-normal,production-qa-esper,production-dz-glaseado-v3}-tf21`
- `w25/fr/{menu,talk}-walk-talk/production-qa-{normal,kusa,denki,mizu,ghost,mushi}-tf21`
- `chatgpt/ET/r1-tf21` (combined, PG, effective), `ek5-tf21`, `gc1-tf21`
- Not rebuilt: the `gated-field` W25 layout (its `--gate gated` is no longer a CLI choice; no held spec uses it).

### Checks (static; no native run)
- `IE_check.py`: 36 staged roots, 0 bad. Every talk-started command 23 has the call-only event before it, and every
  menu pick that battles makes the call.
- Self-tests on `-tf21`: `--check` for both W6C stages, W6T (`-03-t1-f3`), EK5, GC, PG qa-open and W25 qa-open; the W25,
  glaseado and ET builds pass their fixtures; W6F gives identical results for `-tf20` and `-tf21` (W6T f3) and for
  `-20` and `-20-tf21` (W6C, whose old failures on inert rows remain).
- Sealed stages still reproduce: W6C `-20` and `-23h`, W6T `-tf20` (ds01), W25 gym `-tf20` qa-open, PG `-tf20`,
  `ek5`, `gc1`, EK stage one; W6F `--self-test` passes. `DK_league` has no check mode. `DK_fixture` was edited for the
  extra command but not run.

### Specs
- 33 replacement specs, 24 lint clean. The 9 held ones are the same 9 as under FR: six lack the W4D area stages
  `claude2/w4-staging/p1_dk1b` or `p1_db2b` (ie04, 05, 07, 08, 12, 13) and three wait for a save from their predecessor
  (ie16, 17, 26).
- First batch (`ie-ready.txt`): a23i (Distan row + Spinarak), ie09 (Katy), ie-ek5-a (Nemona), ie12 (EC DLC, **blocked**
  on `p1_dk1b`), plus ie01 as a mainland stand-in. a23i dry-check and deep lint pass (254-character path warning, as
  a16/a17); ie09, ie-ek5-a and ie01 deep lint pass; ek5-a and ie01 dry-check pass (`DK_run` has no dry-check).

## Cosmetic items seen in a23h
**"Arrowita".** TrainerData and trtype do not point at it. a23h used the stock row `Ev_sub_004_010` unchanged (staged row
equals stock), whose trtype is `MSG_TRTYPE_PRINCE` = "Rich Boy". a16c, with the same row and the stock NPC, reads "You
are challenged by Distan the Rich Boy!". The input that differs is the NPC: stock `npc_sub004_001` has asset `name`
`sub_004` (trname/namelist "Distan"), while our NPC uses `npc_schoolkids_m_00`, whose `name` is **None**. The string
"Arrowita" is in none of the extracted English banks, so what the game substitutes for a nameless NPC is unknown.
Suggested next step (not done): give each trainer's asset row a name label with a trname entry, and A/B one trainer with
`name = sub_004`.

**花葉蒂.** Seed-save data, not our overlay. It is the Traditional Chinese species name of Floette (monsname 670; the
same save shows Mewtwo as 超夢). The mounted W12 English monsname still says "Floette", and the HUD shows the name stored
on the party member.

## Files
`D:/Games/Paldea/temp/ie-replacements.txt`, `ie-ready.txt`, `ie/` (specs); `.pc-work/IE_specs.py`, `IE_check.py`.

## IR: the gym chain on -tf21 (2026-12-01)
*Claude implementation child (T3). Static only: no game, lock, compiler or host build. Nothing committed.
No native run. This supersedes "Not ported" and the GU line above.*

### How
`IR_tf21.py` switches HD_specs, HH_sunflora, HS_levincia, HL_olive, HL_specs, HY_routes and HR_run on `--tf21` (or
`W6_TALK=tf21`). The talk event is IE's (`wrap_prebattle`, `mark_prebattle`). Without the flag all names are the -tf7 ones.
Labels are `h?-` -> `r?-` (same length).

### New stages (under `private/chatgpt/`)
- `ET/r1-tf21/{stock-production,pg2/stock-production,effective2/stock-production}` (built with `W25_combined`,
  `PG_progression`, `ET_stage`; only qa-open existed)
- `HH/r1-tf21`, `HS/r1-tf21` (combined, pg2, effective2), `HL/r1-tf21`
- HY's course part (`claude/HY/r1/stage`) has no talk rows and is unchanged.

### Two mount faults fixed (they also affected IE's W25 and ET-combined specs)
- From -tf20 the W6T base mod ships `event_ik`, and `W25_run.mount` refused it as "Unexpected existing file under W25".
  It now replaces exactly that base member (SHA and private-copy checked) with the composed W25 copy.
- `W25_run.stage_for` and `W25M_run.mount_like_ey` had `chatgpt/ET/r1` hard-coded; they now follow the talk suffix.

Both were checked statically only (layer-by-layer file simulation of ET, HH and HS). The first W25-based -tf21 run is
the first test of the replace rule.

### Specs
- 138 in `D:/Games/Paldea/temp/ir/{hd,hh,hs,hl,hy,hr}/`; map `D:/Games/Paldea/temp/ir-replacements.txt`; queues
  `temp/ir/<chain>-ready.txt`. Seed order: `rd-mushi-*` feeds HH, HL and HY; `rh-k-leader` feeds HS.
- Stage, PG, DK and HL pins verified for every control. Lint: `rd-mushi-lock` OK, the other 137 report only a missing
  predecessor seed. Deep check clean on one sample each of HD, HH, HS, HL, HY, HR. MAX_PATH warnings (249-257) as before.
- `temp/ir/hr-ready.txt` still begins with the three MH mh-19 jobs; lint refuses them (slot labels used) and
  `HR_run --check` reports za-mh-19 not built. Resolve the host before any `rr-k-*` leg.
- Not touched: `W25M_plans`, `W25T2_build` (still read the -tf7 `ET/r1`).

### Checks
HH and HS `check` (-tf21 and -tf7), HL `check` (both), PG `--check`, `HY_routes --self-test`, `HR_run --check`,
`IE_check` on ET/HH/HS/HL (0 bad, no bare talk battle). HD has no self-test; its pins are covered above.

### GU_w12_restore
Accepts -tf20 and -tf21, including HH/HS. `--selftest` restores 211 slots on both `w6t-03-t1-r2` stages; tf21 stages
pair with their pre-compaction parties. Larger stages still stop on "pack coverage incomplete" (pack revision 02).

## LF: trainer intro name rollout (partial)
The is22 native control reported by the lead confirms that the NPC asset name supplies the personal name while TrainerData supplies the class. The existing W6C is22 stage reproduced all 33 files and its manifest under the static check.
`LF_trainer_names.py` prepares per-NPC asset aliases and extends localized `common/trname` banks. The synthetic shared-model test and stock English bank readback passed. The helper still needs localized inputs and generator integration.
`D:/Games/Paldea/temp/lf-replacements.txt` records the verified W6C control pair. The wider stage and spec rollout and remaining generator self-tests are pending. The selected SV archive lookup requires a configured game folder.
