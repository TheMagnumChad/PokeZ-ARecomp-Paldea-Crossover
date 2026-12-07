# CH Pokémon Center services

The static layer reads the player's SV scene placements and shop data. QA may explicitly select the retained Violet 4.0.0 fixture. Generated tables, scenes and receipts belong under `D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CH`.

## Placement census

A first pass over 4,083 reachable SV scene members found 37 service-bearing scenes. The matched families include Paldea staff pairs, the Mossui Town nurse and Terarium recovery machines. The census uses the placement transforms to distinguish separate sites within the same scene.

The Violet fixture contains 34 nurse and clerk pairs, one Mossui nurse and 11 Terarium machines. The nearest pair to the W4 opening is Los Platos. The stock Mart source is `shop00` → `shop_00_lineup`.

| Scene destination | Sites | Service actors |
| --- | ---: | ---: |
| Streamed Paldea `p1_wrld` | 31 | 62 |
| Mesagoza `p1_msc1` | 3 | 6 |
| Kitakami `p1_dlc1` | 1 | 1 |
| Terarium `p1_dlc2` | 11 | 11 |
| Compass Area Zero `p1_zero` | 1 | 1 |

Position rows retain the SV scene path, parent, original coordinates, world yaw, talk anchors and Z-A coordinates. X and Z follow W4/W4D's field-space coordinates. W4's `ground_point(source_y=...)` uses the imported heightmap, and W4D uses the corresponding DLC tile lookup. The 0.25-unit tolerance preserves authored service decks. Z-A recovery attendants stand beside the machine interaction anchors. The Area Zero position uses the authored XYZ until its W4 area is staged.

## Compass 2.1.1.1

The supplied Violet Standalone archive changes the base Mart from 25 to 43 entries. It adds 18 Tera Shards gated by `FEVT_TAKARA_CHANGE_TUTORIAL_CLEAR`, each priced at 600. Net, Dive, Repeat, Timer, Luxury and Dusk Ball badge minima change to 3, 3, 1, 6, 3 and 3. Compass also drops the SV Potion price from 200 to 100. CH applies the price to the new W19 shard item rows. The shared Z-A Potion item still uses its native price.

The identical Compass `world_npc_0` and `world_npc_1` replacements add one Area Zero recovery machine. The taxi-associated object signatures are identical in the compared stock and Compass `world_npc` scenes. Compass's extra DLC1 map destination is an invisible story objective. An independent taxi caller placement remains unidentified.

## Native layer

The layer appends placement records using stock Z-A service actors. Each spawner keeps the W6C stock glue type `c9a177e998aa44e4873c43e9ab57ba9e`. Scene leaves include current W4D aliases `p1_dk1b` and `p1_db2b` and the Mesagoza alias `p1_mc02`. A scoped branch of Z-A's Pokémon Center event calls its native party recovery or purchase flow. Regular Lumiose arguments enter the original bytecode path.

The Mart uses the W19 crosswalk and exact Z-A stock item symbols for medicines outside its scope. The ordinary Poké Doll has no compatible native item or flee behavior and is listed as withheld. The native layer contains 24 stock or 42 Compass SKUs. Imported shard text and icons depend on W19 presentation assets.

The gated layer counts the eight registered W7 gym-clear flags and applies the Compass tutorial flag to shards. The fallback exposes the full mapped lineup. Story progression must publish those flags for a live gated run. Stock and Compass stages each carry a byte-counted SHA-256 inventory. Stage aliases contain separate actor IDs and reuse the same source positions.

The placement table and global talk table are shared with W6C/W6T. Compose their appended rows before mounting the features together. CH's replay mounts CH, the matching W7/W19 inputs and the W4 world.

## Static fixtures

The generated fixtures are private on D:.

| Stage | Source positions | Actors including aliases | Native stock |
| --- | ---: | ---: | ---: |
| `stock-02-gated` | 80 | 98 | 24 |
| `compass-02-gated` | 81 | 99 | 42 |
| `compass-02-open` | 81 | 99 | 42 |

`CH_services.py stage` uses the launcher-selected game pair and requires the matching `--w19` stage. The Mart tables use the applied `sv_source.compass()` layer on Violet when available. Use `--stock` for the unmodified tables or `--compass` to require the applied layer. The retained Violet fixture also accepts `--compass <zip>` for its separate scene overlay. The gated stage uses the DD W7 revision by default or a compatible table supplied with `--flags`. `--always-open` selects the diagnostic full-stock mode. [DD progression gates](DD_progress_flags.md)

`CH_fixture.py` checks all three retained fixtures, staging hashes, the stock spawner GUIDs and pose joins, all 256 badge combinations against a controlled event interpreter, the Mart stock and prices, and the authenticated save-copy transform.

## Lead verification

Run [CH Los Platos](CH_ch-los-platos-01-spec.json) after `w6c-npc-proof-01` visibly shows the four new NPCs in streamed Paldea. It pins the Compass gated fixture, mounts W4's read-only assets by hard link, patches only the QA root copies, and starts the lead party member at 152/304 HP in the authenticated private save copy. The scripted save after nurse interaction supports a 304/304 HP readback. Review the captured frames for both NPCs, recovery in Paldea and the zero-badge Mart menu. Native placement, input timing and service behavior await this run.
