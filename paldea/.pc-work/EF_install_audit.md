# EF install coverage audit

Of 38 requested layer families, 20 have a matching W21 invocation, 3 have only an earlier revision and 15 lack a matching invocation. Zero are verified end to end from a clean player install. The 41 W21 steps include prerequisites and handoff, so their count differs from the layer count.

The player entry is `Open Crossover.cmd` ? `tools/crossover.py open` in the D: crossover checkout. The separate installer entry is `.pc-work/W21_install.py install`, driven by `W21_steps.json`. No reference to W21 was found in the launcher's tools or runtime. W21's final BH handoff records a stack plan. Production receipt sealing and composition are outstanding.

**Source and destination columns.** ?Unproven? means the command exists but its full dependency chain has no demonstrated clean path from the selected player dumps and authored resources. W21 documents fixed private paths, retained extraction inputs and developer-tool dependencies. ?Private stage? is the declared D: staging destination, outside the launcher package. For an absent command there is no installer input or output. These are static findings for both editions.

| Layer | Generator (.py) | In W21? | Player-only inputs | Installer output | Gaps and evidence |
|---|---|---|---|---|---|
| W4 LOD | W4_streamed_world ? W4_lod | Yes | Unproven | Private stage | w4-world calls lod_build. |
| W4 water | W4V_layers ? W4V_water | Yes | Unproven | Private stage | Selected by w4v-layers. W21 records a prior water stage failure. |
| W4 clod | W4V_layers ? W4V_clod | Yes | Unproven | Private stage | Selected explicitly. |
| W4 detail | W4V_layers ? W4V_detail | Yes | Unproven | Private stage | Selected explicitly. |
| W4 water material | W4V_layers (wmat compose) | No | ? | None | Absent from the selected layer list. |
| W4T terrain materials | W4T_terrain | No | ? | None | Terrain material pass absent. |
| W4C ground | W4C_ground_models | Yes | Unproven | Private stage | w4c-ground indexes all. |
| W4 towns | W4Town_towns | No | ? | None | Town composition absent. |
| W4 grass | W4V_layers ? W4V_grass | Yes | Unproven | Private stage | Selected explicitly. |
| W4D DLC worlds | W4D_dlc_world | Yes | Unproven | Private stage | Both regions requested. AQ inventories use fixture paths. |
| W4D2 DLC parity | W4D2_dlc_parity | No | ? | None | Base DLC stages omit the parity build. |
| W4Z Area Zero | W4Z_area_zero | Yes | Unproven | Private stage | w4z-area-zero. EA interiors have a separate row. |
| W5 spawns | AO_build_spawns, W5R_build, W5D_build_spawns | Yes | Unproven | Private stage | Includes registration and DLC spawns. Scarlet Compass uses partial mode. |
| W5SV tables | W5SV_v4_build | Yes | Unproven | Private stage | Fixed revision lacks manifest inventory. |
| W6C trainers | W6C_build | Yes | Unproven | Private stage | w6c-trainers. |
| W6T trainers | W6T_trainers | Yes | Unproven | Private stage | Scarlet Compass selects stock. Singles selected. |
| W7 flags | W7_sv_registration, W7_sv_work | Yes | Unproven | Private stage | Both stages listed. |
| W9 bosses | W9_boss_build, W9_paldea_set, W9_arena_bcfg | Yes | Unproven | Private stage | Fixed revisions complicate repeat installs. |
| W9T tera | W9T_build6, W9T_tera_gen | No | ? | None | W9 arena step does not select this revision. |
| W10 uniforms | W10D_uniforms ? later W10F/G/H_uniforms | Partial | Unproven | Private stage | Edition-specific D stage only. |
| W12 Pok?mon | W12_materialize, W12_build_02, W12_remap_forms, W12_build_03b | Partial | Unproven | Private stage | Base and earlier forms requested. Latest 03b build absent. |
| W18 Pok?mon | W18_extract, W18_custom, W18_mega | Yes | Unproven | Private stage | Custom species and mega stages listed. |
| W16 behavior | W16_extract, W16_behavior, W16_spawn_cover | Yes | Unproven | Private stage | Extract explicitly takes sv. |
| W17 dex | W17_extract, W17_dex, W17_habitat, W17_w12_02, W17_mount | Yes | Unproven | Private stage | Scarlet manifest and composer revision unresolved. |
| W19 items | W19_items | Yes | Unproven | Private stage | Pinned to moves-03. |
| W20 moves | W20_moves03, W20_moves03b/c | Partial | Unproven | Private stage | Only moves03 selected. |
| W20H weather | W20H_build3 | No | ? | None | Weather pass absent. |
| W22 passives | W22_build2/3 | No | ? | None | Passive stage absent. |
| W24 NPCs | W24_stage, W24_sv_layer, W24_sv_overlay | No | ? | None | Cast and SV model stages absent. |
| W25 gym tests | W25_gym_tests, W25b_tests, W25_glaseado | No | ? | None | Gym test stages absent. |
| W11 spawn filters | W11_spawn_filters | No | ? | None | W12 spawn conditions and BC lighting are separate commands. |
| BC lighting | BC3_build | Yes | Unproven | Private stage | Manifest calls stage under the ID w11-lighting. |
| CV raids | CV_raids, CV_raid_data, CV_raid_native | No | ? | None | Manifest calls CL_raids only. |
| DN Terarium | DN_terarium, DN_assets | No | ? | None | DLC world generation omits this stage. |
| EA Area Zero rooms | EA_area_zero_rooms | No | ? | None | W4Z exterior and CE transitions do not schedule room generation. |
| EB DLC rooms | EB_dlc_rooms | No | ? | None | Room stage absent. |
| DS DLC bosses | DS_dlc_bosses, DS_dlc_source | No | ? | None | DLC boss stage absent. |
| W13 Compass | W13_compass_delta, W13_compass_consumers | Yes | Unproven | Private stage | Apply reads compass-delta.json and its manifest from the developer private W13 revision. Built-in availability unverified. |

