# XJ: player-house hang (WO item 19) is already solved; no bisect specs written (2026-12-03, static)

**The WO entry is stale.** Its basis ("full house with NPC table hangs (JN); SV Mom model hangs (NS)") predates the fixes recorded in JN_house_hang.md (NQ/NR/NT, line 397 says so too). ROADMAP.md row 44 ("Player's house", next = lc-ek5-bs5) is stale as well.

## What was found and verified in game (all in JN_house_hang.md)
| Hang | Cause | Fix | Native proof |
|---|---|---|---|
| Full NPC table (bs1..mz-momdn) | Mom's placement `createScenePath` = outdoor holder `t1_place_npc_object`; stock interior spawners use `./` | NR: `EK5_stage.create_scene_path` (interiors `./`) | nq-ek5-dot, nr-ek5-bed load; Mom spawns and talks |
| SV Mom / any W24 pack (ns-ek5-bed, bis-mom, bis-nemo) | W24 graph closure missed `<stem>_base_motion_detector.trmdd` | NT: W24_convert3 REV 04 (`chars3g-*`) | nt-ek5-mom, py-ek5-mom, og-ek5-mom load; SV Mom model + SV text + "Mom" label |

## The three new leads, checked against the house files
1. Effect locators: they are `ik_pokemon/.../locators/*_eff.trskl`, a Pokemon-only mechanism. The house mod (`shared-build/store/ek5@c87b927395`) has no Pokemon (ik_chara: Mom 4113, Nemona 4003, Clavell 4009 only). Not applicable; the stall was already explained by the trmdd.
2. Shared internal texture names: `VY_name_scan.py` over the whole shared ek5 store (543 names, 557 files, every .bntx readable) reports **0 collisions** (report `D:/Games/Paldea/temp/xj-namescan.txt` is empty of names). Not a house fault.
3. Spring/controller hangs: NS already ran `W24_springcheck` on Mom's pack (0 bad), and the swap bisect (spr/mot/mdl) pinned the graph part; REV 04 fixed it. Nothing new.

## What is still unverified (the real remaining house work)
- **Door walk-out.** The shared ek5 store still has the t1-harness door pair. The p1_wrlv Cabo Poco door (OY `private/oy-poco-door-01`, spec `oy-ek5-poco`) and Nemona outside (PK) were never run, and those specs use the old runner, not the shared build (they have no `overlay()`, and the p1_wrlv world is not a shared mod). A shared-build door test therefore needs the OY merged registry promoted first; that overlaps the "EK5 opening spec" helper (excluded from WO), so I did not duplicate it.
- Remaining house gaps are cosmetic, not hangs (NU): Mom bubble/label were fixed by PY; overexposure and the SV camera are separate items.

## If the full house ever hangs again on the shared build (conditional ladder, not specs)
Split in halves with `test-overlay` replacing files with the stock copy, 2 runs first: (1) `ek5` minus the three W24 packs' graph `.tracn` fallbacks -> if it loads, the pack/trmdd class; (2) placement/transform/asset tables = stock -> if it loads, the table-row class (compare `createScenePath` of every house row first: this is a static check and costs nothing). Run `FO_refcheck` on any new pack before either.
