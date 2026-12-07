"""Static checks and optional lead replay for the Academy cafeteria round trip."""
import json
import os
from pathlib import Path
import sys
from XB11_proof import overlay_members as hall_entry, city, old
from XB13_academy import a, ce, PACK, W24, XN

KEY = "xb13_academy"
LAYER = ce.PRIVATE / "xb13-academy-menu-02c"
ROOM = "p1_eh00"

def members():
    files = hall_entry("a_sch_entrance01")
    manifest = a.du.checked_files(LAYER)
    assert len(manifest["targets"]) == 17
    def read(folder):
        return {p: ce.verified(folder / "romfs" / p, stamp)
                for p, stamp in a.du.checked_files(folder)["files"].items()}
    room = a.BASE / ROOM
    rooms = read(room)
    contacts = read(a.BASE / "contacts")
    for rel in ce.aliases(ce.leaf_path(ROOM)):
        rooms[rel] = contacts[rel]
    files.update(read(a.BASE / ce.ACADEMY))
    files.update(rooms)
    files.update(read(a.BASE / "overlay"))
    for rel, body in read(LAYER).items():
        if rel in ce.aliases(ce.leaf_path(ce.ACADEMY)):
            base = hall_entry("a_sch_entrance01")[rel]
            base = base.read_bytes() if isinstance(base, Path) else base
            exists = ce.scene.parse(base)["objects"]
            extra = [x for x in ce.scene.parse(body)["objects"]
                     if ce.objects.name(x).startswith("eh_door")]
            assert extra and not ({ce.objects.name(x) for x in exists} & {ce.objects.name(x) for x in extra})
            body = ce.leaf(exists + extra)
        files[rel] = body
    pack = W24 / "chars3g-full-02" / PACK
    pack_manifest = ce.read_json(pack / "pack-manifest.json")
    assert pack_manifest["template"]["id"] == manifest["receptionist"]["template_id"]
    for path in (pack / "romfs").rglob("*"):
        if path.is_file():
            rel = path.relative_to(pack / "romfs").as_posix()
            files[rel] = path
    aggregate = ce.read_json(XN / "xn-chars-all-03.json")
    for rel, stamp in aggregate.items():
        if isinstance(stamp, dict) and stamp.get("pack") == PACK:
            path = XN / "romfs" / rel
            if path.is_file():
                files[rel] = path
    return files

def overlay(value, romfs):
    if value != LAYER.name:
        raise ValueError("Academy proof expects the corrected menu layer")
    for rel, body in members().items():
        target = Path(romfs) / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, Path):
            os.link(body, target)
        else:
            with target.open("xb") as stream:
                stream.write(body)

def dining_fixture(raw):
    import SL_run as sl
    from PG_progression import saved_state

    flag = "FSYS_UI_SCHOOL_MAP_DINING"
    layout, authenticate = sl.save_codec()
    updated = sl.fixture(raw, (flag,), None, layout, authenticate)
    state = saved_state(updated, layout, dict(flags=[flag], works=[], items=[]))
    if not state["flags"][flag] or updated[-32:] != authenticate(updated[:-32]):
        raise ValueError("Academy dining fixture failed authentication/readback")
    return updated


def run(path, check):
    plan = json.loads(path.read_bytes())
    if plan[KEY] != LAYER.name or plan["candidate_layers"] != city.LAYERS:
        raise ValueError("Unexpected Academy proof layer stack")
    source = old.xb.QA / "_supplied-saves/lumiose-open-01/save/save_0/main"
    if plan.get("supplied_save_seed") != "lumiose-open-01":
        raise ValueError("Expected the existing private source seed")
    if check:
        dining_fixture(source.read_bytes())
        print(f"{len(members())} proof overlay members checked")
        return 0
    label = plan["label"]
    if label != "xb13-academy-cafe-a01" or (old.xb.QA / label).exists():
        raise ValueError("Expected a fresh dedicated Academy QA directory")
    import run_unified_za_qa as qa
    from unittest.mock import patch

    publish_overlay = overlay
    def install(value, romfs):
        publish_overlay(value, romfs)
        copied = old.xb.QA / label / "save/save_0/main"
        if copied.resolve(strict=True) != copied or not copied.is_file():
            raise ValueError("Expected the QA runner's isolated save copy")
        copied.write_bytes(dining_fixture(copied.read_bytes()))

    module = sys.modules[__name__]
    sys.modules["XB13_proof"] = module
    qa.LAYERS[KEY] = "XB13_proof"
    with patch.object(module, "overlay", install):
        return qa.main(path)

if __name__ == "__main__":
    raise SystemExit(run(Path(sys.argv[-1]), "--check" in sys.argv))
