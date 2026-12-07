"""Build the private Paldea-only fast-travel table from SP's joined local source."""
import json
from hashlib import sha256
import BB_stage as bb

import SN_stage as sn

OUT = sn.PRIVATE / "xg-fly-03"
SOURCE = sn.PRIVATE / "chatgpt/SP/fly-03"
DECODED = sn.PRIVATE / "claude2/W4-scene-points-fly.json"


def rows():
    data = json.loads((SOURCE / "host/fly_rows.json").read_bytes())
    decoded = next(iter(json.loads(DECODED.read_bytes()).values()))
    source_points = {row["name"] for row in decoded}
    selected = [
        row for row in data["rows"]
        if row["region"] == "paldea" and row["kind"] in {"FLY_POINT", "POKECEN"}
    ]
    if (len(source_points) != 66 or len(selected) != 66
            or sum(row["point"] in source_points for row in selected) != 32
            or any(not row["enable_flag"] for row in selected)
            or sn.check_rows(selected)):
        raise ValueError("Unexpected decoded scene or Paldea fly-table coverage")
    return selected, [row for row in data["withheld"] if row.get("region") == "paldea"]


def build():
    selected, withheld = rows()
    area = "p1_wrlv"
    boot = bb.w4.route(area, (2554.7, 67.511, -1023.4))
    stock, reflection = bb.native.jump.original()
    jump = bb.native.jump.PATH
    buildings = bb.native.building.MAP_BUILDING
    files = {
        "romfs/" + jump: sn.append_jump(boot[jump], stock, reflection, selected),
        "romfs/" + buildings: bb.append_buildings(boot[buildings], selected),
        "host/fly_rows.json": sn.enc({"roots": {"paldea": area}, "rows": selected, "withheld": withheld}),
    }
    source_manifest = json.loads((SOURCE / "manifest.json").read_bytes())
    for path in bb.names.single.EXPECTED:
        relative = "romfs/" + path
        data = (SOURCE / relative).read_bytes()
        if sn.digest(data) != source_manifest["files"][relative]:
            raise ValueError(f"Source label bank changed: {relative}")
        files[relative] = data
    files["manifest.json"] = sn.enc({
        "kind": "xg_paldea_fly", "native_verified": False,
        "files": {p: sn.digest(b) for p, b in files.items()},
    })
    OUT.mkdir()
    for path, data in files.items():
        target = OUT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        assert sha256(target.read_bytes()).digest() == sha256(data).digest()


if __name__ == "__main__":
    build()
