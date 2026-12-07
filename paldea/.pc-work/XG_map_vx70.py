"""Lead-only XG shared map replay using the released WI5 build of mh-70."""
import json
import os
from pathlib import Path
import re
import sys

import MH_smoke as smoke
from XG_shared import LAYERS, atlas, mh, plan_for

HOST = "za-mh-70"
BUILD_RUN = "wi5-build"
LABEL = "xg-map-vx70"


def run(path):
    plan = dict(plan_for("map"), label=LABEL)
    mh.require(os.environ.get("VP_TEST_HOST") == HOST and json.loads(path.read_bytes()) == plan,
               "Expected the XG map plan and explicitly pinned mh-70 host")
    mh.require(smoke.host_pin("mh-70", BUILD_RUN) is not None, "Released WI5 host receipt missing")

    def select_host(stock):
        exe, digest, _ = mh.test_host(stock)
        return exe, digest

    atlas_root = atlas.REFERENCE_OUT / atlas.MAP_DIR
    env = {
        "LARECOMP_SP_MAP": "1", "LARECOMP_SN_FLY": "1",
        "LARECOMP_QA_MAP_REGION_RENDER": "1", "LARECOMP_ZA_MAP_REGION_PAD": "1",
        "LARECOMP_QA_POCO_MAP_LIVE_PLAYER": "1", "LARECOMP_QA_POCO_MAP_DRAW": "1",
    }
    for region in ("lumiose", "paldea"):
        asset = atlas_root / f"{region}.bc1"
        mh.require(asset.is_file(), f"Missing map atlas: {asset}")
        env[f"LARECOMP_QA_MAP_ATLAS_{region.upper()}"] = str(asset)
    scope = mh.runner(env)
    scope["_mh_host"] = select_host
    mh.require(scope["main"](path) == 0, "XG shared map replay failed")

    out = mh.QA / LABEL
    pin = json.loads((out / "vp-shared.json").read_bytes())
    mh.require(pin["candidates"]["layers"] == LAYERS, "XG candidate was not pinned")
    log = (out / "game.log").read_text(encoding="utf-8", errors="replace")
    mh.require("[sn-fly] installed 1 mode=apply" in log, "Fly flag consumer inactive")
    mh.require(re.search(r"\[qa-map-region-render\].*field=1 viewed=1 status=bound", log), "Paldea atlas inactive")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
