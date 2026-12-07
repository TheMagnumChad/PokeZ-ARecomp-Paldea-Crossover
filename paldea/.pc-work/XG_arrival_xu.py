"""Audit each Paldea landing against XU's existing world collider index."""
from collections import Counter
import csv
import json
from pathlib import Path

import numpy as np
import XU_ground as xu
import XU_npc_heights as npc
import XU_court_heights as geometry

P = npc.PRIV
TEMP = Path("D:/Games/Paldea/temp/xg")
OUT = P / "xg-travel-all-03"


def read(path):
    return json.loads(path.read_bytes())


def provenance(x, z, y):
    keys, lo, hi = xu._index()
    hit = (lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 2] <= z) & (hi[:, 2] >= z)
    hit &= (lo[:, 1] <= y + .002) & (hi[:, 1] >= y - .002)
    names = []
    for i in np.flatnonzero(hit):
        key = keys[i]
        if key not in xu._TRIS:
            xu._TRIS[key] = geometry.col_tris(Path(key))
        t = xu._TRIS[key]
        t = t[(t[..., 0].min(1) <= x) & (t[..., 0].max(1) >= x)
              & (t[..., 2].min(1) <= z) & (t[..., 2].max(1) >= z)]
        for tri in t:
            h = geometry.top([tri], x, z)
            if h is not None and abs(h - y) <= .001:
                names.append(key)
                break
    if not names:
        return "", ""
    terrain = [n for n in names if "/paldea_scene/p1_" in n.lower()]
    other = sorted(set(names) - set(terrain))
    return ("model or other scene" if other else "terrain block", Path((other or terrain)[0]).name)


def audit():
    assert npc.INDEX == xu.INDEX and xu.INDEX.is_file()
    path = TEMP / "arrival-heights.tsv"
    with path.open(encoding="utf-8", newline="") as stream:
        before = {r["row_id"]: r for r in csv.DictReader(stream, delimiter="\t")}
    base = read(P / "xg-travel-all-01/travel.json")
    reviewed = []
    for r in base["rows"]:
        if r["visibility"] == "hide":
            continue
        x, y, z = r["runtime_arrival_xyz"]
        authored = r["sv_arrival_xyz"][1]
        floor, status = xu.snap(x, z, authored)
        typ, collider = provenance(x, z, floor) if status == "collider" else ("", "")
        gap = round(y - floor, 6) if status == "collider" else None
        verdict = "no reliable floor" if gap is None else "underground" if gap < -.05 else "above floor" if gap > .05 else "within 5 cm"
        r["ground_audit"] = {"collider_y": floor if gap is not None else None, "collider_type": typ,
                             "collider": collider, "source_height_y": before[r["id"]]["heightfield_y"],
                             "gap_m": gap, "verdict": verdict, "snap_status": status}
        if gap is None:
            r["visibility"] = "hide"
        reviewed.append({"row_id": r["id"], "name": r["name"], "tile": r["tile"], "arrival_y": y,
                         "sv_arrival_y": authored, "terrain_y": before[r["id"]]["heightfield_y"], **r["ground_audit"]})
    assert len(reviewed) == 68
    OUT.mkdir()
    base["counts"] = dict(Counter(r["visibility"] for r in base["rows"]))
    base["mounted"] = False
    base["stock_clearance_m"] = None
    (OUT / "travel.json").write_text(json.dumps(base, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Keep the first audit available for comparison by publishing a new filename.
    for name, rows in (("arrival-heights-xu.tsv", reviewed),
                       ("arrival-problems-xu.tsv", [r for r in reviewed if r["verdict"] != "within 5 cm"])):
        with (TEMP / name).open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(reviewed[0]), delimiter="\t")
            writer.writeheader()
            writer.writerows(rows)
    print(dict(Counter(r["verdict"] for r in reviewed)))


if __name__ == "__main__":
    audit()
