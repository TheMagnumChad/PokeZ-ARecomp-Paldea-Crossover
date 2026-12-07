# CC · Paldea terrain seams and horizon

The existing W4V composition now puts the full-detail streaming bounds and both distant ground meshes on the authored SV tile footprints. The sealed `p1_wrld` is the input. The lead stages and runs the complete visual stack as `p1_wrlv`. [Layer generator](W4L_seams.py) · [W4V composition](W4V_layers.py)

## Source footprint and ocean

The 100 tile roots in the Violet 4.0.0 fixture cover X 0–5000 and Z −5500–−500. The ten `*_00` seabed tiles occupy Z −5500–−5000 and touch row `*_09`. The north ocean starts outside Z −500. The generator checks that the authored 500-unit squares have no overlaps or holes, then uses their centres for both terrain streaming boxes. The inner block retains the sealed full-detail load/unload half extents of 600/640. The W4V water splitter uses the same footprint and puts its complement in the resident ocean. The read-only water split returned 2,529 triangles for the complement and 72, 101 and 70 for sample seabed tiles `00_00`, `05_00` and `09_00`. The CC staging spec uses resident water rendering so the surface remains present through both terrain switches. Water collision still follows the tile windows. [Water layer](W4V_water.py)

## Terrain and silhouettes

SV keeps its terrain entities resident and resolves ground detail within its terrain renderer. Its exterior streaming scenes supply the following load/unload radii. The three object bands beyond full detail contain the cliff and town proxies. The decoded Violet fixture has 241 clod models across 78 families, comprising 97 near and 144 far. The per-object SV CombineLOD records include their own switch thresholds, such as 680/620 for a cliff and 320/300 for a city proxy.

| SV band | Load / unload | Authored content |
|---|---:|---|
| s | 220 / 275 | Small plants and town detail |
| m | 660 / 715 | Cliff instances, fences and place details |
| l | 1870 / 1925 | Landmarks and near clods |
| xl | 3135 / 3190 | Far cliff and town clods |
| xxl | 6110 / 6165 | The most distant authored silhouettes |

The Z-A stage uses full detail, near proxies with a 64-cell minimum, and far proxies with a 32-cell minimum. A tile gets up to 128 cells per side when its measured interior error warrants more detail. The near tier uses the source l band. The far ground is retained through the Z-A donor's 12000 draw distance to cover the whole exterior. CLOD proxies use the authored l, xl or xxl band ranges and the matching near/far asset groups, with coverage fallback from SV's stand-in names. Unstaged towns and Mesagoza each have their own near/far proxy scene. A town with a full-detail block switches through that block. Z-A's nested box groups approximate SV's radial and per-object switches. The precise native SV ground subdivision and fade curve remain unresolved. [SV streaming evidence](W4_streaming.md) · [Silhouette projection](W4V_clod.py)

The two terrain proxies copy every full-detail edge vertex in world space. A triangulated strip connects that profile to each coarser interior. A shared resident wall spans the raw height step between adjoining tiles and splits the triangles wherever the edge profiles cross. The open perimeter uses a 12-unit skirt. The wall uses one tile's existing terrain material and supplies visual coverage. Existing walkable surfaces and collision come from the underlying stages. The wall can be visible where authored cliff models leave a gap, so the west coast remains the main in-game check.

| Shared edge | Maximum raw step |
|---|---:|
| 00_03 / 01_03 | 241.962 |
| 00_03 / 00_04 | 241.962 |
| 04_04 / 05_04 | 99.092 |
| 05_03 / 05_04 | 98.573 |
| 07_08 / 08_08 | 92.103 |
| 06_05 / 06_06 | 17.975 |

The checker reads the sealed full-detail render buffers and SceneObject translations, then compares both generated tiers at each edge. It verifies the generated wall area against the integrated gap and checks the serialized model buffers through the existing geometry reader. Across all 180 shared edges, the largest remaining calculated opening is 0.000061 units. The worst 99th-percentile interior deviation is 13.901 units at the 128-cell cap, so visual comparison remains necessary inside tiles. The per-edge report and per-tile density metrics are on private D:. [Seam report](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CC/CC_seam_check.json)

## Composition and staging

The Paldea path always inserts the current `lod` layer into a W4V composition. It binds the layer to the sealed input manifest, verifies the geometry hashes, and requires all 300 original CombineLOD geometry rows to be replaced. The outer block links the near block, which links the original full-detail scene. The checker follows the composed root to all 100 outer blocks and their inner aliases, verifies both world-space footprints and the resident seam scene, then compares every layer row with the mounted manifest. Donor bounds, streaming bands and the base identity are resolved through the existing local Scarlet-or-Violet pipeline. The fixture checks exercised Violet. [Composition verification](W4L_seams.py)

The isolated D: fixture composed `lod,detail` and verified all 803 LOD-layer files across 100 tiles. The fixture window peaks at 16,854 colliders against the existing 18,000 limit. The full-stack stage will report its own window after adding water. All five BF QA controls passed with their overlay lookup pointed at the isolated composition. [Composition receipt](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CC/CC_compose_check_v2.json)

Run these in order in the lead's shared slot.

1. [CC staging spec](CC_seams_stage_spec.json) builds `lod,water,clod,detail,wmat` and verifies `p1_wrlv`. It selects the retained Violet QA fixture and resident water. The normal builder can also use a prepared owned copy and same-source base via the existing resolver.
2. [CC native horizon spec](CC_horizon_spec.json) checks the exact composed layer before running five separate hidden, muted legs with private copies of the supplied save. The four edge legs pan and walk near the west coast, crater, east cliff and inland ridge. The fifth pans around a high start and walks. The sum is 18 captures and the largest stop is 12500. [Native controls](CC_horizon_plan.json)

Review the captures for sky through terrain, a row-shaped water cutoff, planar cliff faces and missing silhouettes. Check the read traces for world-space LOD on both sides of each transition. The route uses grounded starts and ordinary movement, so wall crossings depend on the original terrain and camera direction. Camera occlusion, native nested group timing and sustained frame pacing remain game checks.

Both slot specs passed `BF_spec_lint.py`. The five canonical QA controls depend on the lead's composed manifest. During the first static pass, the existing W4V clod check and water split invoked the toolkit's FlatBuffer compiler indirectly. Subsequent composition fixtures ran with child process creation disabled. No game, shared lock, commit or canonical overlay staging was started by CC.
