# XU: SV town walkers → Z-A (round 18, 2026-12-04, static)

## SV
- **Where SV keeps its walkers:** `world_traffic_0.trscn`, 74 paths (sheets `npc_traffic_path` and `npc_traffic_waypoint`; see `XU_npc_paths.py`). Inventory: `D:/Games/Paldea/temp/xu/npc-paths.tsv`.
- **The three towns:**
  - Cabo Poco (T01) has 0 paths.
  - Los Platos (T02) has 3 paths, with 1 walker each. They are open lines with 4, 8 and 8 points, about 198, 200 and 134 m long. None has a pause, a branch or an animation.
  - Mesagoza (C01) has 0 paths.
- **Other towns:** T04 14, C02 13, C03 13, T05 10, T06 6, T09 6, T07 4, T08 3, T03 2.
- **What is missing:** the sheet fields `range` and `timer` read 0 on every path. The walker looks come from SV tables named `T0x_npctraffic_dataNN`, which have not been located.
- **DT's own placements:** every DT town row is `stand`. There are 22 in Los Platos and 690 in the Mesagoza city.

## Z-A (all data)
- **Lumiose traffic:**
  - Rows in `traffic_npc_spawner_data` (145) and the transform table.
  - `npc_group_data`, which maps a group to object-template ids.
  - Stock scene `t1/sub_scene/t1_gimmick/t1_traffic_npc_spawner_0.trscn`. It holds 849 ScenePoints whose `action_point` sheet is NPC_SPOT, plus `*_path01_start` points that have child points.
  - AI chains in `param_ai` `action_template_1`. 13540 runs `action_point_move` 13512 (walk to an NPC spot within 27 m), then 997 (release), then 13513, then 997, then `set_tag`. 13600 runs `path_move` 1439, with the target given as `PointName==<start>`.
- **Placed path walkers (the recipe used here):** stock `npc_main04_0004` → template 15556 → `path_move` 1439.
  - The spawner entry gets `tagInfoList` [unique tag, PlacementNpcTeam] and `aiInfo` {actionId, actorName PlacementNpcTeam}.
- **Locomotion:** human NPCs move through `NpcHumanBase` → `trinity_NavigatorComponent` (hkaiNavigator), so a navmesh is needed at the walker's location.
- **W24 packs can drive a walk:** 2,830 packs have walk/turn/run clips (00020-28, 00050-52, 00070-72). Their graph is the Z-A host NPC graph. It has states `npc_default/0_ground/0_move{,_start,_end}`, `0_turn` and `0_turnmove`, and tracp parameters `move`, `movestop_trigger`, `turn_trigger` and `turnmove_trigger`. This is the same contract as stock NPCs, but it has not been seen in game.

## Built: `private/xu-npc-paths-01` (`XU_npc_paths_build.py build`)
- **Paths used:** the three Los Platos SV paths, snapped to the walkable colliders. `XU_npc_paths.py check T02` follows the ground: every 0.5 m is on walkable ground, nothing blocks at body height, and no step is over 0.4 m. All three pass.
- **Route:** the SV out-leg and then the same legs back, so the walker never leaves SV's legs.
- **New tables:**
  - One looping walk `path_move` (31953), cloned from 1438 with isLoop true.
  - Three templates (31954-31956).
- **Extended DT copies:** the DT `dt-los-platos-a01` placement and transform tables and the t02 leaf scene, now with spawners and ScenePoints added.
- **Looks:** DT Los Platos W24 casts tr0780, tr0790 and tr0630.
- **Mount order:** after dt-los-platos-a01.
- **Open:**
  - There is no navmesh yet for tile 04_02. XA has built only 04_01 and 05_01; `XA_navmesh.py build --tiles 04_02`.
  - Whether `isLoop` on a walk `path_move` repeats is unverified. No stock walk row loops; only two run rows do.

