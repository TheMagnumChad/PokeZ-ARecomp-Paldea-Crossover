# JR: navmesh and AI-influence-map (imap) links in every imported Paldea area

Static work only. No game, compiler, host build or commit. Follows [JN_house_hang.md](JN_house_hang.md). Scanner: `JR_navscan.py` (scene-closure walker over the local Z-A image plus the staged layers) with raw per-root results in `JR_navscan.json`.

## Method
- Stock reference: all 95 non-battle scene rows in `field_scene_area_array` (Z-A 2.0.2), each walked through every sub-scene it links. A link counts only when it sits in the **parsed** scene tree (SubScene objects, the deps vector, component payloads). Orphan strings in unreachable buffer bytes are ignored. The first pass counted them and wrongly showed 36 areas as linked: W4 town/area roots keep the donor's dead strings (see AL_town_stall, FP_fixes).
- Imported: every `p1_*` area root under any staged layer on D: (127 areas, **147 distinct root files**), each walked through its sub-scenes against the same stage, then any stage, then stock.
- Cross-check: every `p1_*` root actually mounted in `unified-za-qa` runs (about 1,000 runs).

## What stock does
| Stock area kind | Navmesh link | Imap link |
|---|---|---|
| Rooms (`t1_i001`, `t1_i001_2..6`, `t1_i003..i015`, `t3_2` etc.) | `<area>/sub_scene/<room>_resident_` holds one `trinity_NavmeshComponent` -> `field/navmesh/navmesh/<room>_navmesh.trnm` | `<room>_imap_` holds one `trinity_GluePlugin` -> `ai_influence/<room>_00_00.imap` |
| Field `t1` | `t1_resident_` (navmesh + `common_resident` link + 16 overview light appliers) | `t1_imap_`: 4 grid tiles `t1_00_00..01_01.imap` |
| Field `t2`, `t3` | `t2/t3_resident_`: navmesh only | 2 tiles (t2), 1 tile (t3) |
| `t4_0x`, `t5` | 6 navmeshes per area (`*_dim_wild_01..04`, `*_dim_battle_01/02`), one resident each | matching `ai_influence1/*.imap` |
| `t1_battle1..5` | navmesh only | none |

There is **one navmesh per area, not per streaming block**. Stock field blocks carry no navigation component, so p1_wrlv blocks need nothing beyond one area-level resident + imap pair. About 11 stock rows (`t1_ev001`, `t1_i004`, `t1_i007b..e`, `t1_i013`, `t1_i014`, `t1_net_battle4`) resolve no links at all, so "every stock root has them" holds for about 90% of rows, not all.

## Imported areas
Every imported root has **no navmesh and no imap link**. There are no exceptions among the 147 staged roots. The only mounted exceptions are early test roots: `p1_acad` in `academy-own-scene-01` (28 deps, links `t1_i001_resident`/`t1_i001_imap`) and `p1_poco` in `poco-stock-field-bootstrap-01` (links `t1_resident`/`t1_imap`). Later runs dropped them. Nothing generated, staged or composed in the project adds a navmesh link. A grep of `.pc-work` for `resident_`, `imap_`, `.trnm` and `NavmeshComponent` finds only JN's test.

