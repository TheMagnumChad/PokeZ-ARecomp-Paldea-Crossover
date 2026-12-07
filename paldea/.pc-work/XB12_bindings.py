"""Build private unmounted door binding revisions against explicit source roots."""
import argparse
import json
from pathlib import Path

import EB_dlc_rooms as eb
import UV_replay as uv
from ST_open_preflight import check_uv_area
from W21_runtime import combine_registry
from XB11_proof import old, city
from za_academy_area_registry import PATH, original_registry

ce = uv.ce

def zero_gate(destination):
    doc, crater = check_uv_area(uv.area.STAGE, uv.CRATER)
    group = old.xb.group(city.LAYERS)
    shared_pin = ce.read_json(old.SHARED / "current.json")
    roots = [group / "romfs", *(Path(x) / "romfs" for x in shared_pin["mods"].values())]
    def effective(rel):
        return next(p / rel for p in roots if (p / rel).is_file())

    crater_body = (uv.CRATER / crater["registry_file"]).read_bytes()
    if ce.digest(crater_body) != crater["registry_sha256"]:
        raise ValueError("Area Zero registry differs from the manifest")
    base = effective(PATH).read_bytes()
    merged = combine_registry([("w4z-area-zero", crater_body)], base)
    _, reflection = original_registry()
    rooms = {name: doc["rooms"][name] for name in ("p1_uvg1", "p1_uvg2")}
    files = {PATH: ce.add_areas(
        merged, reflection, {name: row["arrival"] for name, row in rooms.items()},
        keep_all=True, lights={name: row["lights"] for name, row in rooms.items()})}
    world = uv.area.WORLD
    for rel in ce.aliases(ce.leaf_path(world)):
        old_path = next((root / rel for root in roots if (root / rel).is_file()), None)
        before = ce.scene.parse(old_path.read_bytes())["objects"] if old_path else []
        body = ce.verified(uv.area.STAGE / "romfs" / rel, doc["files"][rel])
        candidates = ce.scene.parse(body)["objects"]
        gate = []
        for obj in candidates:
            payload = ce.door_blob(obj, "trinity_GluePlugin")["payload"]
            target = ce.scene._str(payload, ce.scene._ref(payload, ce.door_link_fields(payload)[1]))
            if target == "p1_uvg1":
                gate.append(obj)
        if len(gate) != 1:
            raise ValueError("Expected exactly one Zero Gate entry")
        key = ce.objects.name(gate[0])
        files[rel] = ce.leaf([obj for obj in before if ce.objects.name(obj) != key] + gate)

    for rel in ce.aliases(ce.root_path(world)):
        root = effective(rel).read_bytes()
        if not any(dep.endswith("/ce_doors.trscn") for dep in ce.scene.parse(root)["deps"]):
            files[rel] = ce.add_leaf(root, world)
    destination.mkdir()
    hashes = {}
    for rel, body in files.items():
        path = destination / "romfs" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        hashes[rel] = ce.digest(body)
    (destination / "manifest.json").write_text(json.dumps({
        "required": [group.name, str(uv.area.STAGE), str(uv.CRATER)],
        "registry_base_sha256": ce.digest(base),
        "source_crater_registry_sha256": crater["registry_sha256"],
        "files": hashes,
    }, indent=2), encoding="utf-8")

def mossui(destination, root, base_stack):
    import DR_dlc_towns as dr
    root, base_stack = eb.long_path(root), eb.long_path(base_stack)
    world = ce.read_json(root / dr.MANIFEST)
    base = ce.read_json(base_stack / dr.MANIFEST)
    if world["area_id"] != eb.KIT or base["area_id"] != eb.KIT:
        raise ValueError("Mossui needs the matching Kitakami root and parity base")
    if world["dr"]["source_manifest"] != eb.file_hash(base_stack / dr.MANIFEST):
        raise ValueError("Kitakami root and parity base do not match")
    eb.compose(eb.KIT, root, world, base_stack, base,
               *eb.checkpoints(eb.KIT), eb.long_path(destination))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--mossui", nargs=2, type=Path, metavar=("KITAKAMI_DR", "KITAKAMI_BASE"))
    args = parser.parse_args()
    if args.mossui:
        mossui(args.destination, *args.mossui)
    else:
        zero_gate(args.destination)