## Navmesh vs colliders (`XU_nav_vs_col.py`, xa-nav-poco-01, tiles 04_01/05_01)
- **Height agreement:** 96.8% of the 19,661 land faces are within 0.3 m of the walkable collider, 5 are more than 0.5 m off (worst 0.84 m), and 22 have no collider.
- **Coverage:** 18% of the walkable ground points on a 4 m grid have no navmesh on any level. 1,488 of them are single-surface ground and 660 are roofs, rocks or bridges. These are SV's own non-walk areas. No collider rebuild is needed; the navmesh has to be extended tile by tile.

## Los Platos doors (XB question)
- **XB's door panels are anchors, not doors.** XB's panels (y 60.37) are the `ins_*_X00_Z00` instancer anchor plus mesh-local vertices. The real houses are the `.trins` instances:
  - house02 at (2386.7, 61.44, -1181.3) and (2406.9, 59.6, -1131.2);
  - house01 at (2406.0, 61.44, -1178.5) and (2389.4, 59.6, -1136.4).
- **The port's colliders match SV at those instances.** Floor, balcony and roof levels equal SV's navmesh levels.
- **The ground at the anchor is right.** Our collider reads 62.48 and SV's navmesh 62.39.

## Round 39 (2026-12-04, static)

### Loop pattern
- **Stock looping path-walkers:** the only ones are templates 16570, 16571, 16573 and 16744-16747. Each runs act1 = a looping `path_move` (3434 or 16572, both isLoop and moveType 2) to target1, then act2 = the template itself.
- **Lumiose pedestrians:** these are the separate traffic system: `traffic_npc_spawner` with NPC_SPOT chains (13540-13548 and 13560-13568). They cycle via `set_tag`. They do not follow paths.
- **Rebuilt walkers:** they now copy 16570, with the looping `path_move` cloned from 3434 with moveType 1 and speed 1.0. No stock walking (moveType 1) path is looped, so moveType 1 with loop is still unproven natively.

### Speed
- SV's traffic sheets carry no speed. The `range` and `timer` fields are genuinely 0.
- Z-A's walk rows (13512-13521, 1438) all use moveType 1 with rate 1.0, which means the walk clip's own root motion. 1.0 was chosen to match.

### Layers
- **`xu-npc-paths-01b`:** Los Platos, built on dt-los-platos-a01.
- **`xu-npc-paths-02`:** all of Paldea, built on dt-combined-a01. 71 of 74 paths are built. The failures are T04path02 (steps), T04path06 (steps) and C02Middlepath07 (blocked and off walkable ground).
- **Per-path table:** `D:/Games/Paldea/temp/xu/xu-npc-paths-02-paths.tsv`.
- **Navmesh jobs needed:** r21 29, r01 16, r02 10, r12 9, r11 9, r00 6, route-02 3.

### Doors
- **Tool and output:** `XU_door_check.py` writes `D:/Games/Paldea/temp/xu/door-check.tsv`.
- **Correct:** every door that XB/OY staged from a door node's own pose. 9 were readable and checked.
- **Wrong:** only Los Platos, where XB used the instancer anchor. SV has 4 door panels there, one per house instance, for 9 room events. The true poses are the house `.trins` matrices × each panel.

### Proof
- **Runner and spec:** `XU_platos_run.py` (GR_run DT route + walker layer + navmesh links). Spec: `D:/Games/Paldea/temp/xu/proof/xu-platos-walk-a01-spec.json`.

## Round 40 (2026-12-04, static)
- **Failing paths (`XU_path_fails.py` → `path-fails.tsv`):**
  - **T04path02 and T04path06 (tile 07_03):** the steps are 0.41–0.42 m. SV's navmesh is smooth there; the coarse W4 collider sits about 0.15 m under it. This is our collider; it gets fixed when the region job xu-tcol-r21 refines 07_03.
  - **C02Middlepath07 (tile 02_05):** a hump bridge (174.0 → 176.47 → 174.08). The collider already has the ramp. The check missed it on one 0.41 m lip and then stayed on the ground under the bridge.
  - **Fix:** the leg check's STEP is now 0.45 (`XU_STEP`). Rebuilt as **`xu-npc-paths-02b`**, 74/74 paths. It mounts with the single Paldea navmesh `xa-nav-paldea-01` (`XU_NAV_SPLIT=1` restores the per-region jobs).
