"""Unqueued PC_02 nurse proof. The two arms differ only in their Center candidate group."""
import argparse
import json
from pathlib import Path

import CH_save
import MH_module_run as mh
import VX_candidates as vx
import XC2_run as center
from W6C_run import BOOT
from XD_klawf import served
from XD2_klawf import memory_files
from za_w4_area_layer import route


KEY = "xg_pc02_heal"
GROUPS = {
    "plain": ["xc2-centers-02"],
    "composed": ["xc2-centers-02-data", "vx-event-compose-01"],
}
REST = "9200:STICK_LEFT:10,9220:A:8,9780:A:10,10240:A:10,10600:X:10,10690:R:10,10810:A:10,11400:STICK_UP:40"
FRAMES = [2330, 5300, 8900, 9216, 9260, 9400, 9800, 10300, 10900, 11300, 11900]


def plan(arm):
    contact, position = center.contact("lp", "heal")
    return {
        "label": f"xg-pc02-{arm}-a01", "shared_build": True, "candidate_layers": GROUPS[arm],
        "trace_reads": True, "supplied_save_seed": CH_save.SEED_NAME,
        "stop_frame": 11960, "input": f"{BOOT},{REST}", "capture_frames": FRAMES,
        KEY: {"kind": "heal", "arm": arm, "area": center.AREA, "contact": contact,
              "travel_position": position},
    }


def preflight(value):
    arm = value[KEY]["arm"]
    if value != plan(arm):
        raise ValueError("Center plan differs from the generated control")
    route(value[KEY]["area"], value[KEY]["travel_position"])
    memory_files("pc6gc")
    _, receipt = CH_save.signed_damage(CH_save.SEED.read_bytes())
    if receipt["starting_hp"] >= receipt["max_hp"]:
        raise ValueError("Expected a damaged reference party member")
    present = vx.ingested()
    missing = [name for name in GROUPS[arm] if name not in present]
    return {"starting_hp": receipt["starting_hp"], "max_hp": receipt["max_hp"],
            "missing_candidates": missing}


def overlay(value, overlay_romfs):
    from CE_transitions import add_leaf, aliases, root_path, scene
    from CH_native import scene_links
    from CH_services import patch_root

    out = Path(overlay_romfs)
    qa = out.parents[3]
    area = value["area"]
    files = route(area, value["travel_position"])
    files.update(memory_files("pc6gc"))
    services = scene_links(area)[3]
    contact = f"../{area}/sub_scene/ce_gimmick/ce_map_change/ce_doors_/ce_doors.trscn"
    for logical in aliases(root_path(area)):
        raw = served(out, logical)
        if services not in scene.parse(raw)["deps"]:
            raw = patch_root(raw, area)
        if contact not in scene.parse(raw)["deps"]:
            raw = add_leaf(raw, area)
        files[logical] = raw
    for logical, raw in files.items():
        target = out / logical
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(raw)
    fixture = CH_save.prepare(qa)
    (qa / "XC2_fixture.json").write_text(json.dumps(fixture), encoding="utf-8")
    return {"contact": value["contact"], "fixture": fixture}


def run(path, value):
    checks = preflight(value)
    if checks["missing_candidates"]:
        raise ValueError(f"Center candidates are not admitted: {checks['missing_candidates']}")
    scope = mh.runner({"LARECOMP_APP_MEMORY_MB": "6336"})
    scope["_mh_host"] = lambda stock: mh.test_host(stock)[:2]
    scope["LAYERS"][KEY] = Path(__file__).stem
    result = scope["main"](path)
    if result:
        return result
    qa = mh.QA / value["label"]
    # Use the existing XC2 event-read and authenticated saved-party checks.
    result = center.verify(qa, {"xc2_ingredient": value[KEY]})
    print("PC02_HEAL", json.dumps(result))
    return 0


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("check", "run"))
    cli.add_argument("plan", type=Path)
    args = cli.parse_args()
    value = json.loads(args.plan.read_bytes())
    if args.mode == "check":
        print(json.dumps(preflight(value)))
    else:
        raise SystemExit(run(args.plan, value))

