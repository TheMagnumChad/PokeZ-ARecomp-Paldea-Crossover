# XT round 31 (static; no game launch; new files only, plus XT's own files)

## 1. Alolan Vulpix and Sandshrew, and the DLC wild layers
- **Request:** D:/Games/Paldea/temp/xt/request-port-alolan.md, addressed to W12.
  - It asks for slots 37-1, 38-1, 27-1 and 28-1. All four already have a W16 record; none has a model.
  - The spawn rows need devNo 37/27 with formNo 1.
  - It lists every form the DLC layers withhold:
    - Kitakami: 3.
    - Blueberry: 33 for lack of a model, plus 6 with `location_unresolved`.
- **Version check on the wild layers:**
  - `w5dk1w` passes on all 4 Kitakami lines.
  - `w5db2w` fails on Vulpix (37-1) and Sandshrew (27-1): 0 points each.
  - The town layers give the same result: dk4 passes, db4 fails on the same two.

## 2. Owned-copy town chain: no per-PC inputs
**`XT_town_owned.py`** uses the XW_house_owned pattern: the original builders run unchanged and only fixed paths are rebound. Its docstring lists each per-PC file and the step that produces it.

| Command | What it does |
|---|---|
| `inputs` | Writes the 5 input files. `compare` measured all 5 byte-identical to this PC's files. |
| `paldea PREFIX [WILD]` | Runs the town chain on xt-wild-paldea-04 (it used -02 before). |
| `dlc REGION PREFIX` | Reads W21's own `w5d-spawn-01` revision and applies the river rule. -01 is byte-identical to -02; the adapter run without the river rule matched dk2/db2 with 0 differing files. |
| `all PREFIX` | The slot job: each phase runs in its own process, then the version gate. Blueberry's check is report-only. |

Supporting changes:
- **New files:**
  - `XT_league_flood.py` replaces the temp-dir script.
  - `XT_spot_moves.json` makes the 17 spot moves authored data.
- **`XT_steps_overlay.json` (XT's own):**
  - New step `xt-town-inputs`.
  - `xt-town-paldea` and `xt-town-dlc` now run the adapter. Their `inputs_flagged` notes are gone.
  - `xt-world-merge` now builds xt-world-02 from the owned outputs.
- **Slot specs:**
  - `D:/Games/Paldea/temp/xt/slot/XT_town-owned-spec.json` (label xt-town-o). Run it after 04g.
  - `XT_world-02-spec.json`, a twin of world-01 on the owned outputs. Run it after xt-town-o. world-01 itself is unchanged.
- **Remaining dependencies on other owners:**
  - XU's ground indexes.
  - W12/W16 tables.
  - sn-fly.
  - The shared-build W12 store read by XT_town_variants.heights and XT_wild_groups.present (BH handoff).

## 3. Mossui river (`XT_city_spawns_dlc3.py` → xt-city-spawns-dk4/-dk4k2, db4/-db4k2)
- **Water level:** the median y of the region's W5D water-substance points. Kitakami's water substance is [21].
- **Rule:** a channel cell becomes water when its lowest collider surface is at or below the water level + 0.5 m. Walkable cells within 3 m of a water cell become water edge.
- **Guard:** a town only gets water if its water level is ≥ 1.5 m below the street median.

| Town | Water level | Water cells | Edge cells | Water-edge spot |
|---|---|---|---|---|
| Mossui | 103.5 m | 155 | 212 | 1 (Magikarp) |
| Kitakami Hall | 133.5 m | 27 | — | 1 |

- The Blueberry plaza and the Polar rest area were rejected correctly: their "water" points sit at street level.
- My first rule used the top surface. It found no water at Mossui and flooded the plaza, so I deleted that build (dk3/db3).
- **Maps:** `XT_city_maps8.py` → temp/xt/city5-k01/k02.png. The town tables city2-k0*/b0*.tsv now hold dk4/db4; the r29/r30 backups are kept.

## 4. Fixed encounters (`XT_fixed_check.py LAYER [OUT]`)
- **Source:** BJ/W13 `fixed-gifts-01` (Compass) holds 1,254 SV fixed_symbol placements.
  - 393 of them have status `spawner_candidate`. Those are the rows the HX merge adds as `spn_bj_`/`ect_bj_`.
  - The same `compass-world` feeds -04 (PW_compass_forms line 141).
- **Checks** (species, form, level, and position within 0.01 m):

| Layer | Rows correct | Notes |
|---|---|---|
| wrlv-03 | 393/393 | |
| xt-wild-paldea-02 | 390 | 3 rows parked 1000 m below |
| xt-city-spawns-06k2 | 390 | the same 3 |

- **The 3 parked rows:** Drizzile 817 L25 at (1562, -2750), Zoroark 571 L46 at (2053, -3188), Ditto 132 L15 at (4076, -2577).
  - XT_wild_towns' town rule parks every wild point inside a town footprint (inferred: these three fall inside footprints).
  - **Fix for the next revision:** exempt `spn_bj_` from the town rule. I did not apply it, because the queued 04g job runs that code.
- **Rerun once 04g has built:** `XT_fixed_check.py xt-wild-paldea-04`.
- High-level examples present: Lucario 445 L70, Braviary 628 L68, Magnezone 462 L67, Dragonite 149 L65, Gyarados 130 L65 and Garchomp. The full per-species list (147 species/forms) is in D:/Games/Paldea/temp/xt/fixed-check-wild02.json.

**Classes NOT in XT's layers:**

| Class | Count | Contents |
|---|---|---|
| `tera_binding_required` | 82 | The fixed/wandering Tera Pokémon: one each of about 80 species, e.g. Dragonair 148 L54, Umbreon 197 L60, Leafeon 470 L60 (source dev ids; full list in fixed-check-wild02.json `not_merged`). They need a Tera binding (owner: Tera work). |
| Gimmighoul chests | 25 rows | The gated `area*_coin_box_point_*` rows, `runtime_enabled` false. Placed at towers and ruins (inferred). |
| Gimmighoul coin points | 331 | 306 `roaming_coin` + the 25 `chest_coin` above (corrected round 32); za_species null |
| Treasures of Ruin | 4 | `semi_legend_994..997`, L80, gated by the stakes. Separate work. |
| `group_binding_required` | 106 | |
| `watch_behavior_required` | 61 | |
| `other_scene` | 338 | DLC, Area Zero, interiors |
| `placement_unresolved` | 244 | |
| `w12_slot_unresolved` | 30 | Paldean Tauros 128-1 ×15, Paldean Wooper 194-1, Deerling/Sawsbuck 585-3/586-3, Hisuian Arcanine/Zoroark/Braviary 59-1/571-1/628-1 and others. This is a W12 gap; it belongs in the port request. |

## 5. Audio reading guide
`D:/Games/Paldea/temp/xt/reading-audio.md` covers three proof levels:

| Level | What it proves | How it is shown |
|---|---|---|
| L1 | The bank was read | `romfs-reads.log` |
| L2 | An event was posted (a zone fired) | the `[wwise] post` lines |
| L3 | The sound played | the user listening |

- The guide gives the exact ids:
  - court bed `cbc2cbf4`;
  - SILENCE `07038011`;
  - music zones A01–A27, with the court at A01 = `cf48d485`;
  - the axis-test reading.
- The hash was checked against a known box id.
- No log proves playback: the trace hooks only the name hasher and PostEvent.
