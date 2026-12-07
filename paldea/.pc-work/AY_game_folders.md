# AY game folder validation and staging migration

Play for either title and every build command require two distinct local source folders. Players choose their already prepared copies using the two **Browse** controls in launcher **Settings** (F1). The existing Settings tab and gamepad navigation reach both controls. Browse uses the system folder picker. The same settings are `za_game_folder` and `sv_game_folder` in the private JSON config. Selection validates the new path before saving it. The launcher opens with empty settings so players can finish setup from the window.

## Accepted layouts and checks

| Setting | Select a folder containing | How it is checked |
| --- | --- | --- |
| Z-A | `exefs/main` and `exefs/sdk`, plus `romfs.bin` or loose `romfs/arc/data.trpfd` and `romfs/arc/data.trpfs`, plus `aoc/0100f43008c45002.bin`. The same tree one level down under `extracted/` is accepted. | An NSO header and the runtime's Z-A 2.0.2 main build ID prefix `b1f12fd919eae86a` identify the update. The base-plus-update RomFS uses the existing image or loose-pack layout. The Mega Dimension AOC uses the runtime's `…5002.bin` slot and must be a structurally valid RomFS image. The Switch 2 upgrade `…5001.bin` is optional. |
| Scarlet or Violet | `exefs/{main,sdk,subsdk0,rtld,main.npdm}`, `romfs/{romfs.bin,index.json}`, and `aoc/<DLC title ID>/keyfile.dat`. For Tera's staging tree choose the parent of `extracted/`, with `extracted/v400/{exefs,romfs}/` and `extracted/aoc/<DLC title ID>/keyfile.dat`. | The supplied Tera Setup under `karpur_root` provides both 4.0.0 reference manifests. The SHA-256 of `main` identifies exactly one edition, then the other three code modules must match that edition's manifest. The NPDM must exist and may be repacked. RomFS must match the image layout and the verified BKTR/IVFC merge receipt's size, with a recorded SHA-256 and indexed files. The DLC record must be present under the selected edition's exact title ID. |

| Edition | Application ID | DLC entitlement for The Teal Mask and The Indigo Disk |
| --- | --- | --- |
| Scarlet | `0100A3D008C5C000` | `0100A3D008C5D001` |
| Violet | `01008F6008C5E000` | `01008F6008C5F001` |

Tera's existing add-on extractor documents that the 4.0.0 update carries the expansion data and one edition-specific `keyfile.dat` enables both stories. This check uses presence and title layout, so a DLC entitlement for the other edition or an unrelated add-on cannot satisfy it. The SV check reads the existing merge index and image header. It uses the saved image size and digest and does not hash gigabytes at each Play. The Z-A check identifies the prepared build and add-on layout. It does not prove ownership or audit every byte in the game archives.

The picker accepts already prepared layouts. A package-only folder needs prior preparation with the player's local tools. AY reads no keys and performs no extraction or decryption. Required paths must resolve below their selected folder. The folders must be separate from each other, the launcher checkout and the private data root.

## Launcher behavior and errors

- A blank choice reports which game folder to choose in **Settings (F1)**. A missing directory, ambiguous direct and nested layouts, or missing ExeFS identifies the path to fix.
- A Z-A main from an older build reports that **Z-A 2.0.2 is required**. A missing or malformed `…5002.bin` identifies **Mega Dimension DLC**. Missing loose RomFS packs identify the required archive.
- An unmatched SV main reports that **Scarlet or Violet 4.0.0 is required**. Matching main with mixed code identifies the mismatched modules. Missing or malformed local reference manifests point to the cached Tera Setup path. A bad merged image or index points to the image or receipt. Missing DLC identifies the required edition, both expansions, and its expected path.
- Build and Play pass both game checks. Combined build preflights both tool setups before compiling either title. Z-A copies only the two compiler inputs into a private ExeFS-keyed code directory and reads the chosen source folder in Play. SV passes the selected ExeFS, RomFS, edition and expected manifest to Tera's existing 4.0.0 build tools. The SV private build carries a local copy of its matching DLC entitlement and uses an edition-specific profile and integration.
- Changing SV input paths, indexed identity, copied DLC, or integration invalidates the SV build for Play. A Station return profile must retain its existing artifact hashes and satisfy `sv_source == sv.identity()`. Its old Violet donor assets are gated until the profile is rebuilt from the selected SV copy. The unified asset converters are tracked below.

## Staging API and migration order