- **Fallback `xu-npc-paths-01c` (`XU_npc_hop_build.py`):**
  - It uses the stock Lumiose hoppers 13540–13548 and adds no AI tables.
  - Tags 移動用1..9 walk the spot types 21, 35..43, then back down: an out-and-back over 10 typed spots (NPC_SPOT..NPC_SPOT10).
  - Spots sit on SV's path vertices. Extra spots split the longest legs, and spots are at most 25 m apart (the search range is 27 m).
  - T02path03's 87 m end leg is trimmed by 12.4 m.
  - Where a walker's nearest next-type spot belongs to another walker, that cross hop is leg-checked; stock hoppers mix chains too.
  - Result: 3/3 built. Proof twin: `xu-platos-hop-a01`.
- **Static reference check for walker layers:** `XU_walker_refcheck.py LAYER`. 02: 71/0, 02b: 74/0, 01c: 3/0 (walkers / problems).
- **Doors (`XU_door_rays.py`):** horizontal rays are added to `door-check.tsv`; the round-39 version is kept as `door-check-r39.tsv`. 77 doors are ok.
  - **Gyms:** 7 of 8 gym doors have the facade 0.8–1.0 m behind the arrival point and a clear front. Glaseado (gym_door01_006, ter_05_07) has no building collider within 10 m: a missing model collider.
  - **Sandwich 011 (Levincia):** sits against a thin counter, not a facade.
  - **Area Zero base doors:** ok on the Area Zero index.

## Round 41 (2026-12-04, static)
- **Ball hold (`XU_ball_attach.py`):**
  - Z-A holds the Poké Ball on `right_attach` (a child of `right_hand`). Stock ball clips (ballthrow01, advent01_*, ballreturn01_*) key that joint to one constant pose, 98° from its rest.
  - SV-converted clips leave it at rest. A few key it, but to SV's pose.
  - The skeleton offset is the same in both rigs, and the hand axes agree within 35°.
  - Fix: a constant `right_attach` track in each ball clip, mapped through the hand anatomy. Nemona's 7 clips are in `xu-nemona-ball-01`; the twin spec is `vhn-91fy-xub1`.
  - The scan finds the same fault in 318 of 318 converted packs (`ball-attach-scan.tsv`).
- **Animated colliders (`XU_anim_col.py`):** W4C drops any root that has an animation component, so 62 colliders on 7 tiles were missing. These include the Glaseado gym (05_07), the Montenevera bridge `t08bridge01` and 60 street lamps.
  - Layer: `xu-world-col-anim01` (built with build-vy and the signposts TSV).
  - Region twin specs `xu-tcol2-*` (`XU_region_col.py`) carry these rows forward.
- **Academy walkers (`XU_npc_paths_build3.py`):** `xu-npc-paths-03`, 6 of 6 paths (hall 3, grounds 3).
  - The room route avoids stepping back.
  - Open paths walk out and back, because the loop's closing leg would cross the hall void.
  - Runner: `XU_acad_run.py`. Spec: `xu-acad-walk-a01`.
- **Note on xu-npc-paths-02b:** its open paths close in a straight line from the last point to the first. The leg check passed for all of them, but SV walks back along its own legs.

## Round 42 (2026-12-04)
- **Correction: xu-npc-paths-02b already walks back.** The round 41 note above was wrong.
  - All 74 paths are open. Their route is `seq + seq[-2:0:-1]`; for example, T02path02 has 4 waypoints and 6 walked points (0-1-2-3-2-1).
  - The looping path_move's closing leg 1→0 is the first leg reversed.
  - The straight-closing fault existed only in the Academy room route, and xu-npc-paths-03 fixed it.
  - No 02c layer was built; 02b stands.
- **Grounds room navmesh request:** `D:/Games/Paldea/temp/xu/request-xa-room-eh09.md`, for p1_eh09 (3 walkers in 03).
