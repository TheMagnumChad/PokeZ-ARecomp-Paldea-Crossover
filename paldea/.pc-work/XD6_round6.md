# XD round 6 (2026-12-04): Titan scale, site table, regions, save chain, Bombirdier win/reward

## Scale (layer private/xd/titan-scale-01, unmounted; builder XD4_titan_scale.py)
- SV: Titan size = SRT scale of the field actor nushi_*_fp_<model> in Violet main_scenario nushi_*_010/_020
  (Klawf 5/5, Bombirdier 5/5, Orthworm 5/8, Iron Treads 8/8 [Great Tusk fp_1082 4/4], Dondozo 2.5/2.5, Tatsugiri 2),
  times the battle size roll (eventBattlePokemon_array: phase 1 scaleType M, phase 2 scaleValue 255).
- Z-A: trpokecfg floats 0/1 = min/max draw scale, lerped by encount talentScale (0-255). Alpha (oyabunProbability 1,
  W9's current lever) swaps to <model>_oybn.trpokecfg with min=max = 1.3-1.8 x normal max (pm1066 1.65 vs 1.1).
- Layer: Titan <model>_bousou.trpokecfg (W9 already routes Titans there) min = S1*mid, max = S2*max
  (Klawf 5.0/5.5, Bombirdier 4.5/4.95, Orthworm 7.5/13.2, Iron Treads 8.0/8.8, Dondozo 1.21/1.30) + cr02's
  encount table with the 10 Titan rows oyabunProbability 0, talentScale 0 (phase 1) / 255 (phase 2); all other rows
  read back unchanged. Tatsugiri left out (no cfg in the tier). VX rule needed: `before: ["w9-bosses-cr02"]`.
- Covers: draw size; hit body only as far as alphas show collision follows the object scale [inferred]. NOT covered:
  cfg floats 2-6 (lock-on/camera/bounds-like values, identical in plain and oybn cfgs) are unscaled, so lock-on height
  and camera distance stay at species size; if a03-style captures show the camera inside the Titan or the reticle at
  its feet, that needs a host hook scaling those reads (not written: no evidence yet which reads they are).
- Risk: any other Rogue boss of these species (raids) also loads _bousou and would be giant.

## Sites for VY: D:/Games/Paldea/temp/xd/titan-sites.tsv (149 actors, role column)
Roles: titan_phase1/2 (with SV scale), arven_battle_ally (*_frend), arven_talk (npc_event_*_030_friend),
herba_eat_point (*_eat_eff: the Titan eats the Herba mid-fight), arena_wall_invisible (base_prohibit_collision_*,
scale = extent), spawn_exclusion_area, event_trigger, scripted_motion_point (rock fall, escape), effect/camera.
No breakable-wall object in any nushi scenario. Cave = map label only (cave_map column; no coordinates in these scenes).

## Regions (XU order.txt position of 16)
Klawf 06_03 -> r21 (4); Bombirdier 01_04 -> r01 (6); Iron Treads 01_05 -> r01 (6);
Orthworm 07_05 / 07_06 / 08_06 -> r21 (4) + r22 (10); Dondozo/Tatsugiri 02_08 / 03_07 -> r02 (11) + r12 (9).

## Save chain (WF_site_save.py, lead, after each pass)
a03 (seed lumiose-open-01) -> --capture-from xd-klawf-a03 --name xd-klawf-site --hour 10 -> b05
b05 -> --capture-from xd-klawf-b05 --name xd-klawf-won -> b06 and c05
b06 -> --capture-from xd-klawf-b06 --name xd-klawf-dash -> c06 (c05/c06 also need ja-ride ingested)
Bombirdier: xd-bomb-a01 -> --name xd-bomb-site --hour 10 -> xd-bomb-b01 -> --name xd-bomb-won -> xd-bomb-b02.