| Area | Has navmesh | Has imap | Fix |
|---|---|---|---|
| p1_wrlv (Paldea world + W4Town towns incl. Cortondo; 143 SubScene links, no components) | no | no | Load test: add stock `t1_i001` resident + imap (`jr-ct-nv`). Real: one generated navmesh + imap tile set for the Paldea field (see Generation) |
| p1_wrld (W4 monolith, 80,360 objects, and the 5 tile variants) | no | no | Same as p1_wrlv. W6C_build Fix 11 notes "imported p1_wrld has no Pokemon navigation data" |
| p1_0501, p1_poco, p1_b008, p1_ba08, p1_bf08, p1_bh08, p1_bk08, p1_bn08, p1_st08, p1_zt08 | no | no | Stock link for load tests; generated field navmesh for Pokemon AI |
| Towns p1_tt01..tt09, p1_tc01..tc03 | no | no | Same (they sit inside the field) |
| Mesagoza p1_msa1, msa2, msb1, msc1, mesa, mc02, reg1, s1a1 | no | no | msc1 + the DY rooms need a stock-pair link at most; msa/msb terrain as field |
| Violet Gym/arena areas p1_vga1, vgb1..vge1 | no | no | stock pair or none |
| p1_acad | no (current) | no | Loads as is (260+ runs). Test-only stock pair |
| Pokemon Centers p1_ce02..ce05, Zero Gate stubs p1_ceaz, p1_cezg | no | no | Stock `t1_i001` pair (rooms). Load unaffected so far |
| Gym interiors p1_dg01..dg08 | no | no | Stock `t1_i001` pair; gyms loaded and ran battles without it |
| Mesagoza rooms p1_dm00..dm39, p1_dmed, p1_dyhs, p1_dys1..dys6, p1_dl02, p1_dl11, p1_drm1 | no | no | Stock `t1_i001` pair |
| DLC rooms p1_eb* (ebbt, ebc1/2/f/l, ebd1..3, eben, ebsh), p1_ed10, ed11, p1_ei11..ei23 | no | no | Stock `t1_i001` pair |
| EK p1_ekhm (house), p1_ekdr | no | no | Stock pair (jn-ek5-nv) is still the only nav-link test for rooms |
| p1_home | no | no | Not a field (1 object). None |
| DLC areas p1_dlc1, dlc2, p1_db2v | no | no | Field-type: generated navmesh; stock pair for loading |
| p1_db2b, p1_dk1b, p1_dk1v, p1_az0b, p1_zero | not staged (roots are composed at run time; their staging folders are gone) | no | W4D/W4Z/DR/DN generators add no resident/imap link (grep), so same as above |

## The missing links are not what stalls a load
Direct evidence from the retained runs:
1. `p1_wrlv` loads and renders at the gym point (fk-gym, fk-sand, fk-hill, fk-poco reached `PLACENAME_p1_wrlv`) with no navmesh and no imap. The stalled Cortondo plaza is the same area and the same root file shape.
2. `p1_acad` (about 260 mounted runs), `p1_poco` (about 290), `p1_wrld`, gym rooms `p1_dg01..08` and the DY/EB/DL rooms all load without them.
3. New: `jn-ek5-sh` (p1_ekhm shell only, same missing links) loads. `jn-ek5-tr` shows 1,174 opens, zero misses, no file activity after f3180.
So the missing navmesh/imap is **at most a precondition for something the full house or town adds** (an NPC or Pokemon spawner that asks for a path). It is not the cause by itself. Treat `jn-ek5-nv` and `jr-ct-nv` as the check of that residual idea, not as the likely fix.

### Re-ranked suspects for p1_ekhm (jn-ek5-sh loads; the full version adds)
1. The NPC container sub-scene and the `t1_place_npc_object` placement/spawner tables (Mom spawns through placement). A spawner that waits on an actor job that never completes would stall with no file request, which is what the trace shows. If a navmesh matters it matters here.
2. The ek5 `t1` scenes (modified stock t1 sub-scenes, all dropped by sh).
3. The event/trigger layer: `event_ik.blua`, talk, `trigger_map_t2`, trainer-battle tables (dropped in sh).
4. `ce_doors` (door sub-scene).
5. Props and animations: jh-ek5-a already removed animations, TVs and the imported light and still stalled, so they are the least likely sole cause. jn-ek5-pr covers them.
Next bisect, if jn-ek5-pr/nv do not decide it: shell + NPC container only; shell + the ek5 tables only; shell + doors only. Each is a one-mode addition to `JN_house_run.py` (no new infrastructure).

