# Task P — Paldea Travel Spots row plans

The private file `D:/Games/Paldea/pc-agent-20261114/private/chatgpt/P/travel_rows_01.json` contains two withheld row plans. Both carry exact original Violet landing coordinates and their signed receipt, two distinct authored key pairs, and the inherited native row layout. The other Paldea Fly locations remain unresolved in Task O. The 65 W7 `FSYS_YMAP_FLY_*` names are retained as an unjoined inventory. Numbering alone cannot assign an unlock to a point.

| Source Fly landing | Field tile | Native validation still needed |
| --- | --- | --- |
| Poco Path Lighthouse | `05_01` | The signed landing lies outside the published small `p1_poco` fixture. The full `p1_0501` tile is staged, pending a native load, safe ground height and exact flag. |
| Mesagoza South | `04_02` | The staged `p1_s1a1` strip has only column `05` tiles. A scene containing the actual `04_02` landing and its exact flag are required. |

The verified private Poco path appends one jump point to 83 original rows. It clones the detail from original Gare row 6. Rewrite detail string slot `0` for the jump key, string slot `1` for the admitted area ID, and inline little-endian float32 XYZ slot `2` for the grounded native position. Preserve the other original fields for this control, including heading until a new heading is qualified. Its matching map-building append preserves 195 originals and clones stock row 4. Replace its place strings at slots `2` and `4`, and jump string at slot `9`. Add a unique localized place name and author the marker style and position before release. The earlier fixture inherits Gare's map marker styling and placement.

The generator checks the signed source coordinates against their terrain tile and records their float packing. It leaves destination area, grounded native position, localized row, marker and unlock null until their exact values are verified. The rows remain inactive. The successful native Poco arrival and its Continue demonstrate the destination layout for that earlier landing. They do not transfer to either proposed Fly point. The next step is a source placement/flag join and one native dry ground/area check under Claude's window.
