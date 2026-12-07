"""Build the private Academy menu, receptionist placement, and return overlay."""
from math import cos, degrees, sin
from pathlib import Path
import sys

import DT_town_npcs as npc
import XB12_academy as old
from EK5_stage import on

a, menu, trigger = old.academy, old.menu, old.trigger
ce = a.ce
BANK, ACTOR, KEY, BASE = "xb13_academy", "spawner_xb13_acad_desk01", "W25C_xb13_academy", 29300
PACK = "tr0810_middlef-tr0810_00_00"
W24 = ce.PRIVATE / "w24"
XN = ce.PRIVATE / "xn-chars-all-03"
ROOMS = (
    ("entrance01", "Entrance Hall", "ENTRANCE", "map_change_a_sch_entrance01_1f_central"),
    ("dorm01", "My Room", "PLAYER_ROOM", None),
    ("dorm02", "Nemona's Room", "FRIEND_01_ROOM", None),
    ("dorm03", "Arven's Room", "FRIEND_02_ROOM", None),
    ("dorm04", "Penny's Room", "FRIEND_03_ROOM", None),
    ("class1a", "Class 1-A", "PLAYER_CLASS_ROOM", None),
    ("class2g", "Class 2-G", "FRIEND_02_CLASS_ROOM", None),
    ("class1d", "Class 1-D", "FRIEND_03_CLASS_ROOM", None),
    ("office01", "Director's Office", "PRINCIPALS_ROOM", None),
    ("office02", "Staff Room", "STAFF_ROOM", None),
    ("office03", "Nurse's Office", "HEALTH_ROOM", None),
    ("shop01", "School Store", "SHOP", None),
    ("room01", "Home Ec Room", "HOME_ECONOMICS_ROOM", None),
    ("room03", "Biology Lab", "BIOLOGICAL_ROOM", None),
    ("room02", "Art Room", "ART_ROOM", None),
    ("cafe01", "Cafeteria", "DINING", None),
    ("ground01", "Schoolyard", "SCHOOL_YARD", "map_change_a_sch_ground01_north_entrance"),
)

def command(destination):
    return [destination["area"], *map(str, destination["arrival_xyz"]), "0",
            str(degrees(destination["yaw"])), "0", "", ""]

def row(kind, params, code, args, flags=()):
    result = old.row(kind, params, code, args)
    if flags:
        result["branches"][0]["conds"] = [[cond for f in flags for cond in on(f)]]
    return result

