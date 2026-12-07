"""Compose a private Cabo Poco name layer and run the lead-only capture."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from XD_klawf import served
from XG_map_vx70 import BUILD_RUN, HOST, mh, smoke
from VX_cand_boot import INPUT
from za_academy_driver_authored_replies import replace_message_row
from za_academy_place_label import crypt, geometry, record
from za_poco_private_destination import BUILDING_KEY, JUMP_KEY, building, jump, position_bytes
from za_poco_private_destination_label import EXPECTED, SENTINEL
from add_delibird_form_data import FB

LAYER = Path("D:/Games/Paldea/pc-agent-20261114/private/xg-cabo-poco-01")
DAT, TBL = EXPECTED
LABEL = "xg-cabo-list-a01"


def check_routes(raw, map_body):
    reader = jump._Reader(memoryview(raw), jump._Budget())
    points = {}
    for at in reader.root.vector(0, 100000, required=True):
        row = reader.table(at).child(0, required=True)
        key = jump.info_name(row, 0)
        if key in (jump.POINT, JUMP_KEY):
            if key in points:
                raise ValueError(f"Duplicate travel key: {key}")
            points[key] = (jump.info_name(row, 1), position_bytes(row))
    assert points[jump.POINT] == (jump.OLD_AREA, jump.XYZ.pack(*jump.OLD_XYZ))
    assert points[JUMP_KEY][0] == "p1_wrlv"

    fb = FB(map_body)
    links = []
    for at in fb.rows():
        fs = fb.fields(at)
        if 2 in fs and 9 in fs:
            links.append(tuple(fb.string(at + fs[i][0]) for i in (2, 9)))
    assert links.count((BUILDING_KEY, JUMP_KEY)) == 1
    assert ("PLACENAME_veil_sg_station", jump.POINT) in links


def label_pair(dat, tbl):
    labels, entries = geometry(dat, tbl, SENTINEL)
    names = [name for name, _ in labels]
    if BUILDING_KEY not in names:
        from za_academy_place_label import append_place_label
        new_dat, new_tbl, _ = append_place_label(dat, tbl, SENTINEL, BUILDING_KEY, "Cabo Poco")
        return new_dat, new_tbl
    i = names.index(BUILDING_KEY)
    text = crypt(record(dat, entries[i])[1], i)
    if text == "Cabo Poco\0".encode("utf-16-le"):
        return dat, tbl
    assert text == "Poco Path\0".encode("utf-16-le")
    return replace_message_row(dat, tbl, SENTINEL, i, BUILDING_KEY, sha256(text).hexdigest(), "Cabo Poco"), tbl


def files(read):
    check_routes(read(jump.PATH), read(building.MAP_BUILDING))
    dat, tbl = read(DAT), read(TBL)
    result_dat, result_tbl = label_pair(dat, tbl)
    assert label_pair(result_dat, result_tbl) == (result_dat, result_tbl)
    return {p: result for p, old, result in ((DAT, dat, result_dat), (TBL, tbl, result_tbl)) if old != result}


def overlay(value, romfs):
    assert value == {"layer": LAYER.name}
    for member, body in files(lambda path: served(romfs, path)).items():
        target = Path(romfs) / member
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(body)


def stage():
    root = Path("D:/Games/Paldea/shared-build")
    current = json.loads((root / "cand-current.json").read_bytes())
    source = Path(current["mods"]["candidates"]) / "romfs"
    results = files(lambda path: (source / path).read_bytes())
    assert results
    LAYER.mkdir()
    for member, body in results.items():
        path = LAYER / "romfs" / member
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    manifest = {
        "kind": "shared_test_overlay",
        "base_candidate": source.parent.name,
        "files": {p: {"sha256": sha256(b).hexdigest(), "base_sha256": sha256((source / p).read_bytes()).hexdigest()}
                  for p, b in results.items()},
        "route_keys": {"stock_station": jump.POINT, "cabo_poco": JUMP_KEY},
        "native_verified": False,
    }
    (LAYER / "layer.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def replay(path):
    assert os.environ.get("VP_TEST_HOST") == HOST
    assert smoke.host_pin("mh-70", BUILD_RUN) is not None
    scope = mh.runner({})
    scope["_mh_host"] = lambda stock: mh.test_host(stock)[:2]
    scope["LAYERS"]["xg_cabo_ingredient"] = Path(__file__).stem
    return scope["main"](path)


if __name__ == "__main__":
    if sys.argv[1] == "--stage":
        stage()
    else:
        raise SystemExit(replay(Path(sys.argv[1])))
