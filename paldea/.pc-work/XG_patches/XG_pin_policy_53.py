"""Build the unnumbered pin and regional travel contracts from local data."""
from collections import Counter
import argparse
import json
from pathlib import Path

from XG_travel_catalogue_48 import chunks


PAGES = {"lumiose":0, "paldea":1, "kitakami":2, "blueberry":3}
CENTER = "za.stock.map_icon_center_color_01_q"
RAIDS = {"normal":"standard", "black":"dark", "event":"event"}
ZOOMS = ("far","normal","near")


def eligible_region(page, row):
    region = row.get("region")
    expected_origin = "za_stock" if region == "lumiose" else "sv_layer"
    return PAGES.get(region) == page and row.get("origin") == expected_origin


def list_for_page(page, rows):
    return [r for r in rows if eligible_region(page, r) and r.get("visibility") != "hide"]


def labels_for_profile(rows):
    by_id = {r["id"]:r for r in rows}
    if len(by_id) != len(rows):
        raise ValueError("Duplicate area label IDs")
    output = []
    for row in rows:
        key = row["id"]
        if key.endswith("_rec"):
            if key.removesuffix("_rec") not in by_id:
                raise ValueError(f"Level line lacks its area row: {key}")
            continue
        main = dict(row)
        main["name_text"] = main.pop("text")
        line = by_id.get(key+"_rec")
        main["level_line"] = dict(line) if line else None
        output.append(main)
    return output


def write(out, name, body):
    with (out/name).open("x",encoding="utf-8") as stream:
        json.dump(body,stream,indent=2,ensure_ascii=False,allow_nan=False)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private",type=Path)
    parser.add_argument("wa",type=Path)
    parser.add_argument("stock_center",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    source=args.private/"xg-map-pins-04-policy-52"
    output=args.output
    manifest=json.loads((args.wa/"manifest.json").read_bytes())
    icons=manifest["icons"]

    def file_for(key):
        data=icons.get(key,{})
        if not data.get("file"):
            return None
        path=(args.wa/data["file"]).resolve()
        return path if path.is_relative_to(args.wa.resolve()) and path.is_file() and path.stat().st_size else None

    if not args.stock_center.is_file():
        raise ValueError("Stock Z-A Center icon reference missing")
    types = sorted({name.split(".")[2] for name in icons if name.startswith("raid.crystal.")})
    assert len(types)==18
    raid_bindings = {kind:{tera:f"raid.crystal.{tera}.{suffix}" for tera in types}
                     for kind,suffix in RAIDS.items()}
    assert all(file_for(icon) for entries in raid_bindings.values() for icon in entries.values())

    pins=[]
    missing=[]
    for _,row in chunks(source/"pins.json"):
        if not row or "pin_class" not in row:
            continue
        row["origin"]="sv_layer"
        assert [p for p in range(4) if eligible_region(p,row)]==[row["viewed_page"]]
        row["pin_names_always_on"]=False
        if row["pin_class"]=="pokemon_center" and row["region"]=="paldea":
            row["icon_id"]=CENTER
            row["icon_provider"]="za_stock"
            row.pop("fly_overlay_icon_id",None)
            row.pop("fly_overlay_rule",None)
        if "badge" in row:
            row.pop("badge")
            row.pop("badge_source",None)
            row["icon_id"]+=".unnumbered"
        if row["id"]=="NUSI_JIMEN":
            row["edition_icon_ids"]={"violet":row["icon_id"],
                "scarlet":"objective.nusi_jimen.great_tusk.unnumbered"}
        ids=set(row.get("edition_icon_ids",{}).values()) or {row["icon_id"]}
        absent=[key for key in sorted(ids) if key!=CENTER and not file_for(key)]
        if absent:
            missing.append((row["region"],row["id"],absent))
        pins.append(row)
    assert len(pins)==113 and all("badge" not in p for p in pins)
    assert sum(p["icon_id"]==CENTER for p in pins)>0

    travel=[dict(r,origin="sv_layer") for _,r in chunks(args.private/"xg-travel-all-06/travel.json")
            if r and "jump_key" in r]
    assert len(travel)==100 and all(r["region"] in ("paldea","kitakami","blueberry") for r in travel)
    stock_probe={"region":"lumiose","origin":"za_stock","id":"synthetic-lumiose-control"}
    assert list_for_page(0,travel+[stock_probe])==[stock_probe]
    assert list_for_page(1,travel+[stock_probe])==[r for r in travel
                                                   if r["region"]=="paldea" and r["visibility"]!="hide"]
    assert all(list_for_page(page,[stock_probe])==[] for page in (1,2,3))
    assert all(r["visibility"]=="hide" for r in travel if r["region"] in ("kitakami","blueberry"))

    raw_labels=json.loads((source/"area-label-sets-final-52.json").read_bytes())
    labels={profile:labels_for_profile(rows) for profile,rows in raw_labels.items()}
    dalizapa=next(r for r in labels["compass"] if r["id"]=="cmp_dzp")
    assert dalizapa["name_text"]=="Dalizapa Passage" and dalizapa["level_line"]["id"]=="cmp_dzp_rec"
    assert all(r["text"] and set(r["source_zoom"])==set(ZOOMS) for r in raw_labels["compass"])

    output.mkdir()
    write(output,"pins.json",{"kind":"xg_destination_pin_data_v5","pins":pins,
        "state_rule":["undiscovered unless reveal_flag or clear_flag",
                      "cleared when clear_flag","otherwise available"],
        "render_policy":{"pin_names_always_on":False,"always_on_text":"area labels only",
                         "region_pages":PAGES,"lumiose_pin_provider":"za_stock","zoom":"Z-A native"},
        "raid_schema":{"state_field":"den_state","states":list(RAIDS),
            "icon_ids":raid_bindings,"required_live_fields":["region","site_id","uv","tera_type","stars","den_state","active"],
            "active_rows":[],"authoritative_glow":"WA manifest raid_glow"}})
    write(output,"travel-lists.json",{"routing_key":"viewed page","region_pages":PAGES,
        "lumiose":{"provider":"za_stock","imported_rows":[]},
        "imported":{region:[row for row in travel if row["region"]==region]
                    for region in ("paldea","kitakami","blueberry")},
        "filters":["exact region","native reveal and enable flags","destination admission","hide exclusion"]})
    write(output,"area-labels.json",labels)
    with (output/"compass-label-zoom.tsv").open("x",encoding="utf-8") as stream:
        print("id","text_id","label","far","normal","near",sep="\t",file=stream)
        for r in raw_labels["compass"]:
            print(r["id"],r["text_id"],r["text"],*(int(r["source_zoom"][k]) for k in ZOOMS),sep="\t",file=stream)
    print(len(pins),"placements;",len(missing),"placements missing",
          len({i for _,_,ids in missing for i in ids}),"icon IDs; 54/54 raid bindings")
    print("Travel partitions",dict(Counter(r["region"] for r in travel)), "; Paldea non-hidden",len(list_for_page(1,travel)))
    print("Compass zoom counts",{z:sum(r["source_zoom"][z] for r in raw_labels["compass"]) for z in ZOOMS})
    for row in missing:
        print(*row)


if __name__=="__main__":
    main()
