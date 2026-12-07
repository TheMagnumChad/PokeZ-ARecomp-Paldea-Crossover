"""Build the private full Fly table and its review plot."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont

import BB_stage as bb
import SN_stage as sn
import XG_cabo_list_a04 as cabo
from za_academy_place_label import crypt, geometry, record

PRIVATE = sn.PRIVATE
OUT = PRIVATE / "xg-travel-all-01"
SP = PRIVATE / "chatgpt/SP/fly-03"
SHARED = Path("D:/Games/Paldea/shared-build")
PLOT = Path("D:/Games/Paldea/temp/xg-travel-all-01.png")
JUMP, BUILDINGS = bb.native.jump.PATH, bb.native.building.MAP_BUILDING


def read_json(path):
    return json.loads(path.read_bytes())


def build():
    current = read_json(SHARED / "current.json")
    mods = current["mods"]
    ordered = [mods[k] for k in current["mods_order"] if k in mods]
    ordered += [v for k, v in sorted(mods.items()) if k not in current["mods_order"]]
    roots = [Path(root) / "romfs" for root in ordered]

    def served(member):
        return next(root / member for root in roots if (root / member).is_file()).read_bytes()

    tile_kinds = {}
    for root in roots:
        directory = root / "world/ik_scene/field/unity_output"
        if directory.is_dir():
            for tile in directory.iterdir():
                m = re.fullmatch(r"p1_(g|vwr|cwr)(\d{4})_", tile.name)
                if m and tile.is_dir() and next(tile.iterdir(), None):
                    tile_kinds.setdefault(m[2], set()).add(m[1])

    source = read_json(SP / "host/fly_rows.json")
    withheld = read_json(bb.OUT / "host/travel.json")["withheld"]
    known = {r["id"]: r for r in withheld if r.get("id")}
    authored = source["rows"]
    extras = [dict(known[r["id"]], region="paldea", area={"FLY_03": "p1_acad", "FLY_12": "area_zero"}[r["id"]])
              for r in source["withheld"] if r.get("id") in ("FLY_03", "FLY_12")]
    assert len(extras) == 2 and not sn.check_rows(authored + extras)
    rows = []
    for item in authored + extras:
        row = dict(item)
        area = row["area"]
        tile = str(row.get("tile") or "").replace("_", "")
        mounted = any((root / f"world/ik_scene/field/area/{area}_/{area}{suffix}.trscn").is_file()
                      for root in roots for suffix in ("", "_0"))
        if row["region"] == "paldea" and area == "p1_wrlv" and tile:
            assets = sorted(tile_kinds.get(tile, set()))
            missing = sorted({"g", "vwr", "cwr"} - set(assets))
        else:
            assets, missing = [], []
        row.update(sv_arrival_xyz=row["source_xyz"], runtime_arrival_xyz=row.get("native_xyz"),
                   story_enable_flag=row["enable_flag"], story_reveal_flag=row["reveal_flag"],
                   mounted_root=mounted, mounted_tile_members=assets, missing_tile_members=missing,
                   visibility="hide" if not mounted or missing or item in extras else
                              "grey_until_support_proven" if row.get("support_check") else "story_flags",
                   card_donor_row=0 if row["kind"] == "POKECEN" else 4)
        rows.append(row)
    assert len(rows) == 100
    bank_paths = cabo.cabo.DAT, cabo.cabo.TBL
    pair = cabo.pair(*[(SP / "romfs" / p).read_bytes() for p in bank_paths])
    dat, tbl = (pair[p] for p in bank_paths)
    from za_academy_place_label import append_place_label
    for row in extras:
        dat, tbl, _ = append_place_label(dat, tbl, cabo.cabo.SENTINEL, row["label"], row["name"])
    labels, entries = geometry(dat, tbl, cabo.cabo.SENTINEL)
    ordinals = {key: i for i, (key, _) in enumerate(labels)}
    for row in rows:
        i = ordinals[row["label"]]
        assert crypt(record(dat, entries[i])[1], i).decode("utf-16-le").rstrip("\0") == row["name"]
    stock, reflection = bb.native.jump.original()
    jump_base, building_base = served(JUMP), served(BUILDINGS)
    cabo.cabo.check_routes(jump_base, building_base)
    native = [r for r in rows if r["visibility"] != "hide"]
    assert all(r["area"] == "p1_wrlv" for r in native)
    files = {JUMP: sn.append_jump(jump_base, stock, reflection, native),
             BUILDINGS: bb.append_buildings(building_base, native), bank_paths[0]: dat, bank_paths[1]: tbl}
    for path, body in files.items():
        p = OUT / "romfs" / path
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as stream:
            stream.write(body)
    counts = dict(Counter(row["visibility"] for row in rows))
    index = {"rows": rows, "excluded_non_fly": [r for r in source["withheld"] if not r.get("id")],
             "mount_scope": "current proven shared stack", "counts": counts,
             "card_policy": "Native cloned donor card. POKECEN uses donor 0; other places inherit station donor 4 until their card is authored."}
    (OUT / "travel.json").write_bytes(sn.enc(index))
    (OUT / "layer.json").write_bytes(sn.enc({
        "files": {p: {"sha256": sha256(b).hexdigest(), "bytes": len(b)} for p,b in files.items()},
        "catalog_sha256": sha256((OUT / "travel.json").read_bytes()).hexdigest(),
        "native_count": len(native), "native_verified": False}))
    plot(rows)
    print(counts)


def plot(rows):
    img = Image.new("RGB", (1460, 940), "#172731")
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype("arial.ttf", 19)
    colors = {"story_flags": "#69ddb2", "hide": "#ff9f89", "grey_until_support_proven": "#ffd273"}
    draw.text((35, 20), "SV Fly arrivals • source X/Z", fill="white", font=font)
    for name, x, y, size, extent in (("Paldea", 45, 75, 800, 5000), ("Kitakami", 920, 95, 350, 2000),
                                      ("Blueberry", 920, 490, 350, 2000)):
        draw.text((x, y - 24), name, fill="white", font=font)
        draw.rectangle((x, y, x + size, y + size), fill="#243e49", outline="#9fb9c4", width=2)
        for n in range(1, 10):
            q = size * n / 10
            draw.line((x + q, y, x + q, y + size), fill="#49616b")
            draw.line((x, y + q, x + size, y + q), fill="#49616b")
        for row in rows:
            if row["region"] != name.lower():
                continue
            px, _, pz = row["sv_arrival_xyz"]
            if not (0 <= px <= extent and -extent <= pz <= 0):
                draw.text((x + size + 10, y + 10), row["name"] + " (off grid)", fill=colors[row["visibility"]], font=font)
                px, pz = min(max(px, 0), extent), min(max(pz, -extent), 0)
            u, v = x + px / extent * size, y + (1 + pz / extent) * size
            draw.ellipse((u - 5, v - 5, u + 5, v + 5), fill=colors[row["visibility"]], outline="#14232c")
        draw.text((x, y + size + 5), f"X 0…{extent}  |  Z −{extent}…0", fill="white", font=font)
    for x, (state, color) in zip((45, 270, 500), colors.items()):
        draw.text((x, 910), state.replace("_", " "), fill=color, font=font)
    img.save(PLOT)


if __name__ == "__main__":
    build()
