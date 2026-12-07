# BX · One Scarlet or Violet source for local staging

The launcher’s private configuration selects Z-A 2.0.2 with Mega Dimension and one SV copy at 4.0.0 with The Teal Mask and The Indigo Disk. `sv_source.py` calls the AY validator, normalizes the prepared SV RomFS directory to `romfs.bin`, and supplies the detected edition and A/B selector. Stage outputs derived from a configured copy use a private D: directory keyed by edition and source identity. Where a downstream stage checks a source receipt, it compares the full identity. [Resolver](sv_source.py) · [Launcher validation contract](AY_game_folders.md)

Set `AY_CONFIG` to the private launcher JSON and optionally `AY_LAUNCHER_ROOT` to the checkout before invoking the generators. Without these overrides, migrated legacy entry points use the launcher's saved selection when present. A missing or invalid explicitly configured pair fails validation. For historical QA, `BX_SV_FIXTURE=1` selects the retained Violet image and preserves the existing fixture locations. That image has no owned-copy identity. A blank local launcher config still allows the historical QA entry points to use the fixture. Both chooser settings remain required for launcher Play and build.

## Generator routing

| Workstream | Inputs and checks |
| --- | --- |
| W4 world and ground | Terrain, material, scene and place readers use the selected image. The configured city census searches shared and selected-edition scene names. AM/AQ regenerate regional data into source-keyed paths. W4 looks up logical members in the selected archive and seals source identity into the terrain and area receipts. |
| W5SV and AO | AO uses the selected regional members and filters wild rows by A/B before allocating pools. W5SV reads the selected spawn-time, outbreak and generation-range members. The Poco stage checks source identity across W4, AO and W5R before using the controls. |
| W6 trainers | J reflects the selected TrainerData schema and rows. AD joins the opening battle rows by trainer ID against the selected placements, script and invitation labels. The Compass projection stays available in the retained fixture. W6C requires the selected W7 flag stage for a configured build. |
| W9 bosses | Raid, Titan and trainer tables use the selected member owners and schemas. The Starmobile read requires the expected reflected root. Raid eligibility is applied before scoring or deduplication, and Quaking Earth selects the matching edition. Tera effects and boss output paths are source keyed. A configured raid site shortlist needs its own matching source identity. |
| W11 weather and lighting | BC uses the shared W4 source for the weather schedules, area colliders and light curves, and records the source identity in configured inputs. |
| W12 species and icons | The materializer and repair tools read exact members from the selected image. The porter, personal reader, form remap, spawn rules and AR icon layer use the corresponding private workspace. The port's behavior input must identify the same SV source. |
| W16 behavior | Extraction uses the selected SV archive. The generator reads the action enum from its BFBS, joins same-source W12 remap/custom rows when present and seals the selected identity in the overlay. |
| W17 Pokédex | The extractor reads the selected image. The same edition selects both entry and regional habitat banks. The Dex and habitat stages consume the selected W12 workspace and record the source. |
| W18 custom | Base folders and move-name data come from the selected image for configured builds. The custom reports and W12 target are source keyed. The supplied custom art remains an explicit local input. |
| W19 items and AY | BI/W19 use the shared launcher validation path for configured input. The existing launcher selection and reference manifests establish the edition, version and matching DLC entitlement. |

## Edition data choices

| Surface | Scarlet | Violet |
| --- | --- | --- |
| Wild eligibility | `versiontable.A`. Examples include Larvitar, Deino, Gligar and Cranidos. | `versiontable.B`. Examples include Bagon, Dreepy, Aipom and Shieldon. |
| Professor and Academy | Sada and AI Sada, Naranja name and orange presentation. | Turo and AI Turo, Uva name and purple presentation. |
| Uniforms | Naranja season/body material, localization and unlock/default rows. | Uva season/body material, localization and unlock/default rows. |
| Paradox and Area Zero | Past Paradox encounters and professor team. Koraidon partner and Koraidon finale. | Future Paradox encounters and professor team. Miraidon partner and Miraidon finale. |
| Quaking Earth Titan | Great Tusk, both phases and the corresponding story gate. | Iron Treads, both phases and the corresponding story gate. |
| Tera raids | Include `BOTH` and `TYPE_A` before selecting bosses. | Include `BOTH` and `TYPE_B` before selecting bosses. |
| Pokédex | A entry and habitat banks for all three regions. | B entry and habitat banks for all three regions. |

