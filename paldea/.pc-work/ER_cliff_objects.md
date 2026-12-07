# ER · SV cliff and rock placements

The authored static check compared all 100 Paldea tiles and both 16-tile DLC grids. It counted model references under scene roots using W4T2’s ground/cliff-grass selection, excluding fade_outside helper meshes. It matched model stems and root payload bytes with multiplicity within each donor tile, including the DLC regional far scene. The counts measure scene content, not runtime visibility or collision.

| Region | SV placements | Staged placements | Missing |
|---|---:|---:|---:|
| Paldea | 1,063 | 1,063 | 0 |
| Kitakami | 512 | 512 | 0 |
| Blueberry | 382 | 382 | 0 |

W4_streamed_world supplies the base terrain. LEAD_w4all-st01 includes detail, w4t and w4c. Detail imports the small, medium and large static scene bands. W4C supplies the two larger bands. W4T’s _cliff part supplies replacement depth-fade materials. The DLC base stages already distribute objects between local tile parts and a region-wide far part. Counting only the local parts understates coverage. The broader W4T2 filter also matched six unstaged Paldea fade helpers (four tunnels, one mountain and one cave). Adding a placement layer would duplicate visible geometry.

ER_cliff_objects.py --check writes tile counts under D:/Games/Paldea/pc-agent-20261114/private/claude2/ER-census.json. The ten largest donor tiles were Kitakami 11_02 (59), Kitakami 12_01 (58), Blueberry 21_02 (55), Kitakami 11_01 (45), Kitakami 12_02 (44), Blueberry 21_00 (44), Blueberry 21_03 (44), Kitakami 13_02 (38), Kitakami 10_02 (37) and Blueberry 20_02 (37).

The private ER fixture hard-links W4T2’s base and includes 102 placements across tiles 05_01, 04_01, 05_02 and 04_02. The two additional tiles contribute 30 and 29 respectively. The fixture uses W4T2’s material closure. ER_poco.py and er-poco-cliffs-a01-spec.json drive a single sustained forward input from the Poco viewpoint with 16 captures through frame 15,600. This is a player traversal. An airborne camera path was not established.

Model collision remains subject to the EL crash isolation. W4C_MODEL_COL=none disables model collision, and all enables the selected bands. The combined Paldea spec selects m,l,xl,xxl and omits small-band collision. The visual fixture does not establish walk blocking. No native gameplay was run.
