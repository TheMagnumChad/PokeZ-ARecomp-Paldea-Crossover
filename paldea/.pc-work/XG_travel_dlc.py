"""Export reviewed DLC and Area Zero Fly rows without mounting assets."""
from hashlib import sha256
import json
from pathlib import Path

import BB_stage as bb
import SN_stage as sn
import sv_source as sv
from W9_flat import Schema

PRIVATE = sn.PRIVATE
DEST = PRIVATE / "xg-travel-dlc-01"
BASE = PRIVATE / "xg-travel-all-01/travel.json"


def build():
    rows = json.loads(BASE.read_bytes())["rows"]
    out = [dict(r) for r in rows if r["region"] in ("kitakami", "blueberry") or r["id"] == "FLY_12"]
    layer = sv.compass()
    stem = bb.STEMS[0]
    edited = layer.read(stem + ".bin")
    paths = [stem + ".bfbs", stem + ".bin"]
    original = bb.resolve(paths, limit=64 << 20)
    schema = Schema(original[paths[0]][1])
    base = {r["ID"]: r for r in schema.decode(original[paths[1]][1])["values"]}
    compass = {r["ID"]: r for r in schema.decode(edited)["values"]}
    changed_ids = {k for k in base.keys() | compass.keys() if base.get(k) != compass.get(k)}
    assert not changed_ids.intersection(r["id"] for r in out)
    for r in out:
        r["visibility"] = "hide"
        if r["id"] == "FLY_12":
            r["region"] = "area_zero"
            assert r["enable_flag"] == compass["FLY_12"]["enableFlyFlagStr"]
            assert r["reveal_flag"] == compass["FLY_12"]["releasePointFlagStr"]
    assert not sn.check_rows(out)
    assert {k: sum(r["region"] == k for r in out) for k in ("kitakami", "blueberry", "area_zero")} == {
        "kitakami": 11, "blueberry": 17, "area_zero": 1}
    DEST.mkdir()
    (DEST / "rows.json").write_bytes(sn.enc({"rows": out, "mounted": False, "compass": {
        "input": stem + ".bin", "sha256": sha256(edited).hexdigest(),
        "intersecting_icon_edits": sorted(changed_ids.intersection(r["id"] for r in out)),
        "scope": "Applied Violet fixture manifest has no changed DLC icon, cursor, landing, or Fly label member."}}))


if __name__ == "__main__":
    build()
