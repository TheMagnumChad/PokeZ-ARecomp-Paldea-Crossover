"""Generate four lead-only views of the same four-page map cycle."""
import json
import os
from pathlib import Path
import re
import sys

import TC_map_atlas as atlas
import XG_cabo_list_a05 as check

cabo = check.prior.cabo
mh = cabo.mh
OUT = check.OUT
PAGES = ("lumiose", "paldea", "kitakami", "blueberry")
ROOT = atlas.REFERENCE_OUT / atlas.MAP_DIR
TAPS = (2250, 2550, 2850, 3150)


def plans(page):
    phase = PAGES.index(page) or 4
    taps = TAPS[:phase]
    frame = taps[-1] + 160
    seq = ["900:A:10", "1850:PLUS:10", *(f"{t}:L:10" for t in taps), f"{frame+70}:B:10"]
    label = "xg-map-" + page[:3] + "-a01"
    return {"label": label, "shared_build": True, "candidate_layers": ["xg-fly-03"],
            "supplied_save_seed": check.SEED, "render_at_1x": True, "trace_reads": True,
            "input": ",".join(seq), "capture_frames": [frame], "stop_frame": frame+130}


def generate():
    assert atlas.check(atlas.REFERENCE_OUT) == 4
    for page in PAGES:
        plan = plans(page)
        label = plan["label"]
        assert not (mh.QA / label).exists()
        assert not any((mh.PRIVATE / "runs" / name).exists() for name in (label, "paldea-unified-za-" + label))
        check.preflight(dict(plan, xg_cabo_ingredient={"layer": cabo.LAYER.name}))
        path = OUT / (label + ".json")
        frame, = plan["capture_frames"]
        job = {"label": label, "purpose": f"f{frame:05}: {page.title()} page after cycling from Lumiose. "
               "Review atlas image and any legacy pins, useful map extent, cropping or misplaced world marker.",
               "cwd": Path(__file__).resolve().parent.as_posix(), "timeout_seconds": 3600,
               "command": [Path(sys.executable).as_posix(), "-B", Path(__file__).resolve().as_posix(), page, path.as_posix()],
               "env": {"VP_TEST_HOST": cabo.HOST, "LARECOMP_QA_WALL_S": "1500", "SR_FAST_STAGE": "1"}}
        for p, value in ((path, plan), (OUT / (label + "-spec.json"), job)):
            assert len(str(p)) < 260
            with p.open("x", encoding="utf-8") as f:
                f.write(json.dumps(value, indent=2) + "\n")


def replay(page, path):
    plan = json.loads(path.read_bytes())
    assert plan == plans(page) and os.environ.get("VP_TEST_HOST") == cabo.HOST
    assert cabo.smoke.host_pin("mh-70", cabo.BUILD_RUN) is not None
    env = {"LARECOMP_SP_MAP": "1", "LARECOMP_QA_MAP_REGION_RENDER": "1", "LARECOMP_ZA_MAP_REGION_PAD": "1",
           "LARECOMP_QA_POCO_MAP_LIVE_PLAYER": "1", "LARECOMP_QA_POCO_MAP_DRAW": "1"}
    env.update({f"LARECOMP_QA_MAP_ATLAS_{region.upper()}": str(ROOT / f"{region}.bc1") for region in PAGES})
    scope = mh.runner(env)
    scope["_mh_host"] = lambda stock: mh.test_host(stock)[:2]
    code = scope["main"](path)
    if code:
        return code
    log = (mh.QA / plan["label"] / "game.log").read_text(encoding="utf-8", errors="replace")
    expected = PAGES.index(page)
    frame, = plan["capture_frames"]
    matches = re.findall(r"^\[qa-map-region-render\] (\d+) field=0 viewed=(\d+) status=(\w+)", log, re.M)
    assert any(frame-110 <= int(n) <= frame+50 and int(view) == expected
               and (status == "bound" or expected == 0 and status == "stock")
               for n, view, status in matches), "No matching page bound in the capture window"
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 1:
        generate()
    else:
        raise SystemExit(replay(sys.argv[1], Path(sys.argv[2])))
