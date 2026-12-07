"""Generate the two lead-only Casseroya floor comparison specs."""
import json
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import XG_cabo_list_a05 as seed
import XG_travel_all_qa as allfly
from XG_arrival_xu import OUT as HEIGHTS, P, read

prior = seed.prior
cabo = prior.cabo
LABELS = ("xg-fall-floor-a01", "xg-fall-base-a01")


def point(label):
    assert label in LABELS
    root = HEIGHTS if label == LABELS[0] else P / "xg-travel-all-01"
    row, = [r for r in read(root / "travel.json")["rows"] if r["id"] == "area18_scenicspots_01"]
    return tuple(row["runtime_arrival_xyz"])


def mount(label, value, romfs):
    real = prior.overlay
    with patch.dict(prior.CASES, paldea=("p1_wrlv", 1, point(label))):
        real(value, romfs)
    lift = read(allfly.LIFT / "wh-overlay.json")
    for name, proof in lift["variants"]["plus2g"].items():
        raw = (allfly.LIFT / "plus2g/romfs" / name).read_bytes()
        assert (len(raw), sha256(raw).hexdigest()) == (proof["bytes"], proof["sha256"])
        p = Path(romfs) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as out:
            out.write(raw)


def generate():
    old = seed.OUT / "xg-cabo-list-a05"
    original = read(old.with_suffix(".json"))
    template = read(old.with_name(old.name + "-spec.json"))
    assert point(LABELS[0])[0::2] == point(LABELS[1])[0::2]
    assert point(LABELS[0])[1] < point(LABELS[1])[1]
    for label in LABELS:
        assert not (cabo.mh.QA / label).exists() and not (P / "runs" / label).exists()
        plan = dict(original, label=label)
        seed.preflight(plan)
        pinned = read(cabo.mh.QA / "xg-cabo-list-a03/vp-shared.json")
        base = Path(pinned["candidates"]["entry"]) / "romfs"
        with TemporaryDirectory(prefix="xg-floor-preflight-", dir=seed.OUT) as tmp:
            with patch.object(prior, "served", side_effect=lambda _, member: (base / member).read_bytes()):
                mount(label, plan["xg_cabo_ingredient"], Path(tmp))
        control = seed.OUT / (label + ".json")
        description = "stock-clearance correction" if label == LABELS[0] else "unchanged arrival Y control"
        purpose = f"Casseroya Falls {description}; f02330 select the Cabo test entry, f03950/f04500 compare fall, floor contact and return."
        env = dict(template["env"], LARECOMP_APP_MEMORY_MB="5333")
        job = dict(template, label=label, purpose=purpose, env=env)
        job["command"] = [*template["command"][:-2], Path(__file__).resolve().as_posix(), control.as_posix()]
        for file, value in ((control, plan), (seed.OUT / (label + "-spec.json"), job)):
            with file.open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(value, indent=2) + "\n")


def run(path):
    label = read(path)["label"]
    # The original replay registers a04's module by name. Substitute only its
    # runner-local mount and memory setting; retain admission and visual gates.
    runner = cabo.mh.runner

    def scoped(env):
        scope = runner(dict(env, LARECOMP_APP_MEMORY_MB="5333"))
        original = scope["import_module"]
        from types import SimpleNamespace
        scope["import_module"] = lambda name: (
            SimpleNamespace(overlay=lambda v, r: mount(label, v, r))
            if name == prior.__name__ else original(name))
        return scope

    with patch.object(cabo.mh, "runner", scoped), patch.multiple(prior, LABEL=label, SEED=seed.SEED):
        return prior.replay(path)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        generate()
    else:
        raise SystemExit(run(Path(sys.argv[1])))
