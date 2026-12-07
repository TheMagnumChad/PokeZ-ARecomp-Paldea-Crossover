"""Unmounted Academy command-73 control for two already staged Academy rooms."""
from pathlib import Path
from math import degrees

import EH_academy_rooms as academy
import W25C_menu as menu
import W6C_trigger as trigger
ZA_LANGS = ("en",)
from W17_msg import Msg, write_dat, write_tbl

BANK = "xb12_academy"
ACTOR = "xb12_academy_desk"
KEY = "W25C_xb12_academy"
RESULT = 29260
TABLE = "trigger/global/trigger_global.bin"
FORCE = {"name": "force_condition", "op": None, "params": None}
ROOMS = (("a_sch_cafe01", "Cafeteria"), ("a_sch_class1a", "Class 1-A"))

def row(kind, params, code, args):
    return {"kind": kind, "params": params,
            "branches": [{"conds": [[FORCE]], "cmds": [[{"code": code, "params": args}]]}]}

def stage(destination):
    original = (trigger.BIN / TABLE).read_bytes()
    stock = trigger.rows(original)
    for index, area in ((12, "t1_i001"), (13, "t1_i001_4"), (14, "t1"),
                        (15, "t1_i006_1"), (16, "t1_i006_2")):
        command, = stock[index]["branches"][0]["cmds"][0]
        assert stock[index]["kind"] == 10 and command["code"] == 73 and command["params"][0] == area
    labels = ["xb12_floor_prompt", "xb12_floor_cafe", "xb12_floor_class"]
    choices = {KEY: {"prompt": labels[0], "options": labels[1:], "bank": "script/" + BANK,
                     "speaker": None, "base": RESULT, "cancel": True}}
    event = menu.patch(menu.read_stock(), choices)
    menu.check(event, choices)
    rooms = academy.rooms()
    rows = [row(1, [ACTOR], 22, [menu.HOST, KEY])]
    targets = []
    for index, (room, _) in enumerate(ROOMS):
        area = rooms[room]
        report = academy.du.checked_files(academy.BASE / area)
        endpoint, = report["endpoints"]
        x, y, z = endpoint["arrival_xyz"]
        args = [area, str(x), str(y), str(z), "0", str(degrees(endpoint["yaw"])), "0", "", ""]
        rows.append(row(10, [menu.HOST, str(RESULT + index)], 73, args))
        targets.append(args)
    assert not ({tuple(r["params"] or []) for r in stock if r["kind"] in (1, 10)}
                & {tuple(r["params"]) for r in rows})
    table = trigger.append(original, rows, before=38)
    assert trigger.rows(table)[38:41] == rows
    strings = ["Where would you like to go?", *(title for _, title in ROOMS)]
    lines = [(list(map(ord, label)), 0) for label in strings]
    dat, tbl = write_dat(lines), write_tbl([*labels, "xb12_floor_max"])
    assert Msg(dat, tbl).labels == labels
    files = {menu.EVENT: event, "ik_event/bin/" + TABLE: table}
    for lang in ZA_LANGS:
        files[f"ik_message/dat/{lang}/script/{BANK}.dat"] = dat
        files[f"ik_message/dat/{lang}/script/{BANK}.tbl"] = tbl
    academy.du.publish(destination, files, {
        "required_rooms": str(academy.BASE),
        "targets": targets,
        "actor_binding_required": ACTOR,
        "scope": "two-destination private control; English labels; story filtering and door-animation operands unverified",
        "merge": "compose event_ik and trigger_global with winning layers before mounting",
    })

if __name__ == "__main__":
    import sys
    stage(Path(sys.argv[1]))


