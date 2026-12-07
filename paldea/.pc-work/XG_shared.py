"""Lead-only XG runs against the shared candidate tier."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

import MH_module_run as mh
import TC_map_atlas as atlas
from VX_cand_boot import INPUT
from XG_qa import REVIEW, TOWNS

HOST = "za-mh-69"
LAYERS = ["xg-fly-03"]
TARGETS = {
    "mesa": "Mesagoza (South)",
    "cort": "Cortondo (West)",
    "arta": "Artazon (West)",
}
OUT = Path("D:/Games/Paldea/temp/xg-shared")


def plan_for(case):
    label = f"xg-{case}-vx69"
    plan = {
        "label": label, "shared_build": True, "candidate_layers": LAYERS,
        "supplied_save_seed": "lumiose-open-01", "trace_reads": True,
        "render_at_1x": True, "fail_fast_boot_s": 100,
        "input": INPUT + ",9250:PLUS:10,9700:Y:10",
        "capture_frames": [9500, 9950], "stop_frame": 10000,
    }
    if case != "map":
        plan.update(capture_frames=[9500, 11150, 11450, 12550, 13150], stop_frame=13200)
    return plan


def generate():
    OUT.mkdir(exist_ok=True)
    listing = []
    for case in ("map", *TARGETS):
        plan = plan_for(case)
        label = plan["label"]
        if (mh.QA / label).exists() or any((mh.PRIVATE / "runs" / name).exists()
                                           for name in (label, "paldea-unified-za-" + label)):
            raise ValueError(f"Used label {label}")
        control = OUT / f"{label}.json"
        spec_path = OUT / f"{label}-spec.json"
        purpose = ("f09500 Paldea map with destination pins, f09950 Travel Spots."
                   if case == "map" else
                   f"f09500 Paldea pins, f11150 {TARGETS[case]} selected and unlocked, "
                   "f11450 confirmation, f12550 and f13150 visibly standing on the destination ground.")
        spec = {
            "label": label, "purpose": purpose, "cwd": Path(__file__).resolve().parent.as_posix(),
            "timeout_seconds": 355,
            "command": [Path(sys.executable).as_posix(), "-B", Path(__file__).resolve().as_posix(), control.as_posix()],
            "env": {"VP_TEST_HOST": HOST, "SR_FAST_STAGE": "1", "LARECOMP_QA_WALL_S": "325"},
        }
        for path, body in ((control, plan), (spec_path, spec)):
            assert len(str(path)) < 260
            path.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
        listing += ["# " + purpose, spec_path.as_posix()]
    (OUT.parent / "xg-specs.txt").write_text("\n".join(listing) + "\n", encoding="utf-8")


def replay(path):
    plan = json.loads(path.read_bytes())
    case = plan["label"].split("-")[1]
    if os.environ.get("VP_TEST_HOST") != HOST or plan != plan_for(case):
        raise ValueError("Expected the sealed XG plan and mh-69 shared host")
    if case != "map":
        entry = json.loads(REVIEW.read_bytes())[case]
        capture = Path(entry["capture"]).resolve(strict=True)
        moves, seed = entry["moves"], entry["seed"]
        if (entry["label"] != TARGETS[case] or not capture.is_relative_to(mh.PRIVATE.resolve())
                or sha256(capture.read_bytes()).hexdigest() != entry["sha256"]
                or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", seed)
                or not isinstance(moves, list) or len(moves) > 16
                or set(moves) - {"UP", "DOWN", "LEFT", "RIGHT"}):
            raise ValueError(f"Invalid reviewed navigation or private seed for {case}")
        plan["supplied_save_seed"] = seed
        navigation = [f"{9950 + i * 72}:{button}:10" for i, button in enumerate(moves)]
        plan["input"] = ",".join([plan["input"], *navigation, "11250:A:10", "11550:A:10"])

    root = atlas.REFERENCE_OUT / atlas.MAP_DIR
    env = {
        "LARECOMP_SP_MAP": "1", "LARECOMP_SN_FLY": "1",
        "LARECOMP_QA_MAP_REGION_RENDER": "1", "LARECOMP_ZA_MAP_REGION_PAD": "1",
        "LARECOMP_QA_POCO_MAP_LIVE_PLAYER": "1", "LARECOMP_QA_POCO_MAP_DRAW": "1",
    }
    for region in ("lumiose", "paldea"):
        path_atlas = root / (region + ".bc1")
        if not path_atlas.is_file():
            raise FileNotFoundError(path_atlas)
        env["LARECOMP_QA_MAP_ATLAS_" + region.upper()] = str(path_atlas)
    mh.HOST_JOB, mh.HOST_DIR = "mh-69", HOST
    resolved = OUT / (plan["label"] + "-resolved.json")
    resolved.write_text(json.dumps(plan), encoding="utf-8")
    mh.require(mh.runner(env)["main"](resolved) == 0, "XG shared replay failed")
    run = mh.QA / plan["label"]
    mh.require(json.loads((run / "vp-shared.json").read_bytes())["candidates"]["layers"] == LAYERS, "XG candidate was not pinned")
    log = (run / "game.log").read_text(encoding="utf-8", errors="replace")
    mh.require("[sn-fly] installed 1 mode=apply" in log, "Fly flag consumer inactive")
    mh.require(re.search(r"\[qa-map-region-render\].*field=1 viewed=1 status=bound", log), "Paldea atlas inactive")
    if case != "map":
        key = re.escape("PLACENAME_p1_fly_" + TOWNS[case].lower())
        mh.require(re.search(rf"\[sn-fly\] gate {key} .* -> open", log), "Target did not pass the native flag check")


if __name__ == "__main__":
    replay(Path(sys.argv[1])) if len(sys.argv) == 2 else generate()
