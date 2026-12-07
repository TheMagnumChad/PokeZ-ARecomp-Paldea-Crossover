"""Mount only in the private FW replay copy created by the hidden QA runner."""
from pathlib import Path
import json
import sys
from EG_star_data import OUT


def mount(value, data):
    from W4_area_import import STAGING
    from W17_w12_02 import mount_w12
    from FA_w16_run import ez_only
    from DN_terarium import atomic_file
    from W4_streamed_world import root_scene
    import za_w4_area_layer as w4

    stage = OUT.parents[2]/"chatgpt/FW/segin"
    if value != json.loads((stage/"control.json").read_bytes())["w4_area_ingredient"]:
        raise ValueError("Unexpected Segin travel route")
    report = w4.mount(value, data, link_readonly_assets=True)
    mount_w12(data)
    ez_only(data)
    world = json.loads((STAGING/"p1_wrld/overlay/overlay-manifest.json").read_bytes())
    files = {r["logical_path"]:r["relative_file"] for r in world["files"]}
    root = world["scene"]
    links = ["../p1_wrld/sub_scene/p1_wrld_zone_/p1_wrld_zone.trscn",
             "../p1_wrld/sub_scene/p1_wrld_fws_npc_/p1_wrld_fws_npc.trscn",
             "../p1_wrld/sub_scene/p1_wrld_fws_npc/t1_place_npc_object_/t1_place_npc_object.trscn"]
    for key in (root, root.removesuffix(".trscn")+"_0.trscn"):
        target = data/files[key]
        atomic_file(target, root_scene(target.read_bytes(), links))
    for source in (stage/"romfs").rglob("*"):
        if source.is_file():
            key = source.relative_to(stage/"romfs").as_posix()
            target = data/files[key] if key in files else data/"mods/fw/romfs"/key
            atomic_file(target, source.read_bytes())
    return report


if __name__ == "__main__":
    import run_unified_za_qa as qa
    qa.LAYERS["w4_area_ingredient"] = "FW_run"
    raise SystemExit(qa.main(sys.argv[1]))
