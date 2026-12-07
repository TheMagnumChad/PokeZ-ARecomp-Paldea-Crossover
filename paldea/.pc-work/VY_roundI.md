# VY round I (2026-12-04)
- (a) 85c2n4 green on the slopes: store ground vs vy32 ground on 04_01/05_01: identical vertex positions (266k), identical
  material rows, steep faces already side-projected in the store (UV/world area 0.95), grass weights equal (mean 0.186
  both; vy32 greener at 1,055 vertices, store at 198). Not the ground: n4 loaded the light class (court0401=454), a
  different camera and fewer streamed cliff models; the bare heightfield slopes (grass/rock pair) show where the cliff
  models are missing. 85c2s needs no twin. VY_store_boxuv.py written, its output removed (no effect).
- (2) Store ground all tiles: D:/Games/Paldea/temp/vy/vy85-store-b1..b6-spec.json (91 tiles outward from Cabo Poco).
- Far sea, 86c3 f8900: teal top edge rises straight from row 640 (x 0) to 594 (x 2640) while the shore stays level
  (~689): a straight mesh edge at an angle, not a fog distance (level/symmetric) and not the z=-500 grid edge (parallel
  to the shore; shore 61 m north of the court at (2519, 27.5, -729), grid edge 229 m). Reading: the teal is the wave01
  shoreline strip mesh; the main water01 surface is pale everywhere -> 85c2h (water01 horizon fog off) is the test.
- (3) Grass: SV's own masks within 60 m of the court: main_grass01 1.2 %, level_grass01 0.5 % -> bare flats are SV's
  data; 04_01's 12 % main_grass02 is elsewhere on the tile. Cells key off the streaming area box (inference: player).
- (4) Court: D:/Games/Paldea/temp/vy/review/court-paint-sheet.png. vy29 box-downscaled vs SV: mean diff 1.6/0.4/0.4,
  96 % of texels within 4. Same lines, positions, colours; outer corners slightly rounded, small bumps at colour joins.

## Round J (user's triangles, 85c2s f15700)
- Cause: W4_ground_blend.sub_mesh pairs each triangle by the two layers with the largest SUMMED weight, then renormalises
  each vertex inside that pair; a corner whose own dominant layer is not in the pair draws the pair's colours (sand)
  while its neighbours draw it as grass -> whole sand triangles with straight hard edges. Model checked against the
  store (05_01 sub 8: same 13 parts, same triangle counts). Nearest to the court: 05_01 sub-mesh 8, triangles
  1162/1289/1416/2180/16786/17546/17673/17800/18182/18564, 15-18 m west of the court centre (x 2504-2518,
  z -733..-747), corners dominated by grass 00 + sand 31 + sand 49/50 (three different layers).
- Fix vy87-ground-pairfix (VY_ground_pairfix.py): pair = the corners' dominant layers; triangles with three different
  dominants split at the centroid. Counts on the 9 court tiles: hard triangles 2,753 -> 0; independent check
  (VY_ground_seamcount.py, vertex whose dominant layer's drawn weight jumps > 0.5 between its triangles) 5,815 -> 0.
  Materials identical to vy85 (29/29 rows). Twin vhn-85c2t = 85c2s with vy87 for vy85. Whole map: vy87-pairfix-b1..b6.
