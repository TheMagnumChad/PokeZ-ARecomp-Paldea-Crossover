"""Paired Cabo Poco label bank and a replay-only mainland arrival."""
import json
import os
from pathlib import Path
import re
import sys

import XG_cabo_list as cabo
from XG_cabo_list_a03 import evidence
from XD_klawf import arrival, served
from SP_qa import CASES

LABEL = "xg-cabo-list-a04"
SEED = "xg-bis-b-day-01"


def pair(dat, tbl):
    labels, entries = cabo.geometry(dat, tbl, cabo.SENTINEL)
    i = [name for name, _ in labels].index(cabo.BUILDING_KEY)
    offset, units, _ = entries[i]
    old = cabo.crypt(cabo.record(dat, entries[i])[1], i)
    before = "Poco Path\0".encode("utf-16-le")
    after = "Cabo Poco\0".encode("utf-16-le")
    assert old == before and len(after) == units * 2
    at = 16 + offset
    updated = dat[:at] + cabo.crypt(after, i) + dat[at + len(after):]
    assert len(updated) == len(dat)
    assert cabo.geometry(updated, tbl, cabo.SENTINEL) == (labels, entries)
    assert cabo.crypt(cabo.record(updated, entries[i])[1], i) == after
    return {cabo.DAT: updated, cabo.TBL: tbl}


def overlay(value, romfs):
    assert value == {"layer": cabo.LAYER.name}
    raw = served(romfs, cabo.jump.PATH)
    buildings = served(romfs, cabo.building.MAP_BUILDING)
    cabo.check_routes(raw, buildings)
    files = pair(served(romfs, cabo.DAT), served(romfs, cabo.TBL))
    files[cabo.jump.PATH] = arrival(raw, CASES["paldea"][2])
    cabo.check_routes(files[cabo.jump.PATH], buildings)
    for name, body in files.items():
        path = Path(romfs) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(body)


def replay(path):
    plan = json.loads(path.read_bytes())
    assert plan["label"] == LABEL and plan["supplied_save_seed"] == SEED
    assert os.environ.get("VP_TEST_HOST") == cabo.HOST
    assert cabo.smoke.host_pin("mh-70", cabo.BUILD_RUN) is not None
    scope = cabo.mh.runner({"LARECOMP_SP_MAP": "1"})
    scope["_mh_host"] = lambda stock: cabo.mh.test_host(stock)[:2]
    scope["LAYERS"]["xg_cabo_ingredient"] = Path(__file__).stem
    code = scope["main"](path)
    if code:
        return code
    run = cabo.mh.QA / LABEL
    folder = run / "data" / "build" / "frames"
    rows, selected = evidence([folder / f"frame_{n:05}.png" for n in (2330, 3950, 4500)])
    menu = rows[0]
    assert (menu["menu"] == 1 and len(selected) == 1 and menu["poco"] == selected
            and len(menu["gare"]) == 1 and menu["gare"] != selected), (menu, selected)
    assert all(row["menu"] == 0 for row in rows[1:]), "Travel Spots remained open"
    log = (run / "game.log").read_text(encoding="utf-8", errors="replace")
    assert re.search(r"^\[sp-map-world\] world=1 .*p1_wrlv", log, re.M), "No Paldea world transition"
    assert not re.search(r"^\[sp-map-world\] world=0 ", log.split("[sp-map-world] world=1", 1)[1], re.M),         "Travel returned to Lumiose"
    return 0


if __name__ == "__main__":
    raise SystemExit(replay(Path(sys.argv[1])))
