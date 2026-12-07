# Task O — Violet place and terrain catalogue

The static catalogue is staged under `D:/Games/Paldea/pc-agent-20261114/private/chatgpt/O/tile_catalogue_01.json`. It contains three verified coordinates, 137 terrain-family IDs, and 317 decoded objective rows across three regions. The objective schemas contain string references, icon mode, and flags. They have no coordinates and are distinct from the fly/warp placement table. Unresolved positions and tiles are null in the catalogue.

| Opening route | Field tile | Evidence |
| --- | --- | --- |
| Cabo Poco estate | Open | Closed estate road inspection verifies file delivery without a verified landmark or avatar tile. |
| Poco Path Lighthouse | `05_01` | Stationary original Violet landing. Suitable as the first terrain import anchor. |
| Pokémon Center east of Los Platos | `04_02` | Stationary original Violet South Road starting position. The center anchor leaves the Los Platos town and sign coordinates open. |
| Mesagoza South Pokémon Center approach | `04_02` | Stationary original outdoor arrival. City proper and the Academy entrance still need exact world anchors. |

The Paldea grid uses X columns `00` through `09` and negative-Z rows `00` through `09`. Tile `XX_YY` starts at `x=500×XX` and `z=-500×YY`, with indices increasing rightward and into negative Z. `floor(x/500)` and `floor(-z/500)` resolve shared edges deterministically. Kitakami's `10–13` and Blueberry's `20–23` catalogue families are corroborated by DLC-specific foliage paths. Their placement coordinate origins still need verification. The five `99_*` IDs have no assigned region. A catalogue prefix establishes an asset family. The private output records which families have a named terrain root.

The bounded original Violet read closed with 150 Paldea, 85 Kitakami, and 82 Blueberry objective rows. A prior exact match attempt found zero joins between the reviewed Lighthouse label and the 150 Paldea objective rows. The English point-name label and the hovered objective therefore need separate placement identities. A direct named-area/marker probe is staged for Claude in `O_world_place_source_spec.json`. The automatic approval review declined that second shared-runner attempt under the one-attempt exception.

Next for Claude is the exact marker/area pair read and a point-to-landing join, validated against the three closed anchors. Complete Fly point, Gym, Titan and Team Star placement remains open. Task P can consume the two verified Fly anchors with unresolved gates held explicitly. The map UI asset suffixes do not serve as terrain or region coordinates.

## W4 streaming town codes

All twelve codes join the exact Compass Paldea place record and its English map label. The same three logical source paths resolve in the original Violet archive directory. Their original Violet payloads were unavailable in the retained cache. Ten of the Compass label anchors fall within 32 horizontal units of the corresponding W4 object centre and within its staged tiles.

| Streaming code | English map name | Map-label tile |
| --- | --- | --- |
| `town_c01` | Mesagoza | `04_03` |
| `town_c02` | Cascarrafa | `02_05` |
| `town_c03` | Levincia | `08_05` |
| `town_t01` | Cabo Poco | `04_01` |
| `town_t02` | Los Platos | `04_02` |
| `town_t03` | Cortondo | `02_03` |
| `town_t04` | Artazon | `07_03` |
| `town_t05` | Porto Marinada | `00_06` |
| `town_t06` | Medali | `04_06` |
| `town_t07` | Zapapico | `06_05` |
| `town_t08` | Montenevera | `05_08` |
| `town_t09` | Alfornada | `01_02` |

Use the separate `p1_mesa` reference for Mesagoza geometry. The batch town centre for that code includes an origin outlier, while the label anchor falls inside the larger city bounds. Levincia has a verified map label and tile and still lacks a positioned W4 town scene. The map-label anchors are useful for importer selection. Fly landing and unlock validation remain in P. Exact coordinates, source digests, order and W4 differences are in private `chatgpt/O/town_code_labels_01.json`.
