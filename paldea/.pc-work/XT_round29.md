# XT round 29: water and location rules, spots on the navmesh, despawn radius, DLC towns, League clip, dusk (static)

"Inferred" marks conclusions not yet checked in a run. Nothing here is queued, and nothing claims to work in game.

## 1. Three requests
- **WJ (water, named locations).** `XT_ao_rules.py` wraps AO without editing it.
  - Water = substances 3/6/9, and only in lake/river biomes 8/9. Named-location rows are joined by containment.
  - Gained 11 species: Barboach, Whiscash, Basculin, Dondozo, Dratini, Dragonair, Surskit, Toedscool, Toedscruel, Larvitar, Bagon. None lost.
  - Rebuild to `xt-wild-paldea-04` as a slot job: `D:/Games/Paldea/temp/xt/slot/XT_wild-04-spec.json`.
  - Answer: `D:/Games/Paldea/temp/wj/xt-answer-water-spawns.md`.
- **XA (spots off the navmesh).** `XT_move_spots.py` moves 17 spots and builds `xt-city-spawns-05n`.
  - Tables: `city3-*.tsv`. Answer: `D:/Games/Paldea/temp/xa/xt-answer-spawn-misses.md`.
- **VT (Compass).** Answer: `D:/Games/Paldea/temp/vt/xt-answer-compass-spawns.md`.

## 2. Despawn radius
- **Mechanism.** One capsule does both jobs: entering it creates the Pokémon, and leaving it releases the Pokémon.
  - It has no separate release field, so create and release can't be split in data.
  - Hysteresis (create at 60 m, release at 80 m) needs a host hook on the outer callback. That is design only.
- **Layer.** `xt-city-spawns-06k2` sets radius 80 (Compass despawn) on all spawners. It is built from -06b. Path estimate 244.
- **Spec.** `vhn-97xd2`, a twin of 97xd1 with the same route and pass rule. Lint OK, preflight PASS (on a mh-75 copy), refcheck 0 missing.
- **Spawners active at once on Poco Path** (195 samples; `r29-active-spawners-poco.json`):

  | Radius | Mean | Max |
  |---|---|---|
  | 50 m | 33 | 92 |
  | 80 m | 76 | 159 |
  | 100 m | 110 | 199 |

## 3. Kitakami and Blueberry towns (built)
`XT_city_spawns_dlc.py kitakami|blueberry` runs the v3 core on the DLC ground index (XU_ground_regions).
- **Footprints:** SV's area polygons.
- **Source:** the W5D world layers, converted with short names by an adapter.
- **Output:** each layer replaces its W5D world layer in a DLC stack. Merge with Paldea through `AO_merge_tables`; the namespaces `spn_ck_`/`spn_cb_` and `ect_ck_`/`ect_cb_` don't collide with Paldea's.
- **Layers:**
  - `xt-city-spawns-dk1`: Mossui Town 10 spots, Kitakami Hall 9 spots; 18 species.
  - `xt-city-spawns-db1`: Central Plaza 8 spots, plus the six rest areas with 1-2 spots each; 20 species.
  - `-dk1k2` / `-db1k2`: the same layers with radius 80.
  - Every spot snaps to walkable collider. Path estimate 244.
- **Caveats (inferred):**
  - The DLC indexes have no sea plane, so water is only cells with no surface. No water spots were found.
  - Mossui's brown "cliff" band on the map needs a look; it may be the river embankment.
  - Blueberry pools use a 300 m ring.
  - The name of b05 is inferred.

## 4. League clip
- Footprint = a flood fill over the walkable ground index from the plaza, kept to open sky only, inside the bounds x 1890..2060, z -2180..-2010.
- Result: `xt-city-spawns-06b` with 7 spots.
- Map to review: `D:/Games/Paldea/temp/xt/city4-w03.png`.
- All 22 maps: `city4-<code>.png`, from `XT_city_maps7.py`.

## 5. Day/night
- **93se** isn't superseded in content (same `xt-daynight-03|sv`), but its snapshot (9746a72cee) is stale.
- **93ne** tests the `sv-night` variant, which no current stack uses. Night is covered by 101zn/104zn. 93ne is superseded (inferred).
- **Dusk spec:** `vhn-93sx`, a twin of 93se on the 104zd stack (snap-84f11e411e) without the zoo layers.
  - Seed xt-dusk-1735-01, two Downs to the court, 93se's 18 captures.
  - Lint OK, preflight PASS.

## Re-point
Specs that mount -06 or -06k should move to -06b or -06k2. 97xd1 is the -06k proof; 97xd2 is the -06k2 one.
