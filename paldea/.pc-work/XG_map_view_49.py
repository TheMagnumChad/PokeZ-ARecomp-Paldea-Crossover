"""Lead-only Paldea map rectangle probe, using the existing map QA host setup."""
import json
import os
from pathlib import Path
import re
import sys

import XG_region_map_qa as base


def replay(path):
    plan = json.loads(path.read_bytes())
    if os.environ.get("VP_TEST_HOST") != base.cabo.HOST:
        raise ValueError("Use the Paldea page probe host")
    if base.cabo.smoke.host_pin("mh-70", base.cabo.BUILD_RUN) is None:
        raise ValueError("Missing Paldea page host pin")
    env = {
        "LARECOMP_SP_MAP": "1", "LARECOMP_QA_MAP_REGION_RENDER": "1",
        "LARECOMP_ZA_MAP_REGION_PAD": "1", "LARECOMP_QA_POCO_MAP_LIVE_PLAYER": "1",
        "LARECOMP_QA_POCO_MAP_DRAW": "1",
    }
    env.update({f"LARECOMP_QA_MAP_ATLAS_{region.upper()}": str(base.ROOT / f"{region}.bc1")
                for region in base.PAGES})
    scope = base.mh.runner(env)
    scope["_mh_host"] = lambda stock: base.mh.test_host(stock)[:2]
    code = scope["main"](path)
    if code:
        return code
    log = base.mh.QA / plan["label"] / "game.log"
    qualified = re.compile(r"^\[qa-map-region-render\] (\d+) .*\bviewed=1 status=bound\b.*\brect=")
    baseline = plan["capture_frames"][0]
    with log.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            found = qualified.match(line)
            if found and abs(int(found[1]) - baseline) <= 50:
                return 0
    raise ValueError("No qualified Paldea rectangle near the baseline capture")


if __name__ == "__main__":
    raise SystemExit(replay(Path(sys.argv[1])))
