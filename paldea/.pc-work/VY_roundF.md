# VY round F (2026-12-04): bisect step 2, stall tools, all-Paldea classes, interiors, far l band

- Bisect step 2 (use only if 85c2a and 85c2m both stall): vhn-85c2b (-vy48), vhn-85c2l (-vy33). PASS/OK/UNREVIEWED 0.
- VY_stall_culprit.py stall LABEL: last reads attributed to the providing stack layer + last scene/.trins + final-3-s
  share by layer. 85c2: last reads are stock tree LOD1 meshes ('base'); final 3 s = base 2096, vy58 83, vy54 64,
  vy7 36, vy28 9, vy56 4. Last scene p1_g0300 (vy-overlay).
- VY_stall_culprit.py empties LABEL: near-empty resources in the stack. 85c2: only vy54 (1,110 .trmsh + 1,110 .trmbf,
  referrer = the .trmdl in each sub folder); vy48's 32 .trins are 96 B and were never read in 85c2; vy33/vy58: none.
- VY_scene_diff_all.py -> D:/Games/Paldea/temp/vy/scene-diff-all.tsv (11,035 SV roots; route share + route status).
  Not on the route at all (unreviewed): Team Star bases 553, story sub-events (s1/s2) 68, Titan arenas/walls 65,
  gym props/tests 46, totter-prohibit 32, invisible walls 5, cave entrances 4, navmesh 3, other 21.
  Not in SV's p1 scene tree at all: raid dens + Tera crystals (runtime spawns), Area Zero (own area), stakes (none found).
- VY_room_diff.py (SV room tree vs kn-03): player house a_t01_i01: SV 20 scenes / 290 nodes, port 1 / 28; SV has no scene
  lights or particles in the house; 2 pe_AudioGenerator (window wind / curtain) + scripted TV/door sounds are stripped;
  the night model a_t01_i01_night (ObjectSwitcher by time) is not in the port. Gym a_t03_g01: no lights/particles/
  audio in SV either; port keeps 1 area .trlgt per room. SV has no Pokemon Center interior (outdoor counter).
- Far l band (1870): 148 placed roots in SV's l scenes; on route tiles 8 (6 templates: lighthouse 203 m, Center
  machines 397-1115 m), all already in vy67's detail parts. vy80 route-only would add nothing new; skipped.
  Off-route within 1870 m of the court: 13 templates (Grasswither shrine 616 m, 9 Center sets) + 20 SceneObjects:
  templates come with vy68-templates-all (spec exists); always-loaded l parts (vy64 method + template expansion) next.
