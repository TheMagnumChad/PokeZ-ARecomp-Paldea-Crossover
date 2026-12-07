# W4Z · Area Zero as its own streamed area `p1_az0b`

Claude child of the lead, 2026-11-30. Static work only. No game, native job, compiler or lock was used, nothing was committed, no stage was written and no sealed stage was touched. Static modes refuse to start any child process. The two dry part builds ran in memory, and so did the material steps that need flatc, which belong to the slot job. Reports from game data are on private D:. [Census report](D:/Games/Paldea/pc-agent-20261114/private/w4z/W4Z_census.json) · [Code](W4Z_area_zero.py) · [Layer](W4Z_layer.py) · [Runner](W4Z_run.py)

SV keeps Area Zero in its own room root, `field/room/a_w23_field`, which is entered through the Zero Gate, the rim descent volumes and the station doors. The user allows a transition there. The room shares Paldea's world frame, so `p1_az0b XYZ = SV XYZ`. Colliders span x 1783–2963, z −3075 to −1997 and y −668 to 256. Every staged file comes from the player's own SV copy through `sv_source` (the census ran on the retained Violet 4.0.0 QA fixture).

## What SV has and where it goes

Area Zero has no heightfield. Its terrain is 67 `objects_un_a_w23ground01_NN` ground meshes plus crater-wall cliff chunks. W4Z keeps SV's own bands. SV loads `l` at 1870 units and `xl` at 3135, and either radius covers the whole crater, so those bands are resident in SV as well. `m` and `s` stream at SV's own radii.

| Z-A part | Content | Loading | Roots | Colliders |
|---|---|---|---:|---:|
| `azg` ground | 67 xl ground meshes, base05 instancer, waterfall | always | 69 | 3,220 |
| `azw` walls | l band: crater cliff chunks, observatory, antennas, rim oaks | always | 11 | 421 |
| `azs` stations | Research Stations 1–4 with doors, Zero Lab, machine (ObjectTemplates unwrapped) | always | 10 | 61 |
| `m01 m02 m11 m12 m22` | m band per 250-unit cell: cliffs, rocks, fences, crystal layouts | ±660 around the cell (SV m) | 43 | 1,714 |
| `s01 s02 s10 s11 s12 s21 s22` | s1–s9: rocks, grass, chives | ±220 around the cell (SV s) | 48 | 885 |
| `lds` | SV's `ModelLodSetting` + 2 `ModelCullingSetting` roots for the a_w23 ground, rock and plant models | always (`W4Z_LODSET=keep`) | 3 | 0 |

- **Totals.** 12 streamed cells plus 3 resident parts. The ground is 67 meshes. 147 models and 79 instance lists are used.
- **Colliders loaded at once.** At most **6,301** against the 18,000 limit, at (2050, −2700) with 10 cells loaded. That is 3,702 resident plus the cells. The census pack count equals the encoder output exactly. The dry builds gave azs 61, m12 586 and azg 3,220, with 0 refused faces and 0 decode failures.
- **Closure.** 1,768 files (237.6 MB) with animation companions on. 0 unresolved, so no texture is missing, and 0 paths clash with the Z-A catalogue.
- **Dropped roots.** Four sensor-override roots, two point-light roots, the navmesh root and the band SubScene links (the bands are linked by W4Z itself).
- **LOD.** SV has no CLOD proxies for Area Zero. Its distant look comes from the resident bands plus per-model `*_l2` switching by the `lds` rules, and W4Z ports exactly that. The W4L CombineLOD terrain proxy is not needed, because the ground is resident and fully detailed.

## Two pipeline corrections, applied only inside W4Z

1. **Instanced colliders were stacked at their root.** Each SV instancer root carries one `CollisionComponent` per instance. Each component holds its own SRT: translation, rotation in degrees and scale, relative to the root. `W4_city.static_roots` builds the chain from SceneObjects only. W4Z adds the component SRT, and treats an all-zero SRT block as identity (the waterfall collider has one).
   - **Proof:** all 2,795 instanced colliders were composed and compared with their `.trins` world matrices.
   - **W4-wide risk:** Paldea and DLC instancer colliders take the same W4 path. The W4 owner should check them, for example the cliff instancers in `ter_*_streaming_m`.
2. **Euler order is Ry·Rx·Rz, not Rz·Ry·Rx.** The same proof matches **2,795/2,795** instances exactly with `yxz` (max error 0.0). W4's `zyx` matches only 268 (max error 2.54).
   - W4Z installs `yxz` into `W4_collider_convert.srt_matrix` in its own processes. `W4Z_EULER=zyx` reproduces W4's behaviour.
   - This settles W4D's open residual on multi-axis rotations, such as the Kitakami `cliff_outside*` roots. m12 alone has 348 multi-axis placements.
