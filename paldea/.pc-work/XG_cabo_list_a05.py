"""Generate the a05 replay and check the core runner's seed admission offline."""
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from textwrap import dedent
from unittest.mock import patch

import XG_cabo_list_a04 as prior

LABEL = "xg-cabo-list-a05"
SEED = "vq-bis-b-01"
OUT = Path("D:/Games/Paldea/temp/xg-shared")


def preflight(control):
    mh = prior.cabo.mh
    helper = mh.PRIVATE.parent / "mailbox/run_za_judge_observation.py"
    source = helper.read_text(encoding="utf-8")
    bindings = {}
    exec(compile(source[:source.index("\nresume=OUT.exists()")], str(helper), "exec"), bindings)
    text = mh.ENTRY.read_text(encoding="utf-8")
    begin = text.index("    supplied_seed = control.get('supplied_save_seed')")
    end = text.index("\n    if wild_key:", begin)
    seed_code = compile("\n" * text.count("\n", 0, begin) + dedent(text[begin:end]), str(mh.ENTRY), "exec")
    with TemporaryDirectory(prefix="xg-a05-preflight-", dir=OUT) as temp:
        scratch = Path(temp)
        exec(seed_code, dict(control=control, qa=mh.QA, label=control["label"], out=scratch,
                             sha256=mh.digest, re=re, shutil=shutil, json=json, bindings=bindings))
        assert (scratch / "save/save_0/main").is_file()

        pin_path = mh.QA / "xg-cabo-list-a03/vp-shared.json"
        pin = json.loads(pin_path.read_bytes())
        assert pin["candidates"]["layers"] == control["candidate_layers"]
        root = Path(pin["candidates"]["entry"]) / "romfs"
        with patch.object(prior, "served", side_effect=lambda _, name: (root / name).read_bytes()):
            prior.overlay(control["xg_cabo_ingredient"], scratch / "romfs")


def generate():
    old = OUT / "xg-cabo-list-a04"
    plan = json.loads(old.with_suffix(".json").read_bytes())
    job = json.loads(old.with_name(old.name + "-spec.json").read_bytes())
    plan.update(label=LABEL, supplied_save_seed=SEED)
    mh = prior.cabo.mh
    assert len(LABEL) == len(old.name)
    for path in (mh.QA / LABEL, mh.PRIVATE / "runs" / LABEL,
                 mh.PRIVATE / "runs" / ("paldea-unified-za-" + LABEL)):
        assert not path.exists(), path
    preflight(plan)
    control = OUT / (LABEL + ".json")
    job.update(label=LABEL, purpose="f02330 Cabo Poco selected with separate Gare de Lumiose; f03950 and f04500 show grounded Paldea arrival without Lumiose return.")
    job["command"][-2:] = [Path(__file__).resolve().as_posix(), control.as_posix()]
    for path, body in ((control, plan), (OUT / (LABEL + "-spec.json"), job)):
        with path.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(body, indent=2) + "\n")
    print("a05 runner seed assertions and overlay preflight passed")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        generate()
    elif sys.argv[1] == "--check":
        preflight(json.loads(Path(sys.argv[2]).read_bytes()))
    else:
        with patch.multiple(prior, LABEL=LABEL, SEED=SEED):
            raise SystemExit(prior.replay(Path(sys.argv[1])))
