# XS: Penny's Cassiopeia battle, corrected placement (stage plan, not built), 2026-12-04

## Confirmed from SV's decoded data (static, read-only from the player's Violet copy)
- Battle call: `team_0130` pc1928 `TRAINER_BATTLE('event_npc_team_0130_botan', 'botan_01', 'botan_01', 'sch_ground02_btpos', 1)`
  (D:/Games/Paldea/temp/si/skel-team_0130.txt line 60); result 1 = win.
- `sch_ground02_btpos` = **(15.75, 0.0, 7.5), yaw π (3.14)**, room frame `a_sch_ground01` (Z-A port `p1_eh09`, KN_rooms.md).
  Source: `world/scene/parts/field/resident_event/resident_btpos_/resident_btpos_{0,1}.trscn` (same in both). These two
  scenes are missing from the BZ index (BZ_sv.json), which is why round 4 found no node; read via W4_area_import.resolve.
  Neighbours in the same table: `sch_ground01_btpos` (-15.75, 0, 7.5) (the other court), `school_gate_btpos`
  (2392.5, 165.75, -1872.83) (Clavell, city frame), `c01_stairs_btpos` (2392.22, 142.7, -1754.11).
- Battle tail actor spots (team_0130): Penny (14.75, 0, 18.5) yaw 172.87°, player (16.75, 0, -3.5), Clive (24, 7.5).
  The btpos is their court centre: x midway, z = 7.5 between 18.5 and -3.5. Talk spot before it: `team_0130_always`
  botan (0, 0, 3) yaw π.
- team_0190 (`event_npc_team_0190_botan`, city p1_msc1 (2392.52, 142.59, -1753.48), yaw 0, next to c01_stairs) is the
  **farewell + TM169 Draco Meteor (item 2229)**, not the battle.

## What is wrong today
1. `oz-ap2-tf22` (PM_stage.py) puts Penny's **battle** at the team_0190 farewell spot in p1_msc1, gated on nothing Starfall.
2. `xs-finale-02` / `xs-epilogue-01` (XS_finale.py) put Penny in the schoolyard room at her tail spot (14.75, 0, 18.5) with
   the right gate, but W6T centres the battle court on the NPC (`W6T_trainers.py:888 B.court(e['court'], e['za_xyz'])`),
   so the court sits 11 m north of SV's (14.75, 18.5 vs 15.75, 7.5).

## Corrected placement (new stage `xs-penny-01`, twin over xs-epilogue-01's parent; XS_finale/epilogue stay queued)
| actor / object | area | xyz | yaw |
| Penny talk + battle NPC (tr0050 junior, template PENNY_T) | p1_eh09 (a_sch_ground01) | (14.75, 0.0, 18.5) | 172.87° |
| battle court `bae_pld_xs_penny` centre | p1_eh09 | **(15.75, 0.0, 7.5)** = sch_ground02_btpos | 180° |
| player arrival for QA | p1_eh09 | (16.75, 0.0, -3.5) | 0° |
| Clive (tr0081, look only) | p1_eh09 | (24.0, 0.0, 7.5) | -90° |
Court centre override: a new XS wrapper rebinds `W6C_build.court` for the one court name `bae_pld_xs_penny` to the btpos
centre (generators unchanged); every other court keeps the NPC centre. Unproven: whether Z-A moves the player and Penny
onto the court ends at battle start or fights where they stand (the 11 m offset matters only in the first case).

## Lock behind the five base clears (all on the Penny talk row, branch 0, so a seed that sets only xs_clavell cannot skip it)
`CROSSOVER_SV_DAN_{AKU,HONOO,DOKU,FAIRY,KAKUTOU}_CLEAR` on (5) + `PLD_TZ_XS_CLAVELL` on (Clavell won, team_0115)
+ `FSYS_YMAP_SCENARIO_DAN_FINAL` on (team_0110 sets it) + `PLD_TZ_XS_PENNY` off. Win row (`btl_pld_tz_xs_penny`): PLD_TZ_XS_PENNY on,
DAN_FINAL off (team_0160 order kept as today). Any other branch on her row is ordinary talk (no battle).
OZ side (oz-ap2-tf22): its p1_msc1 Penny must stop offering the battle; the spot becomes the team_0190 farewell, which
xs-epilogue already gates on DAN_FINAL_03 (TM169 given once). This is OZ's stage: a request, not an XS edit.

## Checks for the stage when built
W6T check, compose check (XS_compose2 rule set + the five CLEAR gates on the Penny row), BF lint of a twin of
xs-finale-b01's Penny leg: seed `xs_penny` arrives at (16.75, 0, -3.5), talks, battle starts; FAIL if the battle starts
without the five clears (negative seed with one clear off).