3. **ObjectTemplates are rebuilt.** W4_city drops ObjectTemplate roots, which would lose all four stations and the Zero Lab. W4Z turns each into a SceneObject with the template pose, including the stations' 0.5 scale, and keeps its Model / Collision / Animation children. Door CollisionComponents without a `.trcol` are trigger shapes and are dropped. The interiors are not imported, so the doors are closed models.

## Materials and shaders

| SV label | Rows | Z-A status |
|---|---:|---|
| Standard, Shadow, Transparent | 77 / 78 / 5 | Z-A labels. Ship unchanged. |
| BGLayerDepthFade, DepthFade | 71 / 10 | Rendered in W4D frames. `W4D_fixes.render_fix` sets the depth fade to 0.02 (no dither). |
| BGLayer | 28 | The no-fade member of the same family (stations, doors, some ground). Verify in the run. |
| BGTransparent | 7 | Real ground pieces (`ground01_28/39/40/42/43/64/65`), not helper volumes. Verify. |
| Unlit | 25 | The crystals' inner rows. Unlit rendered at the Kitakami Crystal Pool. |
| **BGJewel** | **26** | **Substitute.** It is SV-only, with no Jewel family in Z-A (W9T). `W4Z_JEWEL=standard` (default) rebuilds each `crystal*_out` row on the Z-A Standard row of `objects_un_a_w23cliff_chunk01_01`, keeping the crystal's own BaseColor / Normal / Packed / Emission maps and same-named float params. `unlit` uses the crystal file's own Unlit row. `keep` is for a bisect only. |
| Water | 1 | The waterfall. W4V wmat via `render_fix`. Its collider stays solid. |
| Tree, Imposter, Decal | 3 each | SV oak rows, the same as the Paldea tile trees that rendered at Poco. |

## Sky and lighting hookup notes for W11

- **Sky.** The root uses the stock W4 sky donor (`W4_sky`, Lumiose `sky1`) centred on tile `04_05` over the crater. SV has no separate sky model in this room.
- **Lights.** The obj root has two point lights: `env/fel/fel_a_w23_field_3_point/…trlgt` and `env/fel/fel_a_w23_d03_pointlight/…trlgt`, both on LightApplier roots. W4Z drops them. W11 should map them, or the crater uses the Z-A day light.
- **Atmosphere.** `effect/field_effect/a_w23_field_effect` holds 105 particle roots and 2 `event_area_effect` templates. These are mist and particles, waterfall spray, rainbows, two clouds and two area fog volumes (`event_area_area#_fog`). None is ported. The fog volumes are the main look difference from SV.
- **Zones and sound.** `a_w23_field_area_col` holds four `general_room_area_collision` depth zones (`a_w23_d01..d04_col`) for zone, music and weather changes. `a_w23_field_sound` has 80 emitters. Neither is ported.
- **Spawns, for W16.** `a_w23_fixed_placement_symbol` has 163 `ai_ap_a_w23_#` placement points.

## Warp records (CE writes the gate side)

The full records are in [W4Z_warp_records.json](W4Z_warp_records.json). The stage also writes them into the overlay manifest.

| Record | From | To |
|---|---|---|
| `zero-gate-descent` | CE `p1_cezg` stub, trigger `event_pos_warp_to_atlantis` (a_w23_i02 local 0.1953, 0.5, −30.65252) | **`p1_az0b`** landing **(2207.94, 9.212, −2890.41)**, yaw 0.50265. This is SV `map_change_field_to_atlantis` (y 8.21), with ground found at 8.212 on `ground01_15`. |
| `rim-descent-0..2` | `p1_wrld` descent volumes at (2652, 115, −2561), (2265, 115, −2451), (2001, 115, −2337), story-gated | the same landing |
| `area-zero-return` | `p1_az0b` volume `map_change_atlantis_to_field` (2389.15, 86.78, −2525.73) | `p1_wrld` Zero Gate exterior (`resident_event` point of the same name) |
| research stations, Zero Lab | the 4 doors and `event_map_change_a_w23_i21` (2264.42, −624.93, −2387.36) | rooms a_w23_i11–i14 and i21, not imported yet |

- **What CE changes.** Retarget the `area-zero-descent` pair from `p1_ceaz [0, 0, −4]` to `p1_az0b`. The GluePlugin area goes `t1_i015 → p1_az0b` and the counterpart `mj_t1_i015 → w4z_az_land01`.
- **The counterpart door.** CE adds it at the landing pose with `add_leaf` on the `p1_az0b` root (`world/ik_scene/field/area/p1_az0b_/p1_az0b.trscn`).
- **Story landing.** `scene_point_common_1050` (2211.5, 8.70, −2884.5) is 7 units away and is the story cutscene's arrival.
- **Registry default.** The registry row's start position is the landing.

