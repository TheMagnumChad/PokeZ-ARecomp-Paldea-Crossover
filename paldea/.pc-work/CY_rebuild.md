# CY · W6T transform-registered stages

- Claimed CY after the lead reported that native `w6c-npc-proof-03` confirmed the spawner registration requirement.
- Static work under Claude’s test window. New private D: stages and fresh held specs only.
- Confirmed the existing stock Paldea base is `w6t-03-t1`. Built `w6t-c02-t1` with 209 converted trainers. The remaining builds use the same W6T generator and the registered W6C-04 base.
- Wrote seven new `-t1` replay/control pairs from the held inputs. Each keeps its original route, save seed, scripted input and captures, explicitly selects the profile and doubles mode, and hard-links sealed world assets. The CM specs keep their W4D world prerequisites.
- All seven specs passed BF lint. W6T passed 15 unit tests in each doubles mode. The sealed W6C-04 and proof-03 stages each reproduced byte-for-byte under `--check`.
- All three Paldea dry checks resolved two travel tables and patched both Paldea root copies in memory. All four CM dry checks resolved their travel tables and reported the fixed W4D roots are still pending.
- Compared every registered manifest to its prior stage. The transform table is the sole added ROMFS member. All prior member hashes, trainer records, and conversion counts match. Every registered manifest records the sealed W6C-04 manifest hash.
- All seven W6T stages passed `--check` and `W6C_spawner_test.py`. The latter verified every converted spawner plus the five W6C spawners against the nine Driver transform groups, including the placement, appearance and scene-pose checks.

## Private stages

| Folder | Profile | Converted trainers |
|---|---|---:|
| `w6t-03-t1` | Stock Paldea, existing registered base | 250 |
| `w6t-c02-t1` | Compass Paldea | 209 |
| `w6t-dlc-02-t1` | Stock Paldea and DLC | 282 |
| `w6t-dlc-c02-t1` | Compass Paldea and DLC | 231 |
| `w6t-c-ds01-t1` | Compass Paldea, doubles as singles | 210 |
| `w6t-dlc-ds01-t1` | Stock Paldea and DLC, doubles as singles | 327 |
| `w6t-dlc-c-ds01-t1` | Compass Paldea and DLC, doubles as singles | 283 |

## Lead run order

Run the stock trio first. The Compass trio and doubles replay depend on the stock trio passing. The four CM replays depend on the sealed W4D worlds from `unified-za-w4d-k1b-st01` and `unified-za-w4d-b2b-st01` for their respective regions.

1. [Stock Paldea trio](W6T_w6t-trio-a02-t1-spec.json)
2. [Compass Paldea trio](W6T_w6t-compass-trio-a01-t1-spec.json)
3. [Stock Mossui](CM_cm-k1b-mossui-s01-t1-spec.json)
4. [Compass Mossui](CM_cm-k1b-mossui-c01-t1-spec.json)
5. [Stock Terarium plaza](CM_cm-b2b-plaza-s01-t1-spec.json)
6. [Compass Terarium plaza](CM_cm-b2b-plaza-c01-t1-spec.json)
7. [Compass Paldea doubles-as-singles](W6D_w6t-compass-double-ds01-t1-spec.json)
