"""List WA pin-art coverage and reject cross-region marker routing."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from XG_travel_catalogue_48 import chunks


PAGES = {"paldea": 1, "kitakami": 2, "blueberry": 3}


def visible_on(page, *, origin, region=None):
    if origin == "za_stock":
        return page == 0 and region in (None, "lumiose")
    return origin == "sv_layer" and page in PAGES.values() and PAGES.get(region) == page


def art_ids(row):
    return sorted(set(row.get("edition_icon_ids", {}).values()) or {row["icon_id"]})


def index_art(folders):
    indexed = set()
    for folder in folders:
        manifest = folder / "manifest.json"
        if manifest.is_file():
            for logical, entry in json.loads(manifest.read_text(encoding="utf-8-sig"))["icons"].items():
                filename = entry.get("file")
                if filename:
                    file = (folder / filename).resolve()
                    if file.is_relative_to(folder.resolve()) and file.is_file() and file.stat().st_size:
                        indexed.add(logical)
        elif folder.is_dir():
            indexed.update(f.stem.removeprefix("map_pin_") for f in folder.rglob("*.png") if f.stat().st_size)
    return indexed

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pins", type=Path)
    parser.add_argument("art_folder", type=Path, nargs="+")
    parser.add_argument("--strict-art", action="store_true")
    args = parser.parse_args()
    rows = [row for _, row in chunks(args.pins) if row and "pin_class" in row]
    if len(rows) != 113:
        raise ValueError(f"Expected 113 retained placements, got {len(rows)}")
    indexed = index_art(args.art_folder)
    missing = defaultdict(set)
    placements = Counter()
    for row in rows:
        region, page = row.get("region"), row.get("viewed_page")
        actual = [n for n in range(4) if visible_on(n, origin="sv_layer", region=region)]
        if actual != [page] or 0 in actual:
            raise ValueError(f"Cross-region or wrong page binding: {row['id']} {region} -> {page}")
        absent = False
        for logical in art_ids(row):
            if logical not in indexed:
                absent = True
                missing[logical].add(f"{region}/{row['id']}")
        placements["missing" if absent else "resolved"] += 1
    if [page for page in range(4) if visible_on(page, origin="za_stock")] != [0]:
        raise ValueError("Stock pins route outside Lumiose")
    print(f"Region check passed for {len(rows)} placements and the reverse stock-only route.")
    print(f"Art: {placements['resolved']} resolved placements; {placements['missing']} missing placements; {len(missing)} missing IDs.")
    for logical, uses in sorted(missing.items()):
        print(f"{logical}\t{len(uses)}\t{', '.join(sorted(uses))}")
    return int(args.strict_art and bool(missing))


if __name__ == "__main__":
    raise SystemExit(main())