Both variants can be present in one archive. Resolve professor actors, dialogue and story calls, Academy materials and uniform award rules, and the Area Zero battle and ride chain against the selected edition. A species model's presence does not determine wild, gift or trade eligibility. The cached AZ audit lists the named tables, owner evidence and remaining Scarlet comparisons. [AZ audit](AZ_scarlet_audit.md)

## Static verification

| Check | Result |
| --- | --- |
| Shared resolver and AY | Two BX tests passed using synthetic direct Violet and nested Scarlet layouts, including mismatched edition and fixture rejection. All 15 launcher unit tests passed. |
| W4 | Terrain, collision, LOD, ground blend, area scene and stock scene writer self-tests passed. |
| W5 | AO fixture dry run found 72,239 points and projected 71,772, with 23 Paldea roster rows excluded for Violet. W5R read back 18 Poco carriers. W5SV v1–v3 passed, and reading rules through the selected-image reader returned the same tunables as the fixture. |
| W6 | F schema and event admission checks passed. Selected-image TrainerData and opening placement reads equalled the Violet fixture. W6C rebuilt all 23 files with an equal manifest. The legacy AD byte check stopped at its stale W12 remap pin. |
| W9 | FlatBuffer tests and the boss builder's round trips passed in memory. Paldea-set checks passed for 12 existing overlays. Five selected-image table reads and the Starmobile rows matched the cached Violet data. |
| W11 | BC static check passed with 16 source members and the three expected province volumes. |
| W12 and W16 | All 559 Violet spawn-condition records matched the retained output. AR verified 982 staged icon files. W16 verified 417 stock records and 1,375 overlay files. The selected-image action enum was readable. |
| W17, W18 and W19 | W17 verified 132 files and 667 regional species. The habitat rebuild matched all 24 payloads. Its retained receipt still points to an older base-overlay manifest. W18's donor catalogue and English move-name bank were checked in memory. W19 passed 11 synthetic tests and rebuilt 543 fixture mappings and 10 W20 TM joins in memory. |

The selected-image comparisons exercised the archive readers on the retained Violet image. The saved launcher config has blank game-folder settings, and the retained layouts lack the required DLC files at the validated paths. A fully configured end-to-end run, a Scarlet game-data run and native gameplay are pending. W12 and W18 conversion commands can invoke the toolkit's FlatBuffer compiler and remain lead jobs. No generated game data was written or included in this change.

## Compass layer (W13)

`compass(source=None, *, allow_partial=False)` returns the validated Compass 2.1.1.1 layer for the selected copy. It reads the private stage that `W13_compass_delta.py --apply` built from the built-in delta and this exact SV identity. It checks the delta revision and the per-file digests. On Scarlet it raises `CompassUnavailable` unless `allow_partial=True`.

`read_layered(paths, layer, **resolve_args)` returns the same shape as `W4_area_import.resolve`. Members the layer provides come from Compass, and every other member, including all `.bfbs` schemas, comes from the SV copy. Opt-in generator flags are W6T `--compass`, AO `--compass`, W16 `--compass` and BJ `--compass-layer`, each with `--compass-partial` for Scarlet. [W13](W13_compass_integration.md)

## Lead rerun order

