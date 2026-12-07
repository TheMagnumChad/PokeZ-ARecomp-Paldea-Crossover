"""Generate lead-only Paldea Fly capture plans and run them on the admitted host."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
from unittest.mock import patch

import SP_qa as sp
import XG_stage as stage

HERE = Path(__file__).resolve().parent
TEMP = Path("D:/Games/Paldea/temp")
REVIEW = TEMP / "xg-fly-review.json"
TOWNS = {"mesa": "PC_03", "cort": "PC_08", "arta": "PC_19"}
mh = sp.mh


def control(case):
    area, _, position = sp.CASES["paldea"]
    common = {
        "label": f"xg-{case}-a01",
        "supplied_save_seed": "lumiose-open-01",
        "trace_reads": True,
        "render_at_1x": True,
        "fail_fast_boot_s": 100,
        "w4_area_ingredient": {"area": area, "travel_position": list(position), "link_readonly_w4_assets": True},
    }
    if case == "map":
        common.update(input=sp.ARRIVE + ",6200:PLUS:10,6650:Y:10",
                      capture_frames=[6500, 6900], stop_frame=6950)
    else:
        common.update(input=sp.ARRIVE + ",6200:PLUS:10,6650:Y:10",
                      capture_frames=[6500, 8150, 8450, 9350, 9950], stop_frame=10000)
    return common


def generate():
    specs = []
    for case in ("map", *TOWNS):
        plan = control(case)
        label = plan["label"]
        slot = "paldea-unified-za-" + label
        if (mh.PRIVATE / "runs" / slot).exists() or (mh.QA / label).exists():
            raise ValueError(f"Used label {slot}")
        dest = stage.OUT / (label + ".json")
        spec = stage.OUT / (label + "-spec.json")
        visual = ("f06500 Paldea map with multiple destination pins and f06900 Travel Spots."
                  if case == "map" else
                  f"f08150 selected unlocked {TOWNS[case]} with the expected name, f08450 confirmation, "
                  "f09350 and f09950 player visibly standing on the destination ground.")
        job = {"label": slot, "purpose": visual, "cwd": HERE.as_posix(), "timeout_seconds": 355,
               "command": [Path(sys.executable).as_posix(), "-B", Path(__file__).as_posix(), dest.as_posix()]}
        for filename, content in ((dest, plan), (spec, job)):
            encoded = json.dumps(content, indent=2) + "\n"
            if filename.exists() and filename.read_text() != encoded:
                raise ValueError(f"Existing fixture differs: {filename}")
            assert len(str(filename)) < 260
            filename.write_text(encoded, encoding="utf-8")
        specs.extend(("# " + visual, spec.as_posix()))
    (TEMP / "xg-specs.txt").write_text("\n".join(specs) + "\n", encoding="utf-8")


def replay(path):
    from za_w4_area_layer import mount, route

    plan = json.loads(path.read_bytes())
    case = plan["label"].split("-")[1]
    key = None
    if case != "map":
        row = next(row for row in stage.rows()[0] if row["id"] == TOWNS[case])
        key = row["label"]
        entry = json.loads(REVIEW.read_bytes())[case]
        capture = Path(entry["capture"]).resolve(strict=True)
        if (entry["label"] != row["name"] or not capture.is_relative_to(mh.PRIVATE.resolve())
                or sha256(capture.read_bytes()).hexdigest() != entry["sha256"]):
            raise ValueError(f"Missing reviewed navigation for {case}")
        seed = entry["seed"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", seed):
            raise ValueError("Expected a private QA save label")
        plan["supplied_save_seed"] = seed
        moves = entry["moves"]
        if not isinstance(moves, list) or len(moves) > 16 or set(moves) - {"UP", "DOWN", "LEFT", "RIGHT"}:
            raise ValueError("Invalid reviewed navigation")
        navigation = [f"{6900 + i * 72}:{button}:10" for i, button in enumerate(moves)]
        plan["input"] = ",".join([plan["input"], *navigation, "8250:A:10", "8550:A:10"])

    manifest = json.loads((stage.OUT / "manifest.json").read_bytes())
    payload = {}
    for relative, proof in manifest["files"].items():
        data = (stage.OUT / relative).read_bytes()
        if stage.sn.digest(data) != proof:
            raise ValueError(f"Overlay changed: {relative}")
        if relative.startswith("romfs/"):
            payload[relative.removeprefix("romfs/")] = data

    def mount_xg(value, data, **kwargs):
        with patch("za_w4_area_layer.route", side_effect=lambda *args: route(*args) | payload):
            return mount(value, data, **kwargs)

    mh.HOST_JOB, mh.HOST_DIR = sp.HOST_LABEL, "za-" + sp.HOST_LABEL
    env = sp.env_for()
    env.update({"LARECOMP_SN_FLY": "1"})
    import TC_map_atlas as atlas
    env["LARECOMP_QA_MAP_ATLAS_LUMIOSE"] = str(atlas.REFERENCE_OUT / atlas.MAP_DIR / "lumiose.bc1")
    scope = mh.runner(env)
    original = scope["import_module"]
    scope["LAYERS"]["w4_area_ingredient"] = "XG_private_mount"
    scope["import_module"] = lambda name: SimpleNamespace(mount=mount_xg) if name == "XG_private_mount" else original(name)
    resolved = TEMP / (plan["label"] + "-resolved.json")
    resolved.write_text(json.dumps(plan), encoding="utf-8")
    mh.require(scope["main"](resolved) == 0, "XG hidden replay failed")
    log = (mh.QA / plan["label"] / "game.log").read_text(encoding="utf-8", errors="replace")
    mh.require("[sn-fly] installed 1 mode=apply" in log, "Fly flag consumer inactive")
    mh.require(re.search(r"\[qa-map-region-render\].*field=1 viewed=1 status=bound", log), "Paldea atlas inactive")
    if key:
        mh.require(re.search(rf"\[sn-fly\] gate {re.escape(key)} .* -> open", log), "Expected target did not pass native flag check")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", nargs="?", type=Path)
    args = parser.parse_args()
    if args.plan is None:
        generate()
    else:
        replay(args.plan)
