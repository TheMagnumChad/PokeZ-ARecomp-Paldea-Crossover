# VY: SV-vs-port scene diff, route tiles 04_01..05_03 + Cabo Poco + Los Platos (static, 2026-12-04)
SV side: 978 scenes reachable from SV's field load tree (VY_scene_diff.py sv; 107 tree links resolve to no file),
1242 roots on the six tiles or global. Port side: 6744 Z-A-format scenes mounted by vhn-85t2's stack (21 layers;
vy67 = route templates; vy68 = same rule on all tiles, not yet built). Table: D:/Games/Paldea/temp/vy/scene-diff-route.tsv
(VY_scene_diff_table.py). Port scenes carry ONLY Model, Collision, Animation, ModelInstancer, CombineLOD and W4's
ConditionalStreaming; every other SV component type is absent from port scenes (carried elsewhere as data, or lost).

## Lost, ranked by first-hour visibility (roots on these tiles; Z-A stock uses of the component in brackets)
1. Item balls: 297 (ParticleComponent glint, GroundPlace, AIPerceptual, no-encounter sphere). Only TM balls come back
   (HU tm-01 / QO pickups). Z-A has its own field-item system: map SV item table -> Z-A ball spawns. M-L.
2. Route guideboards (signposts): 23 roots, 16 models (objects_un_guideboard01) in streaming_event/world_board, a scene W4
   never converts; popup text on all 23. Visual = vy67 method on world_board (S); text needs the popup host (M).
3. Ambient particles: 77 (cave glow schistostega 26, waterfall spray 22, flowers 9, birds 2, town smoke/fountain) in
   effect_area01_streaming_* and towns. ManagedParticle [4216]; vy72/vy73 restore 5. S-M per effect kind.
4. Ambient sound: 30 emitters (w01/w08_sound: waterfalls, wind, rain on wooden bridge, cave howl; Center BGM/hum)
   + 12 tree EnvSound. pe_AudioGeneratorComponent [747], ti_EnvSoundComponent [1856]: needs an SV->Z-A event map. M.
5. Local lights (night): 18 LightApplier (fel_*_pointlight in env_area01 for the t01 house, t02, d01; Center; picnic
   lanterns). Stripped by W4Town (W4TOWN_LIGHT=strip default). LightApplierComponent [755]. S-M (.trlgt check).
6. Story-plan ruins: 32 roots (objects_un_plan_ruin01_* arches/walls) in plan_ter_04_02 / 05_01. Plain models; check
   the plan condition first. S.
7-12. Center BGM/lights; cliff ladders (05_03) + lighthouse ladder camera; examine texts (6 house lines t01_01..06,
   4 boards); tree shake + action points; river current (16 WaterFlow triggers); 2 picnic NPC sets.
13+. NPC traffic paths, rummaging, story walls (29), world-end walls, climb/water-detection volumes, effect switchers.
Carried (data or W4): static models 328/330 (2 Mesagoza leftovers: c01oldcity1test01, c01terrain01 xl), CLOD 39,
NPCs (DT/XN), trainers (W6T), fixed symbols (W16), coins (BJ, inference), fly points (BB), map change (BZ),
streaming sensors (W4 ConditionalStreaming), collision-only roots.

## Asked-for classes not present in SV scenes
Reflection/light probes, fog/wind/weather volumes, footstep/material zones, occlusion volumes: no scene component in
SV's tree for these tiles (SV drives env/weather from resident tables; footsteps use FieldAttributePicker on actors,
77 here, all on NPC/trainer/Center roots). Camera volumes: 6 field_camera_influence sheets (lighthouse ladder).
Water surface: outdoor_resident models (W4V_water, carried). Birds: 2 field_bird particles. LOD: 1 ModelLodSetting.

## Mesagoza 14.9 MB (VY_big_scene) explained
violet_scene_compose.compose_scene_batch copies the native block TWICE by design (head kept at its offset for the
root fields + a whole aligned copy that the new root vector points into): out = 2 x native + donors + vector (checked:
+25,016 bytes for one donor; roots 6251 = 6250 + 1; objects identical). The first copy is dead bytes, not duplicate
placements. The staged 7.4 MB native is itself 3.9 MB dead from W4's own compose passes (W4_scene_write re-write =
3.48 MB, parse-equal). Safe to use; optional compaction: W.write(W.parse(out)).
