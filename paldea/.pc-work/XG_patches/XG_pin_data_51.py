"""Build the revision-04 metadata from existing flags and decoded stock map inputs."""
import argparse
from collections import Counter
import json
from pathlib import Path

from XG_travel_catalogue_48 import chunks, digest


# Read from the overview photo, paired to the stock objective locations.
PHOTO_ORDER = (
    "GYM_MUSI", "NUSI_IWA", "GYM_KUSA", "NUSI_HIKOU", "GYM_DENKI", "NUSI_HAGANE",
    "DAN_HONOO", "NUSI_JIMEN", "GYM_MIZU", "NUSI_DRAGON", "GYM_NORMAL", "GYM_ESPER",
    "DAN_AKU", "GYM_KOORI", "DAN_DOKU", "GYM_GHOST", "DAN_KAKUTOU", "DAN_FAIRY",
)
BADGES = {key: f"{index:02}" for index, key in enumerate(PHOTO_ORDER, 1)}
STORIES = {
    "gym": ("victory_road", "red"),
    "team_star_base": ("starfall_street", "blue"),
    "titan": ("path_of_legends", "green"),
}
ZOOMS = ("far", "normal", "near")
FIELDS = ("IsDisplayInZoomOut", "IsDisplayInZoomNormal", "IsDisplayInZoomIn")


def zoom(row):
    return dict(zip(ZOOMS, (row[field] for field in FIELDS), strict=True))


def build(before, stock_path):
    stock = json.loads(stock_path.read_text(encoding="utf-8"))
    raw_icons = {row["ID"].lower(): row for row in stock["icons"]}
    pins = []
    seen = Counter()
    old = [row for _, row in chunks(before) if row and "pin_class" in row]
    for original in old:
        row = dict(original)
        key, kind = row["id"], row["pin_class"]
        source = raw_icons.get(key.lower()) if row["region"] == "paldea" else None
        row["source_zoom"] = zoom(source) if source else None
        row["icon_id"] = {"pokemon_center": "facility.center", "flying_taxi": "travel.wing",
                          "tower": "travel.tower", "academy": "facility.academy"}.get(kind, f"pin.{kind}")
        if kind == "pokemon_center":
            row["fly_overlay_icon_id"] = "travel.wing_badge"
            row["fly_overlay_rule"] = "after verified fly eligibility"
        if kind in STORIES:
            storyline, ring = STORIES[kind]
            row.update(icon_id=f"objective.{key.lower()}", storyline=storyline,
                       ring_color=ring, badge=BADGES[key], badge_source="overview-photo")
            seen[key] += 1
        if key == "NUSI_JIMEN":
            row["edition_icon_ids"] = {"scarlet": "objective.nusi_jimen.great_tusk",
                                      "violet": "objective.nusi_jimen.iron_treads"}
        pins.append(row)
    assert seen == Counter(PHOTO_ORDER) and len(old) == len(pins)
    for a, b in zip(old, pins, strict=True):
        assert all(a.get(field) == b.get(field) for field in
                   ("id", "uv", "clear_flag", "reveal_flag", "enable_flag", "port_reveal_alias"))
    league = raw_icons["gym_final"]
    return {
        "kind": "xg_destination_pin_data_v4", "mounted": False,
        "input_hashes": {"prior": digest(before), "stock_tables": digest(stock_path)},
        "pins": pins,
        "state_rule": ["undiscovered unless reveal_flag or clear_flag",
                       "cleared when clear_flag", "otherwise available"],
        "held_league": {"stock_candidate_id": league["ID"], "icon_id": "objective.league",
                        "ring_color": "red", "badge": None, "source_zoom": zoom(league),
                        "source_release_flag": league["releasePointFlagStr"],
                        "requires": "verified anchor and League eligibility binding"},
        "raid_schema": {"pin_class": "raid_den",
                        "icon_id": "raid.crystal", "type_icon_from": "tera_type",
                        "required_live_fields": ["site_id", "uv", "tera_type", "stars", "difficulty_style", "active"],
                        "difficulty_styles": ["pale", "standard", "dark"],
                        "active_rows": [], "missing_input": "admitted live raid site snapshot"},
        "zoom_policy": "native Z-A renderer; source ZoomOut/Normal/In fields are metadata only",
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("prior", type=Path)
    cli.add_argument("stock_tables", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    data = build(args.prior, args.stock_tables)
    args.output.mkdir()
    with (args.output / "pins.json").open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")
    print(len(data["pins"]), "pins;", sum("badge" in p for p in data["pins"]), "numbered objectives")

