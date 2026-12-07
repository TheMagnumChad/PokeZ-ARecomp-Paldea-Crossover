"""Run PN's focused entry replay with the localized PR stage."""

import json
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

import PN_dex_run as replay
import PR_stage as stage
from W17_msg import Msg

pn = replay.pn


def w12_conflicts(manifest):
    originals, _ = replay.W17_w12_02.checked_manifest()
    w12_paths = {row["relative_file"] for row in originals["files"]}
    ge_paths = {row["relative_file"] for row in replay.GO_layer.ge_files()}
    paths = {"romfs/" + row["logical_path"] for row in manifest["files"]}
    clashes = paths & (w12_paths | ge_paths)
    superseded = {
        ("monsname", lang): {f"MONSNAME_{row['slot']:03d}" for row in stage.CUSTOM}
        for lang in stage.dex.ZA_LANGS
    }
    for bank in ("itemname", "iteminfo"):
        superseded[bank, "English"] = {f"{bank.upper()}_{item}" for item in (2685, 2686)}
    allowed = {
        "romfs/" + path for bank, lang in superseded for path in stage.pair(lang, bank)
    }
    unexpected = (clashes - allowed) | (clashes & ge_paths)
    if unexpected:
        raise ValueError(f"Unexpected mounted text overlap: {sorted(unexpected)}")
    for (bank, lang), replacements in superseded.items():
        dat, tbl = stage.pair(lang, bank)
        if "romfs/" + dat not in clashes and "romfs/" + tbl not in clashes:
            continue
        root = replay.W17_w12_02.SOURCE / "romfs"
        original_tbl = root / tbl if "romfs/" + tbl in w12_paths else stage.dex.ZA_FILES / tbl
        original = Msg((root / dat).read_bytes(), original_tbl.read_bytes())
        localized = Msg(*((stage.STAGE / stage.ROMFS / p).read_bytes() for p in (dat, tbl)))
        if any(original.get(key) != localized.get(key) for key in original.labels if key not in replacements):
            raise ValueError(f"Localized {lang}/{bank} changes unrelated W12 text")
    return sorted(clashes)


def mount(value, data):
    data = Path(data)
    manifest, _ = stage.verify()
    conflicts = w12_conflicts(manifest)
    with stage.selected_overlay(), patch.object(stage.dex, "MOD_ROOT", stage.STAGE / stage.ROMFS):
        mounted = replay.W17_w12_02.mount(value, data)
    for row in manifest["portraits"]:
        dest = data / row["relative_file"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(stage.STAGE / row["relative_file"], dest)
    # Remove only the run's hard links so there is one provider for each localized bank.
    for path in conflicts:
        (data / "mods" / replay.W17_w12_02.MOUNT_AS / path).unlink()
    return {**mounted, "go_stack": replay.GO_layer.add_stack(data)}


def check(path):
    manifest, plan = stage.verify()
    rows = {s["slot"]: s["paldea"] for s in plan["species"] if s["slot"] in pn.QA_SLOTS}
    if rows != {906: 1, **pn.CUSTOM_NUMBERS}:
        raise ValueError(f"Localized entry plan changed: {rows}")
    overlaps = w12_conflicts(manifest)
    replay.GO_run.check(path)
    print(json.dumps({"stage": stage.STAGE.name, "text_files": len(manifest["files"]),
                      "w12_text_files_to_replace": len(overlaps), "paldea": rows}))


if __name__ == "__main__":
    if sys.argv[2:] == ["check"]:
        check(sys.argv[1])
    else:
        path, = sys.argv[1:]
        with patch.object(replay, "mount", mount), patch.object(replay.GO_layer, "mount", replay.focused_mount):
            raise SystemExit(replay.GO_run.run(path))
