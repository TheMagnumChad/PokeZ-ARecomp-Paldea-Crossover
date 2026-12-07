"""Export unmounted SV destination pins and independent landing/icon offsets."""
from hashlib import sha256
from math import hypot
import csv
import json
from pathlib import Path

import BB_stage as bb
import SP_stage as sp
import sv_source as sv
from W9_flat import Schema

P = Path("D:/Games/Paldea/pc-agent-20261114/private")
TEMP = Path("D:/Games/Paldea/temp/xg")
REGIONS = {"paldea": (1, 5000), "kitakami": (2, 2000), "blueberry": (3, 2000)}
CHECK = ("C01_eastgate", "PC_03", "PC_07", "PC_08", "PC_18", "PC_19", "PC_23", "PC_24", "PC_28", "PC_34")


def read(path):
    return json.loads(path.read_bytes())


def uv(xyz, extent):
    return [xyz[0] / extent, 1 + xyz[2] / extent]


def icon_sources():
    layer = sv.compass()
    stem = bb.STEMS[0]
    original = bb.resolve([stem+".bfbs", stem+".bin"], limit=96 << 20)
    schema = Schema(original[stem+".bfbs"][1])
    compass_bin = layer.read(stem+".bin")
    assert compass_bin
    pal = schema.decode(compass_bin)["values"]
    tables = {"paldea": (pal, {"source": stem+".bin", "compass_applied": True,
                               "sha256": sha256(compass_bin).hexdigest()})}
    for region, (rows, fingerprint) in sp.dlc_icons().items():
        dlc = sp.REGIONS[region]["dlc"]
        p = f"world/data/ui/map_icon_data/ui_map_icon_{dlc}_data/ui_map_icon_{dlc}_data_array"
        edited = layer.read(p+".bin")
        if edited is not None:
            reflection = bb.resolve([p+".bfbs"], limit=64 << 20)[p+".bfbs"][1]
            rows = Schema(reflection).decode(edited)["values"]
            fingerprint = bb.digest(edited)
        tables[region] = (rows, {"source": p+".bin", "compass_applied": edited is not None,
                                 **fingerprint})
    return tables


def make_pin(row, icon, region):
    page, extent = REGIONS[region]
    at = row.get("runtime_arrival_xyz") or row["sv_arrival_xyz"]
    anchor = icon["iconPosition"]
    role = icon["mapIconKind"]
    # All-zero entries are placed by a followed ScenePoint/object in SV.
    explicit = any(anchor.values())
    marker = [anchor["x"], anchor["y"], -anchor["z"]] if explicit else row["marker_xyz"]
    pin_uv = uv(marker, extent)
    arrival_uv = uv(at, extent)
    inside = all(0 <= p <= 1 for p in pin_uv)
    kind = {"POKECEN": "pokemon_center", "IDO_JUNDEN": "charging_point", "FLY_POINT": "flying_taxi"}[role]
    if role == "FLY_POINT" and row["id"].lower().startswith(("c01_", "su2_town_")):
        kind = "town"
    return {"id": row["id"], "label": row["label"], "name": row["name"], "region": region, "viewed_page": page,
            "icon_type": kind, "sv_icon_kind": role, "sv_icon_id": icon["ID"],
            "sv_icon_texture": icon.get("iconTextureReplaceFileName"),
            "sv_thumbnail": icon.get("iconThumbnailTextureName"),
            "marker_xyz": marker, "marker_source": "iconPosition" if explicit else "followed placement",
            "uv": pin_uv, "arrival_xyz": at, "arrival_uv": arrival_uv,
            "arrival_to_icon_px_4096": hypot(*[4096 * (x - y) for x, y in zip(arrival_uv, pin_uv)]),
            "enable_flag": icon["enableFlyFlagStr"], "reveal_flag": icon["releasePointFlagStr"],
            "hidden": region != "paldea" or not inside, "in_atlas_bounds": inside}


def build():
    pal = read(P/"xg-travel-all-03/travel.json")["rows"]
    tags = read(P/"xg-travel-all-01/regions.json")
    dlc = read(P/"xg-travel-dlc-01/rows.json")["rows"]
    available = [r for r in pal if tags.get(r["id"])=="paldea" and r["visibility"]!="hide"
                 and r.get("ground_audit", {}).get("collider_y") is not None]
    tables = icon_sources()
    lookup = {}
    for region, (icons, source) in tables.items():
        by_id = {row["ID"].lower(): row for row in icons}
        rows = available if region == "paldea" else [row for row in dlc if row["region"] == region]
        pins = [make_pin(row, by_id[row["id"].lower()], region) for row in rows]
        expected = {"paldea": 66, "kitakami": 11, "blueberry": 17}[region]
        assert len(pins) == len({pin["id"] for pin in pins}) == expected
        if region == "paldea":
            assert all(not pin["hidden"] for pin in pins)
        dest = P/f"xg-map-pins-{region}-01"
        dest.mkdir()
        layer = {"kind": "xg_destination_pin_data_v1", "source": source, "mounted": False,
                 "host_consumer": "pending", "pins": pins}
        body = bb.encoded(layer)
        (dest/"pins.json").write_bytes(body)
        (dest/"manifest.json").write_bytes(bb.encoded(
            {"kind": layer["kind"], "files": {"pins.json": bb.digest(body)}, "pin_count": len(pins)}))
        if region == "paldea":
            lookup = {pin["id"]: pin for pin in pins}
    selected = [lookup[k] for k in CHECK]
    assert len(selected) == 10 and all(row["marker_source"] == "iconPosition" for row in selected)
    with (TEMP/"pin-icon-comparison.tsv").open("x", encoding="utf-8", newline="") as file:
        w = csv.writer(file, delimiter="\t")
        w.writerow(("id", "name", "icon_x", "icon_y", "arrival_x", "arrival_y", "error_px"))
        for pin in selected:
            w.writerow((pin["id"], pin["name"], *[round(n*4096, 3) for n in pin["uv"] + pin["arrival_uv"]],
                        round(pin["arrival_to_icon_px_4096"], 3)))


if __name__ == "__main__":
    build()
