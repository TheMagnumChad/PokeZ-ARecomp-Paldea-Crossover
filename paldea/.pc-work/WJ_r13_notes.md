# WJ round 13 (2026-12-04, static; progress D:/Games/Paldea/temp/progress-WJ13.txt)

## 1. Missing spawns → request to XT: `D:/Games/Paldea/temp/wj/xt-request-water-spawns.md`
25 Paldea-dex species have Compass wild rows but no encounter row in XT's two layers:
- **Barboach, Whiscash, Basculin (all forms):** underwater-only rows in lake/river biomes 8/9. AO's `point_medium` treats a point as water only if its substance is in `{1,4,7,14,15}` or its biome is 10/22, so none of Compass's 10,869 lake/river points is water.
  - Substance 9 (most sea points, 94 lake and 291 river points) is the likely water code.
  - Fix in AO: measure Paldea's water substances as W5D did for the DLC, then rebuild W5/XT.
- **20 Area Zero species:** rows with `a_w23_*` named locations, withheld by AO; Area Zero's points are in `encount_data_atlantis`, which AO doesn't read. Haxorus, Volcarona, Coalossal, Hatterene, Dudunsparce, Farigiraf and the 16 paradoxes; the six non-paradoxes evolve from Paldea spawns.
- **Toedscruel:** named sub-area `subarea_area18forest`, withheld; reachable by evolving Toedscool.
- **Rabsca:** levels 50-65 against biome-4 points that are all level 26-30; reachable by evolving Rellor.

## 2. Flag registration: `WJ_dex_flags.py build|check` → `private/wj-dex-flags-01` (unapplied)
- The W7 system table has only 90 spare rows, so the 142 reward flags go into the cv-sidecar instead.
- The union sidecar is route-02's 423 aliases plus the 142 = 565 of 1,024. It ships with its `cvs_defines.h`, which patches the cv-sidecar source.
- Check: no name equals any of the 4,164 names in the W7 system table (MH15 + OV rows) and its event-flag and system-work tables; no FNV collision.
- It replaces route-02's sidecar in the cv-sidecar merge, the same way XR's replaced tm-01's.

## 3. Gift/trade rows → port (`D:/Games/Paldea/temp/wj/gift-trade-port.tsv`)
- Fixed encounters are live: BJ's carriers were merged by HX into W5's world, which XT re-binds.
- Gifts (13) and trades (33) are BJ data handed to W7 only: give-Pokémon operands and a trade adapter, neither built yet.
- 12 species have no route except a gift or trade: Yanma, Snubbull, Magby, Turtwig, Chimchar, Piplup, Munchlax, Blitzle, Duraludon, Koraidon, Miraidon, Poltchageist.
- **Real counts not obtainable today:**

| Dex | Not obtainable | Of which |
|---|---|---|
| Paldea | 23 | The 21 from round 12, plus Koraidon and Miraidon |
| Kitakami | 78 | Adds Yanma, Yanmega, Poltchageist, Sinistcha, Munchlax, Snorlax |
| Blueberry | 100 | Adds Magby line, Blitzle line, Snubbull line, Duraludon line, the three Sinnoh starter lines |

## 4. Treasures of Ruin and the paradox 16: work items (sizes S/M/L)

| Item | What | Owner | Size |
|---|---|---|---|
| Area Zero world | Run W4Z `w4z-az-st02` (staged design, no overlay manifest yet); then rooms (Zero Lab, Underdepths, gates) via the room importer | W4Z / lead slot | L |
| Area Zero spawns | AO/XT read `encount_data_atlantis` and join the `a_w23_*` named locations, then rebuild the wild layer: the 16 paradoxes + 4 named species | XT (AO) | M |
| Area Zero gating | `lock/unlock_zerolab` object groups as W7 flags; paradoxes appear after the story unlock | W7 | S |
| Ruinous stakes | 8 stake flag names from BJ, and the stake objects as pickups (XR's ball recipe: object, press-A point, set flag) | BJ data → XR-style layer | M |
| Shrine doors | Four shrine actors and coordinates (BJ); door open = all stakes of that colour; interiors need the room importer | BJ / W7 / room importer | M |
| Ruinous battles | Four static encounters (BJ scripted battle definitions, model dev joins) as W7 event-battle steps; catch registers in the dex | W7 | M |
| Koraidon / Miraidon | Story gift (BJ operand) through W7 `give_pokemon` | W7 | S |

## 5. Jacq: `WJ_jacq_layer.py build|check` → `private/wj-jacq-bio-01` (unmounted)
- **Model:** the tr0140 pack is W24 `chars3g-full-02`'s full pack with XN's `xn-chars-all-03` files over it. XN's set alone lacks 17 of the textures its material names (all albedo/AO/lym).
- **Refcheck** (`VY_refcheck_stack.py` against vhn-90h5): 38 targets, **0 missing**.
- **`rows.json`:**
  - one placement row: biology room `a_sch_room03`, room-local (6.05, 0.16, −10.72), rotation y 1.5708;
  - two talk rows, `DONE_REACHED` on && `DONE_GOT` off → command 25 give, command 8 set `DONE_GOT`: Paldea Shiny Charm 632, and Kitakami Glimmering Charm (W19 staged id 2719).
- **Open:** the EH room's port area id and the merge adapter that writes the NPC placement and talk tables.

## 6. Proof spec: `.pc-work/WJ_wj-dex-07-spec.json` (lint OK; `WJ_run check`: "Build mh-80 first")
- Host `host_job` mh-80, plus `build_run` to be set by the MH editor. Seed `wj-dex-seen-01`: post-game, and 161 Paldea-dex species are stock Z-A species, so well over 10 caught.
- It opens the Pokédex title page.
- Pass:
  - the mh-gate line reports 2 switches;
  - `[wj-dex-milestones] installed 1`;
  - `[wj-dex-milestones] set CROSSOVER_DEX_RWD_PAL_010_REACHED caught N readback 1`.
- The readback needs the wj-dex-flags-01 sidecar in that host.
- The milestone module now logs each set: hook `3941c6a5…`. Same files as told to VX; only the hash changed.
- `WJ_run.py` gained a `wj_milestones` plan key and a gate count across all switches.
