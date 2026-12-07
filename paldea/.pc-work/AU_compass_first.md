# W13 first Compass overlays

Stage **Blueberry mission rewards** and **League Club Room board costs**. These are the two data-only features in Task E. Task M has a complete typed projection for both, and the stock and donor keys match one for one. Each can ship as a separate policy overlay for the same BP service. [Task E](E_compass_matrix.md) · [Task M](M_compass_tables.md) · [W13 roadmap](../ROADMAP.md)

The other candidates need a resolved gameplay binding. AD supplies EventBattle plans and an observation route. Compass trainer placement, gates, and terminal outcomes still need attribution. Fixed encounters need placement, scenario, and respawn bindings. Gifts and trades need typed acquisition rows and source triggers. AO projects ordinary Violet wilds, and the Compass town-point join still needs verification. P/U stage travel destinations, while Task E leaves the Compass taxi callers unidentified. [AD](AD_opening_battles.md) · [AO](AO_build_spawns.py) · [P/U](P_travel_rows_v2.md)

## Files and verification

The private root is `D:/Games/Paldea/pc-agent-20261114/private/w13`. Each feature has `AU_policy.json` and `AU_overlay_manifest.json`. The payload keeps the full typed stock projection in stock order. Overrides contain only changed fields and store the expected stock value beside the Compass value. The original stock bytes were read from Violet 4.0.0 with the sealed one-pack reader. The Compass archive and the two members were authenticated and the typed donor rows matched Task M exactly.

| Overlay | Stock rows | Overrides | Exact source byte comparison |
| --- | ---: | --- | --- |
| `blueberry-mission-rewards` | 64 | 64 keyed `(id, category, type)` rows. All 64 rewards increase. Reroll costs change on 40 rows (29 lower, 11 higher). Weights change on 11. | 2,848 bytes each, 494 differing same-offset bytes in 403 ranges. |
| `league-club-board-costs` | 27 | 10 keyed `name_label` rows with lower `buy_bp`. Seventeen have no override. | 3,532 stock and 3,560 Compass bytes, 2,983 differing same-offset bytes in 215 ranges, and a 28-byte Compass tail. |

Same-offset byte counts include layout differences. The keyed comparison found zero differences in the other typed fields of both tables. The manifest seals the source and payload hashes and records the byte counts. Run `python -B .pc-work/AU_compass_overlays.py --check` with the project Python to verify the four private files. [Stager](AU_compass_overlays.py)

## Consumer and merge

The Z-A host still needs the Blueberry mission and board flows, together with BP persistence and the appropriate W7 unlock state. Bind the manifests to that host's policy loader. Verify the payload size and digest, use the exact key tuple, and reject duplicate keys, missing stock rows, unknown override fields, or stock values that disagree with the authenticated baseline before admitting the feature. Preserve base row identity and order. Missions use the effective policy at selection, reroll, and completion, and board affordability, display, and debit all read the same effective price. The gameplay transaction owns the balance and persistence.

AO's merge tool accepts only the Z-A encounter, spawner, and transform tables. These BP payloads share no path or row key with those tables. Mount them independently through the BP loader. Passing either BP folder to AO by itself would find no shared spawn tables. [AO merge tool](AO_merge_tables.py)

The native checks are gated on a lead-selected host with the corresponding Blueberry flow and BP ledger. Stage first, then run the matching stock and Compass arms from independent private copies of the same eligible seed. [Mission check](AU_mission_native_spec.md) · [Board check](AU_board_native_spec.md)
