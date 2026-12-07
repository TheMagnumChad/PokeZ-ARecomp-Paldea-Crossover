# XD8: titan-scale-03 build order (for VX)

titan-scale-03 (`D:/Games/Paldea/pc-agent-20261114/private/xd/titan-scale-03`, 71 files) holds WHOLE copies of five
shared tables with Titan-only rows added or edited. It must be the last writer of these paths, and it must be
rebuilt whenever anything under it changes them.

## Inputs (recorded in manifest.json `inputs`, each as [source dir, sha256])
- avalon/data/personal_array.bin (+6 rows: Titan forms, f8 = 8)
- ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog (+6 rows: config/model -> `<model>_titan`)
- param_chr/data/pokemon/poke_model_param/poke_model_param_array.bin (+6 form groups)
- param_chr/data/character/pokemon/poke_movement_param/poke_movement_param_array.bin (+6 form groups)
- world/ik_data/field/pokemon/encount_data/encount_data/encount_data_array.bin (11 Titan rows: formNo, oyabun 0,
  talentScale 0/255; all other rows byte-identical after decode)
- per Titan model: the plain `.trpokecfg`, `.trmdl` and `_base*` files that are copied under the `_titan` stem.
The inputs are read the way a run serves them: the candidate group the run mounts first, then the proven pin in host
order (`current.json` mods_order, then names), then the stock game.

## Command (codex python, static, about 2 min)
```
cd .pc-work
python -B XD8_titan_scale3.py stage --group D:/Games/Paldea/shared-build/store/cgroup@<key> --out <new dir>
```
- `--group` is the cgroup the test will mount. If you leave it out, the script uses the group that lists exactly
  the XD Klawf chain layers (`cgroup@1f631653b6` today). For a different candidate set, pass that set's group.
- `--out` must be a new directory. The script refuses to overwrite an existing one.
- Built today against `cgroup@1f631653b6` plus the pin. All four Pokémon tables are served by
  `w12-sv-pokemon@e83ebd8ddf`, and the encounter table by the group (`w9-bosses-cr02`).

## Check (exit 1 on drift)
```
python -B XD8_titan_scale3.py check [--group <same cgroup>] [--out <layer dir>]
```
- The check recomputes every input's served sha256 and compares it with the manifest. It prints `OK: inputs
  unchanged since build`, or a JSON list of each changed path with its old and new source and hash.
- The same check also runs inside the Klawf proof run: `XD8_klawf.overlay` reads the group from the run's
  `vp-shared.json` and refuses to write the layer if anything drifted. A stale layer therefore stops the run before
  launch instead of silently undoing another layer's rows.

## How it is mounted
- **Test runs:** XD8_klawf copies the layer into the test overlay after the XD overlay files. The test overlay is
  above the candidate group and the pin, so the layer is last by construction, and no VX rule is needed.
- **Candidate tier:** if titan-scale-03 is ever ingested, it needs a rule placing it after every other writer of
  the five tables (today w12-sv-pokemon, w12-xk-forms-01, w18-wr-folders-01, cgroup merges and w9-bosses-cr02).
  - VX_candidates row-merges personal, catalog and the encounter table (registered codecs), so those three would
    merge by key instead.
  - model_param and movement_param have no registered merger, so they are whole-file. Re-run the check whenever
    W12, XK or W18 rebuild.
- **Rebuild triggers:** any of those layers changing a table, or XR's height base landing. XR's base does not change
  Titan size, because Titan size is now absolute (SV SRT x the identical SV/Z-A mesh). Only the cloned rows would be
  stale.
