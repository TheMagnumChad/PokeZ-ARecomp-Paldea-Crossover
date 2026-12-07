"""Unmounted command-73 adapters for Area Zero panels and the League rooftop."""
from pathlib import Path
import sys
import UV_replay as uv
import VC2_league as league
import VC2_interview as locale
from XB13_academy import a, old, command, menu, row, trigger

def panels(destination):
    manifest = uv.ce.read_json(uv.area.STAGE / "manifest.json")
    rooms = [("a_w23_i01", "Zero Gate", manifest["routes"]["zero-gate"][1])]
    rooms += [(f"a_w23_i{i}", f"Research Station {i-10}",
               manifest["routes"][f"a_w23_i{i}"][1]) for i in range(11, 15)]
    bank = "xb13_area_zero"
    labels = ["xb13_az_prompt", *(f"xb13_az_room_{i}" for i in range(len(rooms)))]
    rows, menus = [], {}
    for origin, (source, _, _) in enumerate(rooms):
        key, base = f"W25C_xb13_az_{origin}", 29500 + 10 * origin
        options = [i for i in range(len(rooms)) if i != origin]
        menus[key] = dict(prompt=labels[0], options=[labels[1+i] for i in options],
                          bank=bank, speaker=None, base=base, cancel=True)
        rows.append(row(3, [source + "_warppanel01"], 22, [menu.HOST, key]))
        for i, target in enumerate(options):
            source_room, _, ending = rooms[target]
            flag = "XB13_AZ_PANEL_UNLOCKED_" + source_room.upper()
            rows.append(row(10, [menu.HOST, str(base+i)], 73, command(ending), [flag]))
    event = menu.patch(menu.read_stock(), menus)
    menu.check(event, menus)
    original = (trigger.BIN / old.TABLE).read_bytes()
    stock = trigger.rows(original)
    assert not ({tuple(r["params"] or []) for r in stock if r["kind"] in (3,10)}
                & {tuple(r["params"]) for r in rows})
    table = trigger.append(original, rows)
    assert trigger.rows(table)[-len(rows):] == rows
    lines = [(list(map(ord, text)), 0) for text in ("Choose a destination.", *(t for _,t,_ in rooms))]
    dat, tbl = old.write_dat(lines), old.write_tbl([*labels, "xb13_az_max"])
    assert old.Msg(dat, tbl).labels == labels
    a.du.publish(destination, {
        menu.EVENT: event, "ik_event/bin/" + old.TABLE: table,
        f"ik_message/dat/en/script/{bank}.dat": dat, f"ik_message/dat/en/script/{bank}.tbl": tbl,
    }, {"requires": [str(uv.area.STAGE), str(uv.CRATER)],
        "merge": "Compose with winning trigger_global and event_ik",
        "open": "Bind panel names to interactable port objects and register/write the per-panel unlock mirrors. Unlocked rows dispatch. Hidden labels and native behavior remain unverified."})

def rooftop(destination):
    sites = {}
    routes = league.routes(sites)
    _, _, rows = locale.commands(routes, sites)
    selected, = [r for r in rows if r["kind"] == 10 and (r["params"] or [])[-1:] == ["34130"]]
    before = a.ce.json_bytes(selected)
    selected["branches"][0]["cmds"] = [[{"code": 73, "params": command(routes["league-roof"][1])}]]
    assert selected["branches"][0]["conds"] and selected["branches"][0]["cmds"][0][0]["code"] == 73
    a.du.publish(destination, {"xb13/league-roof-row.json": a.ce.json_bytes(selected)},
        {"requires": ["VC2 league-03", "registered outdoor Paldea area and rooftop support"],
         "merge": "Replace exact VC2 confirmation row in winning result table. Preserve decline and Geeta return.",
         "replace_sha256": a.ce.digest(before), "row_key": selected["params"]})

def replace_rooftop_row(original, layer):
    """Merge the one published result delta into the winning VC2 table."""
    manifest = a.du.checked_files(layer)
    logical = "xb13/league-roof-row.json"
    payload = a.ce.verified(layer / "romfs" / logical, manifest["files"][logical])
    import json
    replacement = json.loads(payload)
    rows = trigger.rows(original)
    hit, = [i for i, row in enumerate(rows)
            if row["kind"] == 10 and row["params"] == manifest["row_key"]]
    if a.ce.digest(a.ce.json_bytes(rows[hit])) != manifest["replace_sha256"]:
        raise ValueError("Winning VC2 rooftop row differs from the pinned source")
    positions = trigger.F._rows(original)
    build = trigger.Builder(max(1 << 16, 2 * len(original)))
    build.prepend_raw(original, 8)
    base = build.offset()
    offsets = [base - at for at in positions]
    offsets[hit] = trigger.emit_row(build, replacement)
    out = build.finish(build.table(1, [(0, "offset", build.vector_of_offsets(offsets))]))
    rows[hit] = replacement
    if trigger.rows(out) != rows or out[len(out)-base:len(out)-base+len(original)] != original:
        raise ValueError("League rooftop replacement failed readback")
    return out

if __name__ == "__main__":
    {"panels": panels, "rooftop": rooftop}[sys.argv[1]](Path(sys.argv[2]))

