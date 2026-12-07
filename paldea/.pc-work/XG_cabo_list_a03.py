"""Run the Cabo Poco replay and require evidence of selection and travel."""
import json
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image

import XG_cabo_list as cabo
import za_poco_travel_label_visual as visual

LABEL = "xg-cabo-list-a03"


def evidence(frames):
    with patch.object(visual, "OCR", visual.OCR.replace(r"\bPoco\s+Path\b", r"\bCabo\s+Poco\b")):
        rows = visual.ocr_label_rows(frames)
    with Image.open(frames[0]) as img:
        pixels = np.asarray(img.convert("RGB").resize((960, 540), Image.Resampling.LANCZOS))
    bright = [float((pixels[y-8:y+19, 20:210].min(axis=2) > 228).mean())
              for y in range(144, 403, 42)]
    selected = [i for i, score in enumerate(bright) if score > .65]
    return rows, selected


def replay(path):
    plan = json.loads(path.read_bytes())
    assert plan["label"] == LABEL and plan["supplied_save_seed"] == "vq-bis-b-01"
    assert os.environ.get("VP_TEST_HOST") == cabo.HOST
    assert cabo.smoke.host_pin("mh-70", cabo.BUILD_RUN) is not None
    scope = cabo.mh.runner({"LARECOMP_SP_MAP": "1"})
    scope["_mh_host"] = lambda stock: cabo.mh.test_host(stock)[:2]
    scope["LAYERS"]["xg_cabo_ingredient"] = "XG_cabo_list"
    code = scope["main"](path)
    if code:
        return code

    run = cabo.mh.QA / LABEL
    folder = run / "data" / "build" / "frames"
    frames = [folder / f"frame_{frame:05}.png" for frame in (2330, 3950, 4500)]
    rows, selected = evidence(frames)
    menu = rows[0]
    assert (menu["menu"] == 1 and len(selected) == 1 and menu["poco"] == selected
            and len(menu["gare"]) == 1 and menu["gare"] != selected), (menu, selected)
    assert all(row["menu"] == 0 for row in rows[1:]), "Travel Spots remained open"
    log = (run / "game.log").read_text(encoding="utf-8", errors="replace")
    assert re.search(r"^\[sp-map-world\] world=1 .*p1_wrlv", log, re.M), "No Paldea world transition"
    return 0


if __name__ == "__main__":
    raise SystemExit(replay(Path(sys.argv[1])))
