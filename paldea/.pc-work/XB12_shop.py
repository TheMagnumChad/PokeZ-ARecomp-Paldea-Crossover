"""Read-only preflight and launch entry for one outside-first shop leg."""
from pathlib import Path
import os
import sys
import XB11_proof as base
from probe_world_resources import _Budget, _Reader
from za_academy_area_registry import info_name, PATH, original_registry

KEY = "xb12_shop"
ce = base.ce
stage = base.P / "oy-doors-05"

def overlay_members(route):
    report = ce.read_json(stage / "manifest.json")
    outside, inside = report["routes"][route]
    world, room = outside["area"], inside["area"]
    group = base.old.xb.group(base.city.LAYERS) / "romfs"
    shared = ce.read_json(base.old.SHARED / "current.json")
    roots = [group, *(Path(p) / "romfs" for p in shared["mods"].values())]
    def effective(rel):
        return next(p / rel for p in roots if (p / rel).is_file())
    registry = effective(PATH).read_bytes()
    ar = _Reader(memoryview(registry), _Budget())
    names = [info_name(ar.table(at).child(0, required=True), 0)
             for at in ar.root.vector(0, 256, required=True)]
    additions = {}
    if room not in names:
        metadata = report["rooms"][room]
        _, reflection = original_registry()
        additions[PATH] = ce.add_areas(registry, reflection, {room: metadata["arrival"]},
                                       keep_all=True, lights={room: metadata["lights"]})
        names.append(room)
    for end, peer in ((outside, room), (inside, world)):
        area = end["area"]
        assert names.count(area) == 1, area
        assert any((p / rel).is_file() for p in roots for rel in ce.aliases(ce.root_path(area))), area
        for rel in ce.aliases(ce.leaf_path(area)):
            objects = ce.scene.parse(effective(rel).read_bytes())["objects"]
            destinations = []
            for obj in objects:
                data = ce.door_blob(obj, "trinity_GluePlugin")["payload"]
                destinations.append(ce.scene._str(data, ce.scene._ref(data, ce.door_link_fields(data)[1])))
            assert destinations.count(peer) == 1, rel
    x, y, z = outside["arrival_xyz"]
    out = base.old.route(world, [x, y + .25, z]) | additions
    mem = ce.read_json(base.old.MEM / "vq-wh-pc.json")
    for rel, stamp in mem["variants"]["pc6gc"].items():
        out[rel] = ce.verified(base.old.MEM / "pc6gc/romfs" / rel,
                               {"size": stamp["bytes"], "sha256": stamp["sha256"]})
    return out

def overlay(value, romfs):
    for rel, body in overlay_members(value).items():
        path = Path(romfs) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, Path):
            os.link(body, path)
        else:
            with path.open("xb") as stream:
                stream.write(body)

def run(path, check):
    plan = ce.read_json(path)
    if plan.get("candidate_layers") != base.city.LAYERS or plan.get("shared_build") is not True:
        raise ValueError("Unexpected proof mount")
    files = overlay_members(plan[KEY])
    if check:
        print(f"{plan[KEY]}: registry, contact pair and {len(files)} overlay files checked")
        return 0
    if (base.old.xb.QA / plan["label"]).exists() or os.environ.get("VP_TEST_HOST") != "za-mh-75":
        raise ValueError("Expected fresh QA path on mh-75")
    import run_unified_za_qa as qa
    sys.modules["XB12_shop"] = sys.modules[__name__]
    qa.LAYERS[KEY] = "XB12_shop"
    return qa.main(path)

if __name__ == "__main__":
    raise SystemExit(run(Path(sys.argv[-1]), "--check" in sys.argv))



