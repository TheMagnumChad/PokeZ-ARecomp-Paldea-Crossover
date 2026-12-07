"""Generate one lead-only Cabo Poco, Mesagoza, Levincia capture replay."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import XG_cabo_list_a05 as check
from XG_cabo_list_a04 import evidence
from XG_travel_all import OUT as LAYER, JUMP, BUILDINGS, PRIVATE, read_json
from XD_klawf import arrival

cabo = check.prior.cabo
mh = cabo.mh
LABEL = "xg-fly-all-a01"
REVIEW = check.OUT / "xg-fly-all-review.json"
LIFT = PRIVATE / "wh-overlay"
SPOTS = ("Mesagoza (South)", "Levincia (North)")
COURT = (2521.1, 27.505, -729.3)


def overlay(value, romfs):
    assert value == {"layer": cabo.LAYER.name}
    layer = read_json(LAYER / "layer.json")
    data = {}
    for member, proof in layer["files"].items():
        body = (LAYER / "romfs" / member).read_bytes()
        assert (len(body), sha256(body).hexdigest()) == (proof["bytes"], proof["sha256"])
        data[member] = body
    data[JUMP] = arrival(data[JUMP], COURT)
    cabo.check_routes(data[JUMP], data[BUILDINGS])
    lift = read_json(LIFT / "wh-overlay.json")
    for member, proof in lift["variants"]["plus2g"].items():
        body = (LIFT / "plus2g/romfs" / member).read_bytes()
        assert (len(body), sha256(body).hexdigest()) == (proof["bytes"], proof["sha256"])
        data[member] = body
    for member, body in data.items():
        path = Path(romfs) / member
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(body)


def plan_for():
    return {"label": LABEL, "shared_build": True, "candidate_layers": ["xg-fly-03"],
            "supplied_save_seed": check.SEED, "render_at_1x": True, "trace_reads": True,
            "input": "900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2680:A:10,3010:A:10",
            "capture_frames": [2330, 5100, 10600, 13100, 14800, 17100], "stop_frame": 17150,
            "xg_cabo_ingredient": {"layer": cabo.LAYER.name}}


def preflight(plan):
    check.preflight(plan)
    with TemporaryDirectory(prefix="xg-all-preflight-", dir=check.OUT) as scratch:
        overlay(plan["xg_cabo_ingredient"], Path(scratch))


def generate():
    plan = plan_for()
    assert not (mh.QA / LABEL).exists() and not (PRIVATE / "runs" / LABEL).exists()
    preflight(plan)
    control = check.OUT / (LABEL + ".json")
    spec = {
        "label": LABEL, "purpose": "Cabo Poco selected/landed f02330/f05100, Mesagoza South f10600/f13100, Levincia North f14800/f17100.",
        "cwd": Path(__file__).resolve().parent.as_posix(), "timeout_seconds": 3600,
        "command": [Path(sys.executable).as_posix(), "-B", Path(__file__).resolve().as_posix(), control.as_posix()],
        "env": {"VP_TEST_HOST": cabo.HOST, "SR_FAST_STAGE": "1", "LARECOMP_QA_WALL_S": "1500",
                "LARECOMP_APP_MEMORY_MB": "5333"},
    }
    for path, value in ((control, plan), (check.OUT / (LABEL + "-spec.json"), spec)):
        assert len(str(path)) < 260
        with path.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(value, indent=2) + "\n")


def replay(path):
    plan = read_json(path)
    assert plan == plan_for() and os.environ.get("VP_TEST_HOST") == cabo.HOST
    assert os.environ.get("LARECOMP_APP_MEMORY_MB") == "5333"
    review = read_json(REVIEW)
    for spot, opened, confirmed in zip(SPOTS, (9300, 13500), (10800, 15000), strict=True):
        actions = review[spot]
        assert isinstance(actions, list) and len(actions) <= 15
        assert all(key in ("UP", "DOWN", "LEFT", "RIGHT") for key in actions)
        moves = [f"{opened + 620 + i * 40}:{key}:8" for i, key in enumerate(actions)]
        plan["input"] += "," + ",".join([f"{opened}:PLUS:10", f"{opened+360}:Y:10", *moves,
                                         f"{confirmed}:A:10", f"{confirmed+300}:A:10"])
    assert cabo.smoke.host_pin("mh-70", cabo.BUILD_RUN) is not None
    scope = mh.runner({"LARECOMP_SP_MAP": "1", "LARECOMP_SN_FLY": "1", "LARECOMP_APP_MEMORY_MB": "5333"})
    scope["_mh_host"] = lambda stock: mh.test_host(stock)[:2]
    scope["LAYERS"]["xg_cabo_ingredient"] = Path(__file__).stem
    resolved = path.with_name(LABEL + "-resolved.json")
    resolved.write_text(json.dumps(plan), encoding="utf-8")
    code = scope["main"](resolved)
    if code:
        return code
    run = mh.QA / LABEL
    folder = run / "data/build/frames"
    rows, selected = evidence([folder / "frame_02330.png"])
    assert rows[0]["menu"] == 1 and len(selected) == 1 and rows[0]["poco"] == selected
    log = (run / "game.log").read_text(encoding="utf-8", errors="replace")
    assert re.search(r"^\[sp-map-world\] world=1 .*p1_wrlv", log, re.M)
    for key in ("pc_03", "pc_23"):
        assert re.search(rf"^\[sn-fly\] gate PLACENAME_p1_fly_{key} .* -> open", log, re.M), key
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 1:
        generate()
    else:
        raise SystemExit(replay(Path(sys.argv[1])))
