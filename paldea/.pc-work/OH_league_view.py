"""Route the existing DW League mount directly into its battle room for view QA."""

from pathlib import Path

import DK_run
import za_w4_area_layer as travel


def mount(value, data):
    room = value["view_room"]
    release = DK_run.release_for(value)
    if room not in getattr(release, "ROOMS", ()):
        raise ValueError(f"League view room is absent from the mounted stage: {room}")

    state = DK_run.mount(value, data)
    logical = travel.jump.PATH
    original = travel.route(value["area"], value["travel_position"])[logical]
    target, = [
        path / logical
        for path in Path(data).glob("mods/*/romfs")
        if (path / logical).is_file()
    ]
    if target.stat().st_nlink != 1 or target.read_bytes() != original:
        raise ValueError("Expected the private W4 jump table from the League mount")
    target.write_bytes(travel.route(room, value["view_position"])[logical])
    return dict(state, view_room=room, view_position=value["view_position"])