## Cortondo
Cortondo is not its own area. It is the p1_wrlv exterior at the plaza (1421.18, 110.48, -1840.37). The mounted fk-ct root is 143 `SubScene` links and one `SceneObject`: 100 `p1_bkNN` tiles, 9+9 `nbt` town bands (s/m), 3+3 `nbc` city bands, `nbt04x`, `nbc*` l band, `p1_nc01r` resident collision (109 CollisionComponents), seams, water and 17 combined-LOD scenes. NPC holders, doors and props live inside the town bands, not in the root.
Specs (labels fresh, `BF_spec_lint --deep` OK, `MH17_run --check` passed for all three; all run `fk-ct-fo1r`'s save, input, plaza start and stop 12000 on za-mh-17 with `LARECOMP_FO_OPEN_TRACE=2`, via `JR_ct_run.py`, which wraps `W4Town_towns.mount` and edits only the mounted root, unlinking before writing):

| Spec | `JR_CT` | Root edit | Reading |
|---|---|---|---|
| `jr-ct-nv` | nav | +2 links (stock `t1_i001` resident + imap), 143 -> 145 | The requested stock-link fix. Loads = navigation links matter after all. Stalls = they do not |
| `jr-ct-sh` | shell | drop all 26 town band links (`nbt/nbc`), 143 -> 117 | Shell vs full pair (like jn-ek5-sh). Loads = the stall is in a town band scene (NPC holders, doors, props, town collision). Stalls = base tiles/LOD/resident collision at the plaza |
| `jr-ct-t3` | t3 | drop only `p1_nbt03s/m` (Cortondo), 143 -> 141 | Run only if sh loads. Loads = Cortondo's own band is the cause; stalls = another town band |

Run order for a short loop: sh, then nv, then t3. Control runs: `fk-ct-fo1r` (not yet run) and the FU bisect (`fu-a..e`, layers; not yet run). `JR_ct_run.py <plan> --dry-check` passes for all modes (plans in `D:/Games/Paldea/temp/jr/`, list in `D:/Games/Paldea/temp/jr-ready.txt`).

## Reuse stock navmesh/imap, or generate?
- **Stock reuse works as a link test only.** `t1_i001_resident` / `t1_i001_imap` are one-object sub-scenes (488 and 520 bytes) and are clean to link. `t2/t3_resident` are equally clean. `t1_resident` is not: it also links `common_resident` and 16 overview light appliers, so avoid it. A reused navmesh has the wrong geometry, so nothing can path on it. A mismatch makes Pokemon/NPC pathing fail but should not crash a loader.
- **Generated navmesh is needed for real behaviour** (wandering NPCs and Pokemon, followers, wild AI) in the field, and for rooms with walking NPCs. Static placed NPCs and the player do not need one: gyms and the academy ran without.
- **Generator in the project: none.** Nothing writes a `.trnm` or `.imap`.
- **SV data:** SV ships navmeshes only for terrain, not for rooms: `field_graphic/terrain_global/ti_world/ter_navmesh.trnm` (70.8 MB decoded), `..._a_w23.trnm` (Area Zero, 5.7 MB), `ti_world_dlc_1/ter_navmesh_dlc_1.trnm` (17.4 MB) and two DLC2 files. There are 145 SV `.imap` files in the pack list (not examined).
- **Format check (read from the local images):**
  - Z-A `t1_i001_navmesh.trnm` is 18.9 KB: a 6-entry prefix, then a Havok tagfile (`TAG0`, **SDK 2022.2.0**) with an external `TypeCompendium` (`TCM0`), class `hkaiNavMesh` with faces, edges and clearance cache.
  - SV `ter_navmesh_a_w23.trnm` is a raw Havok tagfile (`TAG0`, **SDK 2021.1.0**) with class `hkaiNavMesh` (8 occurrences) and `hkaiDirectedGraphExplicitCost`, and no type-compendium prefix.
  So both are `hkaiNavMesh`, but a different Havok SDK and framing. A direct copy will not load. A conversion is plausible (parse SV's 2021.1 faces/edges/vertices, write them with Z-A's compendium and type layout), but I did not verify the field layouts match between versions, or that SV terrain coordinates agree with the imported world's. SV's navmesh would also be 70 MB for the open world, so streaming sections would need checking. The `.imap` format was not examined.
- **Plan:** (1) run `jr-ct-nv`/`jn-ek5-nv` to learn whether links change anything; (2) if they do, ship the stock-pair link in the DU/W4 generators for rooms and a field pair for p1_wrlv/p1_wrld; (3) only then take on an SV->Z-A `hkaiNavMesh` conversion for field AI. Rooms have no SV source and would need a flat generated mesh from the room collision floor.
