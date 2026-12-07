# WJ: Paldea map art in SV's tile layout (2026-12-04; progress D:/Games/Paldea/temp/progress-WJ-map.txt)
- Old art: D:/Games/Paldea/temp/wa/pins/paldea_small.png. WA_map_pins3 names it ("ymap_ter_small tiles, 13x13 -> paldea_small.png"); no script in .pc-work writes it, so its authoring command was not found. It is only read by WA_map_pins3/4/5/7/9 (mock-ups and pin fitting) and XG's audit scripts.
- SV's tile roles (from the player's own tile dump):
  - two-digit II_JJ (10x10, 300 px): the terrain core.
  - three-digit III_JJJ: 44 tiles forming the square ring with I or J in {1, 12}. They are a vignette that fades the sea to navy (26,48,80). Their index space is the core's plus 2: the ring surrounds core indices 2..11.
  - 000_000: the 1x1 navy fill beyond the ring.
  - The old art pasted ring tiles at the core's own indices, which is the 8 navy blocks. Its top bar is plain canvas.
  - Probe: temp/wj/map/probe-ring.png / probe-core.png. Edge fit: offset +2 gives the best median edge difference. The ring is smooth sea, so the image settles it, not the edge statistic.
  - SV's map layout files were not decoded. The tile placement is SV's naming and the tiles' own content, not a layout table.
- New `WJ_map_compose.py` builds:
  - `paldea_small_v2.png`: 3600 px, ring 1..12 + core; every core tile is verbatim.
  - `paldea_far_v1.png`: SV ymap_panorama_00^q, 900 px RGBA, unchanged pixels. SV draws it with alpha over a background.
  - Light 1-2 px lines at the core's outer edge and between core rows 0/1 are baked into SV's own core tiles. They are kept.
- `WJ_map_navy_check.py` reimplements XG's 64 px check (XG's script was not found):

  | Art | Flagged cells |
  |---|---|
  | old | 864 (XG reported 877) |
  | v2 | 18 (the four outer corners of SV's vignette ring, where SV's fade ends in flat navy) |
  | far (RGB view) | 0 |
  | in-game paldea.bc1 | 0 |

- In-game atlas: TC map-atlas-01 host/map/paldea.bc1 (the one xg-map-pal-view-a01 mounts) is the 10x10 core only. It has none of these faults (decoded: temp/wj/map/ingame-paldea-bc1.png). The faulty art is WA's mock-up canvas.
- Pin transform changes for v2:
  - Old (3900 art): x = 3000u, y = 900 + 3000v.
  - v2 (3600 art): x = 300 + 3000u, y = 300 + 3000v. Normalized: art_uv = (0.08333 + 0.83333u, 0.08333 + 0.83333v).
  - Far art (fitted, island IoU 0.92, about ±5 px): x = 48.2 + 802.5u, y = 128.2 + 802.5v.
- To use the new art:
  - Mock-ups/page: a twin of WA_map_pins9 that reads paldea_small_v2.png with the v2 transform. WA_map_pins9 itself was not edited.
  - xg-map-pal-view-a01: no twin needed (bc1 unaffected).
  - If the ring should also show in game: a TC twin (map-atlas-02 from v2) needs a host rebuild with the new Paldea role hash, then a twin of xg-map-pal-view-a01.