1. Set `AY_CONFIG` for an owned and prepared pair and run the launcher's validate command. Run `BX_sv_source_test.py` independently of that private config.
2. Stage W4 using the selected image. For the DLC, run `AM_dlc_places.py` and then `AQ_dlc_streaming.py` before W4D. For the Poco spawn control, build the selected `05_01` terrain and `p1_0501` area and regenerate the numbered Paldea raid and Fly point inventories using `W4_scene_points.py` with labels `raid` and `fly`.
3. Run `W16_extract.py sv` and generate the initial W16 behavior stage. Materialize W12's SV catalogue, personal table and model folders using `W12_materialize.py sv`. Run the W12 port, remap and form stages, then W18 extraction and custom generation and AR icon staging against the sealed matching model inventory. Regenerate W16 and W12 species keys and run `W12_spawn_conditions.py`.
4. Run `AO_build_spawns.py ao-spawn-02 --dry-run` before staging that revision. Rebuild W5R reg-03 and W5SV v3 from the selected outputs. Refresh native mount/run specs with the new private paths and hashes. Existing queued W5R/W5SV fixtures still carry their historical hashes.
5. Run AD and W6C with the matching W7 flag stage. For the legacy Violet AD check, restore the original W12 remap receipt or requalify its mappings and update the pin. Resolve and replay the edition's professor and Area Zero route separately.
6. Run `W9_boss_build.py --self-test`, `W9_tera_assets.py`, the Tera/Paldea overlay builders, `BC_build.py check`, `W17_extract.py sv`, the W17 Dex/habitat generators and `W19_items.py --config … --check` against the selected pair. Regenerate the edition-specific raid shortlist and confirm the Scarlet owner/schema assumptions before mounting. Recheck the launcher Station profile separately with same-source provenance.

The first native edition checks should cover one exclusive and one common encounter, Quaking Earth, one edition-filtered raid, Professor/Academy presentation, and the two Dex text surfaces. Current W7/W8/W10 and Station story/presentation assets need their own same-source rebuild and validation before a combined run can represent the selected edition.

## Authored files changed

All Python files below are in `.pc-work`.

- Shared and records — `sv_source.py`, `BX_sv_source_test.py`, `BX_sv_source.md`, `CHATGPT-TASKS.md`, and `CHATGPT-REPORT.md`.
- World — `W4_area_import.py`, `W4_area_mount.py`, `W4_area_scene.py`, `W4_asset_strings.py`, `W4_city.py`, `W4_ground_blend.py`, `W4_mtr_dump.py`, `W4_scene_points.py`, `W4_scene_write.py`, `W4_streamed_world.py`, `W4_streaming_dump.py`, `W4_streaming_probe.py`, `W4_streaming_tree.py`, `W4_terrain_fetch.py`, `W4_violet_area_inventory.py`, `W4_violet_streaming_census.py`, `W4D_dlc_world.py`, `W4V_layers.py`, `W4V_probe.py`, `AM_dlc_places.py`, and `AQ_dlc_streaming.py`.
- Spawns, trainers and lighting — `AC_build_spawns.py`, `AO_build_spawns.py`, `W5R_build.py`, `W5SV_build.py`, `W5SV_v2_build.py`, `W5SV_v3_build.py`, `F_trainer_projection.py`, `J_trainer_batch.py`, `AD_opening_battles.py`, `W6C_build.py`, `W6C_census.py`, and `BC_build.py`.
- Archive, raids and bosses — `W8_extract.py`, `W9_archive.py`, `W9_boss_build.py`, `W9_pack_names.py`, `W9_paldea_set.py`, `W9_pattern.py`, `W9_tera_assets.py`, `W9_tera_stage.py`, `W9_violet_decode.py`, and `W9_violet_dump.py`.
- Species, icons and behavior — `W12_build_02.py`, `W12_catalog.py`, `W12_fix_missing.py`, `W12_icons.py`, `W12_materialize.py`, `W12_mount.py`, `W12_port.py`, `W12_spawn_conditions.py`, `W12_spawn_probe.py`, `W12_spawn_rules.py`, `W12_species_keys.py`, `W12_svpersonal.py`, `AR_apply_icons.py`, `AR_stage_icons.py`, `W12_bake_icons.py`, `W16_behavior.py`, `W16_extract.py`, and `W16_mount.py`.
- Pokédex, custom and items — `W17_dex.py`, `W17_edition.py`, `W17_extract.py`, `W17_habitat.py`, `W17_mount.py`, `W17_w12_02.py`, `za_w12_for_w17.py`, `W18_custom.py`, `W18_extract.py`, `W18_icons.py`, `W18_mega.py`, `BI_items.py`, and `W19_items.py`.
