"""Mount the original GR town route and apply BC5 to its private QA registry."""
import json
import os
import sys
from pathlib import Path

import DT_town_npcs as dt
import DX_town_pokemon as dx
import FT_light as light
import run_unified_za_qa as qa

MOUNTS = {"dt_town_ingredient": dt.mount, "dx_town_ingredient": dx.mount}


def mount_town(value, data):
    if key == "w4_area_ingredient":
        return light.mount(value, data, link_readonly_assets=True)
    report = MOUNTS[key](value, data)
    area = value["area"]
    manifest = light.world.W4_area_mount.STAGING / area / "overlay/overlay-manifest.json"
    registry = Path(data) / json.loads(manifest.read_bytes())["registry_file"]
    romfs = next(parent for parent in registry.parents if parent.name == "romfs")
    target = romfs / light.profile.LIGHT_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(light.profile.inputs())
    temp = registry.with_suffix(".gr-tmp")
    with temp.open("xb") as stream:
        stream.write(light.profile.registry_with_light(registry.read_bytes(), area))
    temp.replace(registry)
    return report


def mount(value, data):
    report = mount_town(value, data)
    for folder, _, files in os.walk(data):
        for name in files:
            path = os.path.abspath(os.path.join(folder, name))
            if len(path.encode("utf-16-le")) // 2 >= 260:
                raise ValueError(f"Mounted path exceeds 259 characters: {path}")
    return report


if __name__ == "__main__":
    plan = Path(sys.argv[1])
    control = json.loads(plan.read_bytes())
    key, = (name for name in (*MOUNTS, "w4_area_ingredient") if name in control)
    qa.LAYERS[key] = "__main__"
    raise SystemExit(qa.main(str(plan)))

