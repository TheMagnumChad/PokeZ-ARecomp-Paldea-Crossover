"""Generate lead-only Travel Spots surveys with no Fly confirmation."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from XG_cabo_list_a03 import evidence
from XG_travel_all_unlock import SEED, qa

cabo, mh = qa.cabo, qa.mh
OUT = qa.check.OUT
LABELS = ("xg-fly-survey-a01", "xg-fly-survey-a02")


def overlay(value, romfs):
    assert value == {"layer": cabo.LAYER.name}
    manifest = qa.read_json(qa.LAYER / "layer.json")
    for name, proof in manifest["files"].items():
        raw = (qa.LAYER / "romfs" / name).read_bytes()
        assert (len(raw), sha256(raw).hexdigest()) == (proof["bytes"], proof["sha256"])
        target = Path(romfs) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(raw)


def controls(label):
    assert label in LABELS
    setup = ["900:A:10", "1850:PLUS:10", "2080:Y:10"]
    hold = []
    taps = range(2280, 2280 + 16 * 60, 60)
    captures = [2220]
    if label == LABELS[1]:
        hold = ["2280:DOWN:150"]
        captures.append(2470)
        taps = range(2520, 2520 + 16 * 60, 60)
    captures.extend(f + 40 for f in taps)
    close = taps[-1] + 90
    if label == LABELS[0]:
        captures.append(close + 100)
    return {"label": label, "shared_build": True, "candidate_layers": ["xg-fly-03"],
            "supplied_save_seed": SEED, "trace_reads": True, "render_at_1x": True,
            "input": ",".join([*setup, *hold, *(f"{f}:DOWN:10" for f in taps),
                               f"{close}:B:10", f"{close+45}:B:10"]),
            "capture_frames": captures, "stop_frame": close + 130,
            "xg_cabo_ingredient": {"layer": cabo.LAYER.name}}


def generate():
    for label in LABELS:
        assert not (mh.QA / label).exists()
        assert not any((mh.PRIVATE / "runs" / run).exists() for run in (label, "paldea-unified-za-" + label))
        plan = controls(label)
        qa.check.preflight(plan)
        with TemporaryDirectory(prefix="xg-survey-preflight-", dir=OUT) as scratch:
            overlay(plan["xg_cabo_ingredient"], Path(scratch))
            assert len([p for p in Path(scratch).rglob("*") if p.is_file()]) == 4
        path = OUT / (label + ".json")
        purpose = ("Travel Spots at f02220, then one Down every 60 frames for rows 1-16 with a capture after each."
                   if label == LABELS[0] else
                   "Travel Spots at f02220, then Down held f02280-f02429 and captured at f02470, then 16 individual Down taps to survey subsequent rows.")
        job = {"label": label, "purpose": purpose + " Read selected labels, scroll position and stock donor card; no custom card textures or travel.",
               "cwd": Path(__file__).resolve().parent.as_posix(), "timeout_seconds": 3600,
               "command": [Path(sys.executable).as_posix(), "-B", Path(__file__).resolve().as_posix(), path.as_posix()],
               "env": {"VP_TEST_HOST": cabo.HOST, "LARECOMP_QA_WALL_S": "1500", "SR_FAST_STAGE": "1"}}
        for filename, body in ((path, plan), (OUT / (label + "-spec.json"), job)):
            assert len(str(filename)) < 260
            with filename.open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(body, indent=2) + "\n")


def replay(path):
    plan = json.loads(path.read_bytes())
    label = plan["label"]
    assert plan == controls(label) and os.environ.get("VP_TEST_HOST") == cabo.HOST
    assert not os.environ.get("LARECOMP_APP_MEMORY_MB")
    assert cabo.smoke.host_pin("mh-70", cabo.BUILD_RUN) is not None
    scope = mh.runner({"LARECOMP_SP_MAP": "1", "LARECOMP_SN_FLY": "1"})
    scope["_mh_host"] = lambda stock: mh.test_host(stock)[:2]
    scope["LAYERS"]["xg_cabo_ingredient"] = Path(__file__).stem
    code = scope["main"](path)
    if code:
        return code
    frames = plan["capture_frames"]
    if label == LABELS[0]:
        frames = frames[:-1]
    directory = mh.QA / label / "data/build/frames"
    captures = [directory / f"frame_{n:05}.png" for n in frames]
    for i in range(0, len(captures), 6):
        rows, _ = evidence(captures[i:i + 6])
        assert all(row["menu"] == 1 for row in rows), f"Travel Spots missing in survey batch {i}"
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 1:
        generate()
    else:
        raise SystemExit(replay(Path(sys.argv[1])))
