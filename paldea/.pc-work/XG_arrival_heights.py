"""Audit private travel coordinates against source height and mounted collision."""
from collections import Counter
import csv
from functools import lru_cache
import json
from pathlib import Path

import BB_stage as bb
import SP_stage as sp
import W4_area_import as terrain
import XU_court_heights as hit
from za_poco_private_destination import jump, position_bytes

P = Path("D:/Games/Paldea/pc-agent-20261114/private")
TEMP = Path("D:/Games/Paldea/temp/xg")
OUT = P / "xg-travel-all-02"
XU = P / "xu-terrain-col-02/romfs/field_graphic/paldea_scene"
SHARED = Path("D:/Games/Paldea/shared-build/current.json")


def load(path):
    return json.loads(path.read_bytes())


def stock():
    raw, _ = jump.original()
    reader = jump._Reader(memoryview(raw), jump._Budget())
    rows = [reader.table(n).child(0, required=True) for n in reader.root.vector(0, jump.ORIGINAL_COUNT, required=True)]
    return [{"key": jump.info_name(d, 0), "xyz": jump.XYZ.unpack(position_bytes(d))}
            for d in rows if jump.info_name(d, 1) == "t1"]


@lru_cache(maxsize=None)
def blocks(tile):
    tag = tile.replace("_", "")
    roots = [Path(v) / "romfs/field_graphic/paldea_scene" for v in load(SHARED)["mods"].values()]
    if tile in {"04_01", "05_01"}:
        roots.insert(0, XU)
    files = {}
    for root in roots:
        for prefix in ("p1_", "p1c"):
            for path in (root / f"{prefix}{tag}_terrain").glob("*.trcol"):
                files.setdefault(path.name, path)
    result, failures = [], []
    for path in files.values():
        try:
            triangles = hit.col_tris(path)
            if len(triangles):
                result.append(triangles)
        except (ValueError, KeyError, IndexError, AssertionError):
            failures.append(path.name)
    return result, failures, len(files)


def run():
    TEMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir()
    full = load(P / "xg-travel-all-01/travel.json")
    dlc = load(P / "xg-travel-dlc-01/rows.json")
    rows = [row for row in full["rows"] if row["visibility"] != "hide"] + dlc["rows"]
    assert len(rows) == 97
    stock_rows = stock()
    (OUT / "stock-offset.json").write_text(json.dumps({
        "stock_lumiose_landings": stock_rows, "stock_offset_m": None,
        "reason": "Stock table encodes absolute Y, no paired stock collision surface was established.",
        "provisional_clearance_m": .025}, indent=2), encoding="utf-8")
    sampled = []
    corrected = {}
    for row in rows:
        r = dict(row)
        x, y, z = row.get("runtime_arrival_xyz") or row["sv_arrival_xyz"]
        region = row["region"]
        tile = row.get("tile")
        hf = None
        col = None
        files = 0
        failures = []
        if region == "paldea":
            tile = terrain.tile_of(x, z)
        if tile and region != "area_zero":
            try:
                hf = terrain.height_at(x, z, tile=tile)
            except (ValueError, FileNotFoundError):
                hf = None
            if region == "paldea":
                tris, failures, files = blocks(tile)
                heights = [h for t in tris if (h := hit.top(t, x, z)) is not None]
                if heights:
                    col = max(heights)
        ground = col if col is not None else (hf["height"] if hf and not (hf["void"] or hf["hole"]) else None)
        gap = None if ground is None else y - ground
        if gap is None:
            verdict = "void: water or hole" if hf and hf["void"] else "no ground sample"
        else:
            verdict = "underground" if gap < 0 else "mid-air" if gap > .05 else "ok"
        holds = []
        if ground is None:
            holds.append("no_verified_ground")
        if col is None:
            holds.append("no_mounted_collider_hit")
        if region != "paldea":
            holds.append("destination_root_not_mounted")
        if hf and hf["hole"]:
            holds.append("sv_hole_requires_model_ground")
        if gap is not None and abs(gap) > 3:
            holds.append("ambiguous_surface_gap_over_3m")
        r.update(ground_audit={"source_height_y": None if hf is None else hf["height"],
                               "collider_y": col, "collider_files": files,
                               "decode_failures": failures, "gap_m": gap, "verdict": verdict,
                               "hold_reasons": holds, "facing_basis": "preserved_sv_yaw; no verified wall geometry"})
        if gap is not None and abs(gap) <= 3:
            r["runtime_arrival_xyz"] = [x, round(ground + .025, 5), z]
        if holds:
            r["visibility"] = "hide"
        corrected[row["id"]] = r
        sampled.append((row["id"], row["name"], tile, y, ground, gap, verdict,
                        None if hf is None else hf["height"], col, files, ";".join(holds)))
    assert len(corrected) == len(rows)
    full["rows"] = [corrected.get(r["id"], r) for r in full["rows"]]
    full["counts"] = dict(Counter(r["visibility"] for r in full["rows"]))
    full["unmounted_correction"] = True
    full["correction_clearance_m"] = .025
    (OUT / "travel.json").write_bytes(bb.encoded(full))
    (OUT / "dlc-rows.json").write_bytes(bb.encoded({"mounted": False, "rows": [corrected[r["id"]] for r in dlc["rows"]]}))
    fields = ("row_id", "name", "tile", "arrival_y", "ground_y", "gap", "verdict",
              "heightfield_y", "collider_y", "collider_files", "hold")
    for name, data in (("arrival-heights.tsv", sampled), ("arrival-holds.tsv", [r for r in sampled if r[-1]])):
        with (TEMP / name).open("x", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, delimiter="\t")
            writer.writerow(fields)
            writer.writerows(data)
    print(dict(Counter(r[6] for r in sampled)), "holds", sum(bool(r[-1]) for r in sampled))


if __name__ == "__main__":
    run()
