# BW · Poco lighting A/B on mh-04

Run these in order after the queued [mh-04 build](MH_mh-04-build-spec.json) and its [Play and Continue smoke checks](MH_rerun_order.md). Each job uses the normal lead slot and has a 1,200-second timeout.

| Order | Lead spec | Private QA label | Ground |
|---|---|---|---|
| 1 | [BW_grey-off-02-spec.json](BW_grey-off-02-spec.json) | `bw-grey-off-02` | W4V neutral grey, light off |
| 2 | [BW_grey-on-02-spec.json](BW_grey-on-02-spec.json) | `bw-grey-on-02` | W4V neutral grey, light on |
| 3 | [BW_violet-off-02-spec.json](BW_violet-off-02-spec.json) | `bw-violet-off-02` | Standard W4 Violet ground, light off |
| 4 | [BW_violet-on-02-spec.json](BW_violet-on-02-spec.json) | `bw-violet-on-02` | Standard W4 Violet ground, light on |

The grey pair uses the sealed `p1_vgb1` overlay that [W4V_ground.py](W4V_ground.py) generated for `w4v-gnd-grey-b01`. The Violet pair uses `p1_vga1`, the standard W4 conversion from `w4v-gnd-ctl-a01`. Both pairs replay the same `lumiose-open-01` seed on fresh private save copies, travel to `(2545.0, 80.908, -925.0)`, and use the retained camera input, eight captures and stop at f10600. BT sampled f9060 during the camera turn that begins at f9000. Check that the terrain and foreground landmarks align across all four f9060 captures. [BT measurements and rectangle coordinates](BT_ground_format.md)

[BW_run.py](BW_run.py) uses `MH_module_run.runner` to select the closed `za-mh-04` host and inject its clock and module settings in memory after the QA runner scrubs its environment. Both sides use `LARECOMP_CLOCK_START=1796040000` (2026-11-30 12:00 UTC) and the BC master observer. The clock advances during playback. Each copied registry keeps `weather_table_main` and both BC Royale and weather overrides stay off. B adds `LARECOMP_QA_BC_LIGHT=1` and composes the `env_bc_wrld` selector and 51,196-byte Sky/Fog profile into that run's fresh `data/mods` tree. The existing local projection matches the current BC2 projector byte for byte. W4 mounts both ground fixtures from their sealed manifests with file SHA-256 checks. [MH injection](MH_module_run.py) · [BC2 integration](BC_hooks_for_merge.md)

Each leg requires a successful hidden, muted replay, the expected area scene read and a native clock/weather bracket around f9060. B requires full profile read coverage and a BC sky-hook sample near f9060. A requires zero reads of that profile and zero sky-hook samples. The runner writes the bracket to `bw-evidence.json` under each completed private QA folder. If a leg fails, check its existing logs before retrying with a fresh QA and slot label.

After all four pass, run this from the project root.

```powershell
& 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B .pc-work/BW_compare.py
```

The script compares native phase, weather ID and Player X/Z across the four runs. It allows up to 60 game seconds between the interpolated f9060 clock samples. The table uses mean display RGB in the same two 80×80 rectangles as BT, at `(620, 1280)` and `(1860, 320)` in the 2880×1620 frames. The grey pair measures the lighting response on equal stored red and blue. The Violet pair measures the response on the standard terrain. If the grey cast persists with confirmed profile delivery and matching conditions, the projected Sky/Fog profile leaves part of the cast unresolved. [Frame analysis](BW_compare.py)

All four specs passed `BF_spec_lint.py`. `BW_run.py --check` verified the pinned inputs, in-memory registry edits and runner anchors. The static MH merge retained the BC switches and log markers. The comparison script reproduced the four BT patch means from the original grey and Violet frames. The `mh-03` build failed to compile (BB exec.c declaration order, see `MH_merge.md`), so the -01 labels never ran; the runs are relabelled -02 on `za-mh-04` (`BW_*-02.json`, all four lint OK and `BW_run.py --check` OK). The `mh-04` receipt and native BW frames are pending.