def stage(destination):
    original = (trigger.BIN / old.TABLE).read_bytes()
    stock = trigger.rows(original)
    assert any(c["name"] == "flag_condition" for r in stock if r["kind"] == 10
               for b in r["branches"] for g in b["conds"] for c in g)
    labels = ["xb13_prompt", *(f"xb13_room_{i}" for i in range(len(ROOMS)))]
    categories = ["xb13_hall_dorms", "xb13_classes_offices", "xb13_facilities"]
    page_ranges = ((0, 5), (5, 11), (11, 17))
    def choice(options, base):
        return {"prompt": labels[0], "options": options, "bank": BANK,
                "base": base, "cancel": True}

    choices = {KEY: choice(categories, BASE + 100)}
    rows = [row(1, [ACTOR], 22, [menu.HOST, KEY])]
    for i, (lo, hi) in enumerate(page_ranges):
        page = f"{KEY}_{i}"
        choices[page] = choice(labels[1 + lo:1 + hi], BASE + 20 * i)
        rows.append(row(10, [menu.HOST, str(BASE + 100 + i)], 22, [menu.HOST, page]))
    event = menu.patch(menu.read_stock(), choices)
    menu.check(event, choices)
    rooms = a.rooms()
    path = a.du.event_path(a.HALL)
    actor = a.du.named(ce.ACADEMY, path, "tr0810_middlef", offset=0)
    desk = a.du.named(ce.ACADEMY, path, "map_change_school_reception", offset=0)
    targets = []
    for index, (suffix, _, flag, marker) in enumerate(ROOMS):
        room = "a_sch_" + suffix
        area = rooms[room]
        report = a.du.checked_files(a.BASE / area)
        if marker:
            ending = a.du.named(area, a.du.event_path(room), marker)
        else:
            ending, = report["endpoints"]
        flag = "FSYS_UI_SCHOOL_MAP_" + flag
        args = command(ending)
        rows.append(row(10, [menu.HOST, str(BASE + 20 * next(i for i, (_, hi) in enumerate(page_ranges) if index < hi) + index - next(lo for lo, hi in page_ranges if index < hi))], 73, args, [flag]))
        targets.append({"source_room": room, "flag": flag, "args": args})
    assert len({r["args"][0] for r in targets}) == len(ROOMS)
    keys = {tuple(r["params"]) for r in rows}
    assert not keys & {tuple(r["params"] or []) for r in stock if r["kind"] in (1, 10)}
    assert stock[38]["kind"] == 1 and stock[38]["params"] is None
    table = trigger.append(original, rows, before=38)
    assert trigger.rows(table)[38:38 + len(rows)] == rows
    files = {menu.EVENT: event, "ik_event/bin/" + old.TABLE: table}
    labels_text = ["Where would you like to go?", *(text for _, text, _, _ in ROOMS)]
    labels += categories
    labels_text += ["Hall and dorms", "Classes and offices", "Facilities"]
    lines = [(list(map(ord, text)), 0) for text in labels_text]
    dat, tbl = old.write_dat(lines), old.write_tbl([*labels, "xb13_max"])
    assert old.Msg(dat, tbl).labels == labels
    files[f"ik_message/dat/en/script/{BANK}.dat"] = dat
    files[f"ik_message/dat/en/script/{BANK}.tbl"] = tbl

    aggregate = ce.read_json(XN / "xn-chars-all-03-report.json")
    pieces = ce.read_json(W24 / "chars3g-xnpc-01/keys.json")
    assert PACK in aggregate and PACK in pieces["races"]
    pack_root = W24 / "chars3g-full-02" / PACK
    pack = ce.read_json(pack_root / "pack-manifest.json")
    spawn = dict(id=ACTOR, spawner=ACTOR, template_id=pack["template"]["id"], key=PACK,
                 town="xb13_desk", xyz=actor["xyz"], yaw=actor["yaw"])
    scenes, link, leaves = npc.area_scenes(ce.ACADEMY, [spawn])
    files.update(scenes)
    files.update(npc.shared_files([spawn], {PACK: pack}, leaves, interior=True))

    hall = a.BASE / ce.ACADEMY
    hall_manifest = a.du.checked_files(hall)
    for rel in ce.aliases(ce.root_path(ce.ACADEMY)):
        raw = ce.verified(hall / "romfs" / rel, hall_manifest["files"][rel])
        if not any(dep.endswith("/ce_doors.trscn") for dep in ce.scene.parse(raw)["deps"]):
            raw = ce.add_leaf(raw, ce.ACADEMY)
        files[rel] = npc.patch_root(raw, ce.ACADEMY, link)

    paths = ce.aliases(ce.leaf_path(ce.ACADEMY))
    overlay = a.BASE / "overlay" / "romfs"
    pairs = list(a.pairs().values())
    for rel in paths:
        current = ce.scene.parse((overlay / rel).read_bytes())["objects"]
        patched = 0
        for obj in current:
            name = ce.objects.name(obj)
            if not name.startswith("eh_door") or not name.endswith("a"):
                continue
            index = int(name[len("eh_door"):-1])
            here = pairs[index][0]
            x, y, z = [j - k for j, k in zip(desk["xyz"], here["xyz"], strict=True)]
            yaw = here["yaw"]
            local = (cos(yaw)*x - sin(yaw)*z, y, sin(yaw)*x + cos(yaw)*z)
            point, = [c for c in obj["children"] if ce.objects.name(c) == "ExitPoint"]
            point["payload"] = ce.scene.patch_floats(point["payload"], 1, local)
            patched += 1
        assert patched >= len(ROOMS) - 1
        files[rel] = ce.leaf(current)

    a.du.publish(destination, files, {
        "targets": targets, "receptionist": spawn, "return_xyz": desk["xyz"],
        "requires": [str(a.BASE), str(pack_root), str(XN)],
        "merge": "merge winning trigger_global, event_ik, NPC tables and EH registry before mounting",
        "limits": "Result rows enforce flags. Menu currently shows all labels. English labels. Native behavior unverified.",
    })

if __name__ == "__main__":
    stage(Path(sys.argv[1]))




