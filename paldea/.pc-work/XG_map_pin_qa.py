"""Static preflight and future host-gated Paldea destination-pin capture."""
import json
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

import XG_map_pins as source
import XG_region_map_qa as maps

LABEL = "xg-map-pal-a02"
LAYER = source.P / "xg-map-pins-paldea-01"
OUT = maps.OUT


def plan():
    return dict(maps.plans("paldea"), label=LABEL)


def validate_data():
    pins = (LAYER / "pins.json").read_bytes()
    manifest = source.read(LAYER / "manifest.json")
    assert source.bb.digest(pins) == manifest["files"]["pins.json"]
    rows = json.loads(pins)["pins"]
    assert len(rows) == 66 and all(not row["hidden"] and row["viewed_page"] == 1 for row in rows)


def generate():
    assert not (maps.mh.QA / LABEL).exists()
    assert not (maps.mh.PRIVATE / "runs" / LABEL).exists()
    validate_data()
    assert maps.atlas.check(maps.atlas.REFERENCE_OUT) == 4
    control = plan()
    maps.check.preflight(dict(control, xg_cabo_ingredient={"layer": maps.cabo.LAYER.name}))
    old = source.read(OUT / "xg-map-pal-a01-spec.json")
    p = OUT / (LABEL + ".json")
    old.update(label=LABEL, purpose="f02410 Paldea with distinct safe destination pins on SV map anchors, no displaced Lumiose player marker. Requires VX destination-pin consumer.")
    old["command"][-3:] = [Path(__file__).resolve().as_posix(), p.as_posix()]
    for path, value in ((p, control), (OUT / (LABEL + "-spec.json"), old)):
        with path.open("x", encoding="utf-8") as file:
            file.write(json.dumps(value, indent=2) + "\n")


def replay(path):
    assert source.read(path) == plan()
    validate_data()
    name = os.environ["VP_TEST_HOST"]
    assert re.fullmatch(r"za-mh-\d+", name)
    host = maps.mh.PRIVATE / name
    if not (host / "xg-destination-pins-v1").is_file():
        raise ValueError("Candidate host has no XG destination-pin consumer; refusing a false-positive capture")
    job = os.environ["XG_PINS_BUILD_RUN"]
    assert maps.cabo.smoke.host_pin(name.removeprefix("za-"), job) is not None
    original = maps.mh.runner
    with patch.object(maps, "plans", lambda _: plan()), patch.object(maps.cabo, "HOST", name), patch.object(
            maps.mh, "runner", lambda env: original(dict(env, LARECOMP_XG_DESTINATION_PINS=str(LAYER / "pins.json")))):
        result = maps.replay("paldea", path)
    if result:
        return result
    log = (maps.mh.QA / LABEL / "game.log").read_text(encoding="utf-8", errors="replace")
    assert re.search(r"^\[xg-destination-pins\] f(23\d\d|24\d\d) page=1 drawn=[1-9]\d*\b", log, re.M)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 1:
        generate()
    else:
        raise SystemExit(replay(Path(sys.argv[1])))
