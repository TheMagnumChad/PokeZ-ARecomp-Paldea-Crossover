"""Cortondo QA variants. Compose only inside a fresh private directory at run time."""
import json
import os
from pathlib import Path
import sys
import tempfile

import FP_town
import W4V_layers as layers
import W4_area_mount
import run_unified_za_qa as qa

GROUPS = ("lod", "water", "clod", "detail", "wmat", "w4t", "w4c", "town")
DROP = {"fu-b": {"w4c"}, "fu-c": {"detail"}, "fu-d": set(GROUPS) - {"lod", "town"}}


class StagePaths:
    def __init__(self, scratch):
        self.scratch = scratch
        self.source = W4_area_mount.STAGING

    def __truediv__(self, name):
        if name == "p1_wrld":
            return self.source / name
        if name in {"p1_wrlv", "p1_wrlv.tmp", "p1_wrlv.old"}:
            return self.scratch / name
        raise ValueError(name)


def mount(value, data):
    label = os.environ["FU_LABEL"]
    if label == "fu-a":
        return FP_town.mount(value, data)
    if label == "fu-e":
        return FP_town.base_mount(value, data)
    private = Path("D:/Games/Paldea/temp")
    with tempfile.TemporaryDirectory(prefix=label, dir=private) as folder:
        paths = StagePaths(Path(folder))
        previous = layers.STAGING
        try:
            layers.STAGING = paths
            layers.compose("p1_wrld", [g for g in GROUPS if g not in DROP[label]])
            W4_area_mount.STAGING = paths
            return FP_town.mount(value, data)
        finally:
            layers.STAGING = previous
            W4_area_mount.STAGING = paths.source


if __name__ == "__main__":
    plan = Path(sys.argv[1])
    os.environ["FU_LABEL"] = json.loads(plan.read_bytes())["label"]
    qa.LAYERS["w4_area_ingredient"] = "FU_town"
    raise SystemExit(qa.main(plan))
