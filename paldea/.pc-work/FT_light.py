"""Paldea lighting for standard world capture runners."""
import os
from pathlib import Path

import BC5_sky as profile
import za_w4_area_layer as world


def enabled(area):
    mode = os.environ.get("FT_BC", "on")
    if mode not in ("on", "off"):
        raise ValueError("FT_BC must be on or off")
    return area.startswith("p1_") and mode == "on"


def mount(value, data, *, link_readonly_assets=False):
    report = world.mount(value, data, link_readonly_assets=link_readonly_assets)
    areas = [area for area in value.get("areas") or [value["area"]] if enabled(area)]
    if areas:
        import json
        stage = world.W4_area_mount.STAGING
        combined = "areas" in value and bool(value["areas"])
        manifest = stage / ("_registry-all/registry-all.json" if combined else
                            value["area"] + "/overlay/overlay-manifest.json")
        registry = Path(data) / json.loads(manifest.read_bytes())["registry_file"]
        romfs = next(parent for parent in registry.parents if parent.name == "romfs")
        body = registry.read_bytes()
        for area in areas:
            body = profile.registry_with_light(body, area)
        target = romfs / profile.LIGHT_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(profile.inputs())
        registry.write_bytes(body)
    return report