## Checks run (static)

- **`--self-test`** (synthetic): collider SRT table and all-zero case, `.trins` parse, Euler orders with degrees, cells, vertical ray, names.
- **`--check`** (in-memory census). Passes with no problems. It covers:
  - the Euler proof;
  - the closure;
  - the Z-A overlap check;
  - the block box: m01 centre (2125, −2625), half 785 = 125 + 660;
  - a 3-root settings scene;
  - both starts supported by colliders, with nothing above them for 60 units.
- **`--dry-part azs|m12|azg`** passed (in memory). azg took 61 s with about 0.86 GB peak. The slot children are capped at 4 GB.
- **Not run statically:** the flatc material steps (`render_fix`, `jewel_fix`). They run only in the slot job.
- **`BF_spec_lint.py`** returns OK on all three specs.

## Lead run order (hidden, muted, private save copy, ordinary lock)

1. **[W4Z_w4z-az-st01-spec.json](W4Z_w4z-az-st01-spec.json).** Heavy static slot job, 3600 s. It writes `STAGING/p1_az0b`, about 240 MB of overlay plus scenes and colliders. It runs one watched child per part (15) and is resumable: if the slot ends, rerun the same spec. The job refuses to touch a foreign stage at that id.
2. **[W4Z_w4z-az-land-a01-spec.json](W4Z_w4z-az-land-a01-spec.json).** Arrive at the Zero Gate landing, wait for dawn, 8 × 45° yaw, then a walk. 15 captures, stop 12800, 1800 s.
3. **[W4Z_w4z-az-deep-a01-spec.json](W4Z_w4z-az-deep-a01-spec.json).** Crater floor in front of the Zero Lab door at y −632.36, with the crystal cavern, waterfall pool, machine and lab. Same pattern.

Both runs use `W4Z_run.py`: the stock QA runner plus the W4Z layer. The layer mounts only `p1_az0b`, hard-links the sealed non-scene assets (BU a03 method) and copies scenes, registry, travel tables and saves.

**Pass criteria.**
- Field control on textured crater ground.
- Walls, stations, the Zero Lab and the crystals render with materials.
- Crystals are neither invisible nor black.
- No stripes on BGLayer rock.
- The player stands on rocks rather than inside them, which checks the collider SRT and Euler fixes.
- The m/s cells are read before the walk reaches them.
- No stall.

**Bisects.** Delete `STAGING/p1_az0b/parts/<key>/rows.json` for the affected parts, then rerun st01. Finished parts are reused and only the blocks and root are rewritten.
- `W4Z_LODSET=drop`: SV LOD rules off. Only the root changes.
- `W4Z_JEWEL=unlit|keep`: the m cells with crystals.
- `W4Z_EULER=zyx`: W4's order, all parts.
- `--col swap`: place collision mode.

## Open points

- **Room import.** Research-station interiors, the Zero Lab, the Underdepths (`a_w23_d10/d11`, ten drop volumes) and the Zero Gate rooms `a_w23_i01/i02` need the room importer. CE's placeholders stand in until then.
- **Not ported:** SV's point lights, fog/particle areas, depth zones, sound and item balls.
- **Story gating:** the `lock/unlock_zerolab` object groups are W7 flags.
- **Native-only questions.** Whether Z-A honours SV's `ModelLodSetting` regexes (`lds`), how BGLayer and BGTransparent ground looks, and how the BGJewel→Standard crystals look. All three are decided by the runs.
- **Waterfall collision.** The collider is solid, as in W4D's water handling for non-`water|sea` names.

## LR lead queue (2026-12-01)

- Use `W4Z_w4z-az-st02-spec.json` via `claude_lead_slot.py` / `lead_slot_runner.py` (32 GiB D: growth). The fresh slot label still targets the expected `p1_az0b` stage. The spec exports `W4T_IDX=keep` for the W4X explicit-i32 fix. W4Z stages its own resource closure and does not invoke the W4T mesh writer, so the flag does not reserialize W4Z meshes.
- The shared W4 mount uses extended Windows paths for staged file destinations. BF checks actual mount lengths once the manifest exists. Research station exteriors are part of W4Z. Interior routes stay separate. KN's recursive DU SubScene importer covered `a_w23_i11-i14` and found zero additional SubScenes there. GC, land and deep use the outdoor layer.
- Stage lint passed. GC, land and deep lint each stop at the missing Area Zero overlay manifest. After st02 exits successfully, rerun lint in the order recorded in `D:/Games/Paldea/temp/lr-ready.txt`. A failed stage can leave a manifest, so require a successful exit before running followers.
