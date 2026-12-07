"""Unmounted data ingredients for the player dorm and Area Zero panels."""
from copy import deepcopy
from pathlib import Path
import sys

import GC_stage as seals
import UV_replay as uv
import W25_glaseado as positions
from W25b_tests import position_boxes
from W7_sv_registration import append_rows, rows as flag_rows
from XB13_academy import a, ce, command, old, row, trigger

TABLE = "ik_event/bin/" + old.TABLE
REG = positions.REG
FLAG = "ik_event/bin/flag/system_flag.bin"

def box(name, xy, kind):
    return dict(name=name, xyz=xy, rot=[0, 0, 0], size=[2.2, 2.0, 2.2], kind=kind)

def registry():
    from W9_archive import Game
    with Game("za") as game:
        return game.read_required(REG)

def table_with(data, rows):
    previous = trigger.rows(data)
    keys = {(r["kind"], tuple(r["params"] or [])) for r in rows}
    assert len(keys) == len(rows)
    assert not keys & {(r["kind"], tuple(r["params"] or [])) for r in previous}
    output = trigger.append(data, rows)
    assert trigger.rows(output) == previous + rows
    return output

def dorm(destination):
    source = "a_sch_dorm01"
    area = a.rooms()[source]
    endpoint = a.du.named(area, a.du.event_path(source), "event_pos_talk_bed", offset=0)
    name = "xb14_dorm_bed"
    bed = box(name, endpoint["xyz"], "interact")
    original = (trigger.BIN / old.TABLE).read_bytes()
    stock = trigger.rows(original)
    donor, = [r for r in stock if r["kind"] == 4 and r["params"] == ["pos_t1_i001_2_bed_000"]]
    call = deepcopy(donor)
    call["params"] = [name]
    assert call["branches"][0]["cmds"] == [[{"code": 22, "params": ["BedEvent"]}]]
    link = a.BASE / "contacts"
    report = a.du.checked_files(link)
    files = {p: ce.verified(link / "romfs" / p, report["files"][p])
             for p in ce.aliases(ce.leaf_path(area))}
    files[REG] = position_boxes(registry(), [bed], area=area)
    files[TABLE] = table_with(original, [call])
    a.du.publish(destination, files, {"area": area, "bed": bed,
        "requires": [str(a.BASE), "xb13-academy-menu-02c and its hall return leaf"],
        "merge": "merge position registry and trigger_global against winners",
        "box_access": "Use stock pause-menu Boxes where the save has unlocked it. No direct box event bound.",
        "limits": "Stock BedEvent retains its original prompt and time/royale behavior. Custom-room animation, recovery and return not native-proven."})

def panels(destination):
    source = ce.PRIVATE / "xb13-area-zero-panels-01b"
    base_members = a.du.checked_files(source)["files"]
    original = (trigger.BIN / old.TABLE).read_bytes()
    staged = ce.verified(source / "romfs" / TABLE, base_members[TABLE])
    base = trigger.rows(original)
    rows = trigger.rows(staged)
    assert rows[:len(base)] == base
    additions = rows[len(base):]
    areas = ["p1_uvg1", *(f"p1_ei{i}" for i in range(11, 15))]
    sv_rooms = ["a_w23_i01", *(f"a_w23_i{i}" for i in range(11, 15))]
    unlock = dict(zip(areas, [seals.SEALS[0], *seals.SEALS], strict=True))
    seen = {area: f"PLD_XB14_AZ_SEEN_{i}" for i, area in enumerate(areas)}
    stage = ce.read_json(uv.area.STAGE / "manifest.json")
    endpoints = [stage["routes"]["zero-gate"][1],
                 *(stage["routes"][room][1] for room in sv_rooms[1:])]
    placed, landings = [], {}
    reg = registry()
    for area, room, endpoint in zip(areas, sv_rooms, endpoints, strict=True):
        assert endpoint["area"] == area
        path = a.du.event_path(room)
        marker = "event_pos_warp_" + room.rsplit("_", 1)[1]
        panel = a.du.named(area, path, marker, offset=0)
        landing = a.du.named(area, path, "event_warp_point", offset=0)
        landings[area] = command(landing)
        panel_box = box(marker, panel["xyz"], "interact")
        arrive = box(f"xb14_arrive_{area}", endpoint["arrival_xyz"], "contact")
        arrive["size"] = [4, 3, 4]
        reg = position_boxes(reg, [panel_box, arrive], area=area)
        placed.append(dict(area=area, panel=panel_box, first_arrival=arrive))
        writer = row(5, [arrive["name"]], 8, [seen[area], "TRUE"])
        writer["branches"][0]["conds"] = [[{"name": "flag_condition", "op": 2, "params": [seen[area]]}]]
        additions.append(writer)
    for result in additions:
        if result["kind"] == 3:
            source_name, = result["params"]
            room = source_name.removesuffix("_warppanel01")
            result["kind"] = 4
            result["params"] = ["event_pos_warp_" + room.rsplit("_", 1)[1]]
        elif result["kind"] == 10:
            cmd, = result["branches"][0]["cmds"][0]
            target = cmd["params"][0]
            cmd["params"] = landings[target]
            result["branches"][0]["conds"] = [[{"name": "flag_condition", "op": 1,
                                                 "params": [unlock[target]]}]]
    count = {kind: sum(r["kind"] == kind for r in additions) for kind in (4,5,10)}
    assert count == {4:5,5:5,10:20}
    flag_table = seals.flags()
    _, existing = flag_rows(flag_table)
    assert all(name in existing for name in unlock.values())
    flags = append_rows(flag_table, list(seen.values()))
    assert flag_rows(flags)[1] == existing + list(seen.values())
    files = {p: ce.verified(source / "romfs" / p, stamp)
             for p, stamp in base_members.items() if p != TABLE}
    files.update({REG:reg, TABLE:table_with(original, additions), FLAG:flags})
    a.du.publish(destination, files, {"placed": placed, "arrival_flags": seen,
        "seal_gates": unlock, "row_counts": count,
        "requires": [str(uv.area.STAGE), str(uv.CRATER), "GC station seal writers and merged W7 flags"],
        "merge": "merge registry, trigger_global, event_ik and system_flag with winners",
        "source": "SV main 0.2335 valid_condition (common_1070, common_1070, common_1090, common_1110, common_1130)",
        "limits": "Arrival only records reaching the station. It does not clear the seal. Native behavior unverified."})

if __name__ == "__main__":
    {"dorm": dorm, "panels": panels}[sys.argv[1]](Path(sys.argv[2]))

