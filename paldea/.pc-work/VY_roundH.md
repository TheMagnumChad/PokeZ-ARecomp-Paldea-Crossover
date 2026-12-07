# VY round H (2026-12-04)
- vy85-ground-store-tile (VY_ground_store_tile.py): vy54's merge on the STORE ground (90h5's), court ring 03..05 x 01..03,
  draws per tile 74-226 -> 20-50. Spec twins: 85c2s (85c2a -vy54 -vy56 +vy85), 85c2sc (+vy29-court), 85c2sg (+vy59).
  All tiles = slot job: VY_ground_store_tile.py OUT 00_00,...  (~30 s per tile).
- 3-layer triangles: VY_ground_seams.py 04_02: store 16,531 seams / 2,727 3-layer vertices, vy49 (vy32) 6,363 / 1,702.
  The soft store ground has MORE, so 3-layer corners are not the triangle cause; no split layer built.
- Grass: store W4V grass for 04_01 = ~245k tufts in 36 cells (SV census 240k: main_grass02 cov 12 %, f9 64, 30-41 m).
  Present at SV density in every spec, but not drawn on the flats in 85c2a or 90h5 (only SV's placed grass sets at the
  cliff foot show). vy33's LOD restore is not it (90h5 lacks vy33, same bare flats). Candidates: the 8x8 cells'
  ConditionalStreamingGroups (box + 40) do not load under the scripted teaser camera; vy59 (16x16 cells) tests that.
- Cliff moss: all 438 cliff mesh files byte-equal SV; materials equal except the accepted depth fade -> SV's own data.
- Court paint: SV's court_alb is 1024^2 over 24 x 20 m (2.3 cm/texel); fix = existing vy29-court (4096 redraw) in 85c2sc.
