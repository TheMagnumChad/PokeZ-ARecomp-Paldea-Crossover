# XT round 30: version rule, create/release split, registry input, install steps, Mossui river (static)

"Inferred" marks conclusions not yet checked in a run. Nothing here is queued, nothing was edited in place, and nothing claims to work in game.

## 1. No version-specific spawns
`XT_version_check.py LAYER...` counts the spawn points of each exclusive line in a layer. It exits 1 on any zero.
- **Exclusive lines checked:**
  - Paldea: the lead's 14 lines.
  - Kitakami: Gligar, Cramorant, Aipom, Morpeko.
  - Blueberry: Cranidos, Alolan Vulpix, Alolan Sandshrew, Shieldon.
  - Measured: plain SV has exclusives in all three regions; Compass makes every row both-version.
- **Results:**
  - **xt-wild-paldea-02:** all 14 lines spawn. Fewest: Passimian 1,219 and Deino 1,330. Most: Misdreavus 9,429. -06k2 gives the same counts.
  - **xt-city-spawns-dk2:** all 4 Kitakami lines spawn, 1,167 to 2,647 points.
  - **xt-city-spawns-db2:** fails on Alolan Vulpix 37-1 and Alolan Sandshrew 27-1. W5D withholds both because the port has no W12 model for them; that is a W12 task.
- **Defect found and fixed.** db1 placed Kanto Vulpix in Blueberry towns: the v3 form rule fell back to form 0.
  - Fixed in `XT_city_spawns_dlc2.py`: a species now passes only through a form the region actually has.
  - New layers: `xt-city-spawns-dk2`/`-db2` and their 80 m versions `-dk2k2`/`-db2k2`.
  - The r29 tables are kept as `city2-*-r29.tsv`.
- **Gate on the full build.** `XT_wild04_gated.py run` runs the -04 rebuild, then the check.
  - Twin slot spec: `D:/Games/Paldea/temp/xt/slot/XT_wild-04g-spec.json`. **Swap it for the queued XT_wild-04 spec.**

## 2. Create/release split (unapplied, default off)
- **Patch:** `XT_wild_split.patch` adds `.pc-work/XT_wild_split.c`. Self-check `XT_wild_split_check.py` passes; its constants match `W5R_slot53_gate.c`.
- **How it works:**
  - The data capsule is the release radius: 80 m, from `-06k2`.
  - The hook wraps slot 22 of the spawner component. While the player is more than C m from the spawner's centre, it hides the outer flag (+0x2c8) and the pending-create bit (+0x348 bit 0) for that one call, then restores them.
  - If an outer-trigger callback ran for that spawner meanwhile, the callback's value stands.
  - The release path is untouched.
  - Stock 50 m capsules are unaffected for any C of 51 m or more.
- **Switch:** `LARECOMP_W5R_CREATE_RANGE=on` (60 m) or `=C` (10..200 m). It refuses to install alongside `LARECOMP_W5R_GATE_TRACE`.
- **Expected effect (inferred):** about 46 Pokémon created at once on Poco Path (60 m figure), versus 76 with the capsule alone. Pokémon persist to 80 m.
  - To get the 33 mean of the 50 m figure, run C = 50.
- **Label:** ride the next MH host after mh-81 (za-mh-82). Include it after XT_wild_cap.c; module key `wild-split`.
- **Proof spec idea:** the 97xd2 route on `-06k2` with `LARECOMP_W5R_CREATE_RANGE=60` plus the 40 cap.
  - Pass: no wild create while the player is more than 60 m from that spawner (`[wsplit] tally` deferred > 0), the approach captures show Pokémon, and nothing despawns before 80 m.
- **Packaging one-liner:** "XT_wild_split.patch: new unit (default off, env LARECOMP_W5R_CREATE_RANGE); include after XT_wild_cap.c in runtime/main.c, call wspl_install(), module key wild-split, add env to the VH allowlist; check: XT_wild_split_check.py."

## 3. Registry input for the Compass helper
- Answer: `D:/Games/Paldea/temp/vt/xt-registry-input.md`. File lists: `D:/Games/Paldea/temp/xt/r30-layer-files.json`.
- Five row-keyed tables: encount `id`, spawner `id`, transform `Name`, field_wild_zone `zoneID`, wild_zone `zoneId`. All need merger rules.
- The Paldea area-root scene `p1_wrlv` needs a link-merge rule.
- **Combined build:** `XT_merge_world.py`, slot spec `D:/Games/Paldea/temp/xt/slot/XT_world-01-spec.json`. Dry run: 0 conflicts.

## 4. Install steps
- `.pc-work/XT_steps_overlay.json`, in XW's format, with 9 steps:

  | Step | Note |
  |---|---|
  | wild set1 | two tiles only |
  | wild full | with the gate |
  | towns Paldea | |
  | towns DLC | |
  | world merge | |
  | audio stage 2 | |
  | music bank | |
  | audio compositions | reference only |
  | maps | reference only |

- **Flagged inputs:** the Paldea town chain still starts from `xt-wild-paldea-02` and reads per-PC derived files in `temp/` (pools, za-city-spawns, town-water, action-points, r29 league/move tables). They need generating steps before a player install. The DLC towns read W5D revision `-02`, while W21 builds `-01`.
- **Two-tile wild build:** `XT_wild_tiles.py` restricts the chain to tiles 04_01/05_01 (1,153 of 62,133 points). Source and point load measured 3.6 s; the whole build is estimated at about 2.5 min (inferred).
  - Real figure from slot spec `D:/Games/Paldea/temp/xt/slot/XT_wild-set1-spec.json`, which prints "built in N s".

## 5. Mossui's brown band: it is the river
- The band runs x 1126..1240, z -581..-473.
- Its colliders are steep banks (normal y 0.46-0.7) and lower surfaces at 103-107 m, under the 110 m street and bridge level.
- SV's own points within 20 m of it are biome 9 (river) with substance 21. Substance 21 is Kitakami's water substance in W5D's plan (`water_substances [21]`), at y 103-104.
- So the band is the river channel and its banks, not a cliff.
- **Next:** stamp water for DLC cells whose ground lies at the river level (about 104 m, from those points). Mossui would then get water and water-edge spots.
