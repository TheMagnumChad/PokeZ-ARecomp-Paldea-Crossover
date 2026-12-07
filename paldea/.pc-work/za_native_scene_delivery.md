# Z-A loose scene identity trial

This trial serves a byte-identical copy of one native Z-A scene through the existing loose RomFS layer. Use the approved shared slot for staging and every native run. All generated files, logs and screenshots stay in private D: staging.

## Stage one member

Use the confirmed-arrival and held-at-confirmation traces from the same staged Z-A 2.0.2 build and private checkpoint. Pick one `.trscn.trpak` from `za_native_trace_packs.py` whose archive start was read only in the confirmed run. Resolve its logical path with the existing pack-name helper or pass an observed path with `--member`. The staging command checks the candidate against both raw traces, the pack's member hashes and the base file catalogue. It accepts one nonempty native scene under the supported size limit.

```text
python -B .pc-work/za_native_scene_delivery.py stage --ingredient native-zone-control --arrival <private-arrival-trace> --control <private-held-trace> --pack <observed-native-scene-pack> [--member <exact-logical-path>]
```

The output directory is `D:\Games\Paldea\pc-agent-20261114\private\unified-za-qa\_ingredients\native-zone-control`. It contains a receipt and one file under `mods/za-scene-identity/romfs/`. The runner can call `za_native_scene_delivery.mount(control['scene_identity_ingredient'], data)` after creating its fresh private QA data directory. This verifies the receipt and copies only its listed loose file. Set `trace_reads` for every trial and use the same observed input and private save checkpoint as the vanilla arrival run.

## Verify bytes and ordinary arrival

`LARECOMP_LOG_READS` records the logical path resolved by the runtime's updated virtual file index, plus the requested range. The runtime can zero-fill a failed read. The exact-path trace therefore identifies the read event while the existing `LARECOMP_FS_RECENT_AT` diagnostic identifies the bytes handed to the game.

1. Replay the positive travel with the one loose input mounted. Run the verifier to report the target's first ordinal. Its suggested diagnostic ordinal leaves room for read ordering to shift within the runtime's 24-read window. Coverage alone remains pending until the diagnostic emits hashes.
2. Replay in a new private QA directory with the same ingredient, input and checkpoint. Add `LARECOMP_FS_RECENT_AT=<suggested ordinal>` to that child's environment only. The diagnostic logs the exact logical path, range and word-wise FNV used by the runtime, after reading into the guest buffer. The verifier checks complete digest coverage against the staged scene and the mounted file against its SHA-256. A missed diagnostic window or incomplete coverage means the trial is pending. A different hash fails the trial.
3. Review frames for the same native destination, controllable player and return route as the otherwise matching vanilla run. Record this visual result along with the verifier output. Keep the established native layer disabled for the vanilla control, which must show ordinary successful travel without a trace read at the loose logical path.

```text
python -B .pc-work/za_native_scene_delivery.py verify --ingredient native-zone-control --run <private-overlay-run-label>
```

The result covers one native scene's delivery. The scene owner and compatibility of Violet scene data require their own native evidence.

## Station SubScene control

Run `unified-za-station-gimmick-stage-spec-01.json` under the ordinary shared slot, followed by `unified-za-station-gimmick-identity-spec-01.json` in the next admitted slot. The stage command requires the previously decoded SHA-256 and exact catalogue ownership for the 396-byte `t1_ev001_3_gimmick_0` member. The runner mounts the resulting `station-gimmick-identity` ingredient using the native loose layer. The latest vanilla station reload `field-reload-01` is the paired movement and capture control. The first diagnostic window ends at read 817, based on archived read 807 for the owning pack.

```text
python -B .pc-work/za_native_scene_delivery.py verify --ingredient station-gimmick-identity --run station-gimmick-identity-01
```

An exact read and complete digest, plus the same station arrival and movement, establish a safe identity override. That pack also streamed during the opening. For a later activation test, preserve the existing native `SubScene` node and compare one distinguishable visible model at a verified station transform against the same seeded native route with the model absent. Require the model to appear in the live field and show the expected camera-relative change while the player moves. Requests and matching hashes without the visual difference leave activation unresolved.
