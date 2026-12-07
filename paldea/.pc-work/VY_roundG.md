# VY round G (2026-12-04): refgate over the queue, far sea, green-triangle fix plans

## 1. Refgate (VY_refgate.py SPEC... ; exit 1 = stall risk)
- Gate = every name a mounted layer INTRODUCES (.bntx .trmsh .trmbf .trmtr .trmdl .trcol) must be held by a mounted
  layer, a shared-build mod, the VH overlay or stock Z-A. Names proven harmless in arrived runs (85c2a, 90h5, 90p2)
  are accepted for any layer (`--accept SPEC` adds more).
- Fixed this round: the reference cache kept 3 referencing files per name, so cached runs could under-report
  (97b: 140 fresh vs 0 cached). Cache is now refs2-* with every referencing file.
- Queue results: D:/Games/Paldea/temp/vy/gate-run2.txt (92 VH specs above HOLD + 85c2/85c2a calibration + 85c2h).
- Fixed in place (backup `.pre-vy-ws2`):
  - 85c2f: vy58-mat-compose-02 -> -03 (VY_mat_fix3.py). -02 was fixed against 85c2's stack, which held files 85c2f
    lacks (712 names, e.g. cliff14_01_01_ao.bntx only in cgroup/vy42). -03 also leaves out the 70 vy17 cliff files,
    so the accepted cliff look is untouched.
  - 97b: vy46-budget -> vy46-budget-02 (VY_ref_add.py: 55 Mesagoza c01oldcity textures added from SV).
- Not covered: the 115 non-VH specs in the queue (house, MH, XD, WJ, XN, XB, vq-reg).

## 2. Far sea
- SV: the open sea is objects_un_sea01 in world_resident/outdoor_resident (100 km plane, y 27). The port carries it
  (W4V_water: clipped per tile + far ocean p1_wrld_ocean, material objects_un_sea01_water01).
- Z-A's Lumiose canal water (t1_blue_water) uses the same Water shader and the same option set. Only 3 options
  differ: EnableHorizonFog (SV True, ZA False), EnableVertexFoamMask (SV False, ZA True), EnableConservativeFoamFade.
- Missing piece (inference): SV's horizon fog takes its colour from SV's Paldea environment, which the port does
  not run; under Z-A's environment it draws the pale grey-white band. Test: vy84-sea-hfog (EnableHorizonFog False
  on all 98 water01 rows) in vhn-85c2h = 85c2a + vy84. 86c3 (vy30, vertex G = 0) tests the other hypothesis.
  If 85c2h is right but loses SV's soft horizon, the next step is SV's horizon-fog colour in our environment.

## 3. Green triangles (vy54 vs vy56)
- Static: vy54 keeps geometry, vertex colours and materials exactly (18 materials identical to vy32/vy52; no
  triangle shared by two materials, so draw order cannot matter). vy56 rounds the blend to 8 bit (max error 0.002,
  nothing clamped) but changes the declared format from W32_X32_Y32_Z32_FLOAT (blend in slot 0 = W) to
  R8_G8_B8_A8_UNORM (slot 0 = R): a component-mapping change, the stronger suspect.
- If vy56 wins: mount vy56-ground-h16 instead (VY_ground_h16.py: half floats, original W-X-Y-Z order, stride 44,
  -15 % vertex memory instead of -23 %). If that still shows triangles: 8-bit with slots reordered to W-X-Y-Z
  (R8G8B8A8 element order matching the float one).
- If vy54 wins: the merge itself (one model per tile, 15 empty models, 65,535-vertex splits) is the change; the fix is
  to drop vy54+vy56 (85c2n4) and keep vy52's per-sub-mesh parts. A narrower variant (per-sub-mesh models, original
  part order) only if the draw-call saving is needed.

## 3b. Update after 85c2n6 (lead: triangles remain without vy56)
- vy56 cleared (vy56-ground-h16 build stopped and removed).
- vy54's merge is data-exact, but vy54 is built from vy49 = vy32-terrain-all's REBUILT ground (VY_terrain_all:
  layer merge by albedo, blur, vy14 pairing, 3-layer-corner flag). 90h5 (soft, tan sand) draws the store's W4 ground.
  So 85c2n4 (no vy54) tests vy32's ground, not the merge.
- Faults with cause (inference from 85c2n6 vs 90h5 f15700):
  - hard green triangles: vy32 three-layer corners (grass / brown dirt / grey sand meet; a triangle shows only one
    layer pair, so the third layer cuts hard). Fix: in a new VY_terrain_all revision, split 3-layer triangles at the
    centroid (3 sub-triangles, each with its edge's pair; the centroid duplicated per part), then rebuild vy54 from it.
  - sand dark grey like ash, dark stones: vy32's layer merge (MERGE_DIST 15 sRGB) folded beach sand into a grey
    gravel/rock layer that dominated more vertices; plus vy13 env light (cooler). Fix: exclude sand layers from the
    merge (or MERGE_DIST lower), keep SV's sand albedo.
  - grass flat blotchy sheet: SIGMA 1.5 blur widens grass/dirt patches into large blotches, and no grass blades
    draw on the flat (only at the cliff foot). Fix: SIGMA lower on grass/sand, check grass instancers are mounted.
- If 85c2n4 is soft: keep vy54's merge rebuilt on the store ground (same tool, source = store) for draw calls.