## Packaging and Git exposure

- This authored workspace lacks a root .gitignore. A copied ROMFS overlay, key or save placed under .pc-work could enter Git through broad staging. The D: crossover checkout ignores input/, extracted/, generated variants, build/, save/, common game containers and local configuration. Its root rules do not cover arbitrary *.keys, a nested romfs/ tree or saves copied under another name.
- The macOS package recipe tools/bundle_macos.sh lines 39?41 recursively copies helper and tool directories. A stray private file under those trees can enter the bundle regardless of Git ignore rules. This is an exposure path. This static review did not establish that a distributed artifact contains private material.
- W13_compass_delta.py lines 46?49 and 422?426 resolve and verify a private delta file. Shipping the entire W13 directory to satisfy this dependency could include private inputs or outputs. Allowlist reviewed authored row changes and their manifest individually.

## Proposed fixes

1. Connect the launcher to W21 and pass validated Z-A 2.0.2+DLC and selected Scarlet/Violet 4.0+DLC roots through each generator. Recreate inventories and caches from those roots. Make tools selectable and verify required DLC before writing stages.
2. Register the missing and superseded stages in dependency order, including composition-only layers. Update downstream pins such as W19's moves-03. Verify edition and Compass coverage per output, including trainer deltas. Supply the reviewed Compass row resource directly.
3. Seal output inventories and compose the production stack before enabling Play. Verify separately for both editions using empty private roots, stock and Compass profiles, and a repeat install.
4. Keep all generated outputs on D: outside package inputs. Add Git exclusions in both checkouts and reject private paths or payloads in staged changes. Build release archives from an explicit authored-file allowlist and inspect final archive inventories, including nested helper trees.

Evidence includes W21_steps.json build arrays, W21_install.py cmd_install/run_build and handoff, W21_install_pipeline.md dependency notes, W4_streamed_world.py's lod_build call, W4V_layers.py's compose options, the launch command, both repositories' root ignore status and the macOS bundle recipe. No game, build, lock or archive creation was used.
