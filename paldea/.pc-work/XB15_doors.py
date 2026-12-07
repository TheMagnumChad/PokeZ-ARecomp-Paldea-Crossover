"""Outside-first private crossing proof for a specific staged city or world door."""
import json
import os
from pathlib import Path
import sys
import XB12_shop as shop
from XB11_proof import ce, old, city, T
from probe_world_resources import _Budget, _Reader
from za_academy_area_registry import info_name, PATH

KEY = "xb15_door"
CITY = ce.read_json(T / "mesagoza-door-pairs-xb6.json")["routes"]
FLAT = ce.read_json(T / "mesagoza-flat-pairs-xb7.json")["routes"]
CITY.update(FLAT)

def members(route):
    if route not in CITY:
        return shop.overlay_members(route)
    exterior, interior = CITY[route]
    group = old.xb.group(city.LAYERS) / "romfs"
    registry = _Reader(memoryview((group / PATH).read_bytes()), _Budget())
    names = [info_name(registry.table(at).child(0, required=True), 0)
             for at in registry.root.vector(0, 256, required=True)]
    adjusted = {}
    for end, peer in ((exterior, interior), (interior, exterior)):
        area = end["area"]
        if names.count(area) != 1 or not any((group / rel).is_file() for rel in ce.aliases(ce.root_path(area))):
            raise ValueError(f"Missing registry or root for {area}")
        for rel in ce.aliases(ce.leaf_path(area)):
            objects = ce.scene.parse((group / rel).read_bytes())["objects"]
            matches = []
            for obj in objects:
                data = ce.door_blob(obj, "trinity_GluePlugin")["payload"]
                if ce.scene._str(data, ce.scene._ref(data, ce.door_link_fields(data)[1])) == peer["area"]:
                    matches.append(obj)
            if len(matches) != 1:
                raise ValueError(f"Missing unique {area} to {peer['area']} contact")
            if route in FLAT and end is exterior:
                point, = [p for p in matches[0]["children"] if ce.objects.name(p) == "ExitPoint"]
                point["payload"] = ce.scene.patch_floats(point["payload"], 1,
                                                         (0, end["exit_height"], end["exit_offset"]))
                adjusted[rel] = ce.leaf(objects)
    x, y, z = exterior["arrival_xyz"]
    files = old.route(exterior["area"], [x, y + .25, z]) | adjusted
    mem = ce.read_json(old.MEM / "vq-wh-pc.json")
    for rel, stamp in mem["variants"]["pc6gc"].items():
        files[rel] = ce.verified(old.MEM / "pc6gc/romfs" / rel,
                                 {"size": stamp["bytes"], "sha256": stamp["sha256"]})
    return files

def overlay(value, romfs):
    for rel, body in members(value).items():
        dest = Path(romfs) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, Path):
            os.link(body, dest)
        else:
            with dest.open("xb") as stream:
                stream.write(body)

def run(path, check):
    plan = json.loads(path.read_bytes())
    if plan["candidate_layers"] != city.LAYERS or plan["shared_build"] is not True:
        raise ValueError("Unexpected shared door stack")
    if check:
        return len(members(plan[KEY]))
    if (old.xb.QA / plan["label"]).exists() or os.environ.get("VP_TEST_HOST") != "za-mh-75":
        raise ValueError("Expected fresh QA path on mh-75")
    import run_unified_za_qa as qa
    sys.modules["XB15_doors"] = sys.modules[__name__]
    qa.LAYERS[KEY] = "XB15_doors"
    return qa.main(path)

if __name__ == "__main__":
    value = run(Path(sys.argv[-1]), "--check" in sys.argv)
    if "--check" in sys.argv:
        print(f"{value} overlay members checked")
    else:
        raise SystemExit(value)