`AY_game_paths.load_game_paths(config_path, launcher_root)` returns validated `ZaGame` and `SvGame` records using the same code as the launcher. Consumers get the Z-A root, ExeFS, RomFS and DLC paths and the SV edition, title, ExeFS, RomFS and DLC paths. For private SV-derived stages, write `sv.identity()` into the output receipt and validate it before reuse. Separate private outputs by edition and source identity. For every layer brought into Z-A, read the chosen SV copy and generate the layer on D:. This covers spawn logic and data, models, meshes, textures, designs, tables, story, text, and any future donor material. Rebuild the layer when its source changes. Game content, keys, saves and generated layers stay outside the launcher package and Git.

| Order | Current consumers | Migration needed |
| --- | --- | --- |
| 1 | `stage_world_inputs.py`, `probe_world_resources.py`, `violet_scene_dependencies.py`, `W8_extract.py`, `W9_archive.py` | Stop resolving fixed private Violet paths and fixed title IDs. Feed the shared readers the selected paths and edition. The old extraction helper also assumes Violet 4.0.0 package names and is separate from the prepared-input validation path. |
| 2 | W4 terrain and DLC (`W4_area_import.py`, `W4_city.py`, `W4_dlc_stage.py`, `W4_violet_area_inventory.py`), Station (`install_station_preview.py`, `violet_scene_academy_hotel_stage.py` and its donor scripts), W8 riding and W10C avatar (`W10C_extract.py`) | Replace Violet-specific packs, donor inventories, and generated cache paths. Resolve exact member references from the selected source. Verify Scarlet field and room maps against that edition before reusing a Violet-derived mapping. Make the Station producer record provenance only after rebuilding its layer. |
| 3 | `W12_materialize.py`, `W12_port.py`, `W16_extract.py`, `W16_behavior.py`, spawn readers and `W17_extract.py` | Replace `Game('violet')`, Violet-sourced model and behavior caches, and edition-specific Pokédex tables with the selected source. Regenerate schemas, model/texture/motion closure, spawn conditions/rates and Pokédex layers for that identity. |
| 4 | `W7_sv_registration.py`, `W9_violet_dump.py`, `AU_compass_overlays.py` and `violet_compass_*.py` | Regenerate the edition-specific story flag inventory and boss, trainer and encounter data from the selected copy. Compass joins are currently keyed to Violet. Keep any separately supplied mod input explicit and revalidate its joins before enabling it for Scarlet. |
| 5 | `violet_reference_crossover.py`, `run_violet_reference_qa.py`, `stage_supplied_violet_main.py`, `install_station_preview.py` and existing private launcher configs | The legacy reference adapter and its fixed masks, paths and hashes target Violet. Move live launcher integration to the new contract or keep those scripts as separate Violet fixtures. Update the Station installer before using it again. It currently copies the historical controller over the live launcher. Version-specific injected offsets and scripts need Scarlet evidence before integration is enabled. |

These staging consumers retain their current development paths until migration. The launcher can detect either edition and route its build with the matching Tera flags. Full Scarlet crossover gameplay remains unverified.

## Compass profile (W13, user decision 2026-11-30)

Compass is built in, so players are not asked for a Compass archive or path. Once the Compass author grants permission, the launcher carries the W13 delta (`compass-delta.json` and its manifest). The delta holds row-level changes keyed to Violet rows. It contains no Violet values (base values appear only as hashes) and no Compass romfs files.

1. After the Violet 4.0.0 check passes, the build step applies the delta to the selected copy. This is the `W13_compass_delta.py --apply` logic, writing into the private state root.
2. Violet applies strictly: every base hash must match. A mismatch reports which member differs and leaves Compass off.
3. The applied manifest SHA is recorded beside the SV identity. A change of SV identity or delta revision invalidates the build.
4. Scarlet keeps Compass off and shows "Compass 2.1.1.1 is a Violet mod". An explicit partial option applies only the revalidated ops and shows the coverage.
5. Settings gains one toggle: Compass profile (default on for Violet) or stock.

Compass's scenes, text, Lua and assets are not part of the delta. See [W13](W13_compass_integration.md).

## Static checks

From the launcher checkout, run `py -3 -B -m unittest discover -s tools -p test_crossover.py -q`. The fixtures contain synthetic headers, manifests, and tiny dummy files. The runner mocks compiler and Play subprocesses.

`py -3 -B tools/crossover.py --config <private-config> validate` checks the selected folders without compiling or opening either title. Staging callers can also run `py -3 -B .pc-work/AY_game_paths.py --config <private-config> --launcher-root <checkout>`.
