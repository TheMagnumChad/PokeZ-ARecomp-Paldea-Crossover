"""Opt-in launcher route for a lead-sealed interactive Paldea build.

The observed QA hosts require scripted or hidden input. Their receipts cannot
satisfy this contract. Stage the host, profile and atlas files under
za/paldea-play, mount gameplay layers under its data/mods, then seal the exact
interactive host, game DLL and required asset digests in profile.json.
"""
import json

FLAGS = {
    "LARECOMP_QA_STATION_ROOM_RETURN": "1",
    "LARECOMP_QA_READY_TRACE": "1",
    "LARECOMP_QA_DEFER_CLERK": "1",
    "LARECOMP_QA_CLERK_UNPAUSE": "1",
    "LARECOMP_QA_CLERK_WRITER": "warm",
    "LARECOMP_QA_TAXI_RIDE": "1",
    "LARECOMP_QA_ACADEMY_GRADE": "1",
    "LARECOMP_QA_ACADEMY_SOFT_SHOULDER": "1",
    "LARECOMP_ZA_MAP_REGION_PAD": "1",
    "LARECOMP_QA_MAP_REGION_RENDER": "1",
}
CONTRACT = "paldea-interactive-v1"
ATLASES = {
    "LARECOMP_QA_MAP_ATLAS_LUMIOSE": "lumiose-atlas.bin",
    "LARECOMP_QA_MAP_ATLAS_PALDEA": "paldea-atlas.bin",
}
STATION = "data/mods/paldea-station-prompt/romfs/"
WORLD = "data/mods/paldea-world/romfs/"
REQUIRED = (
    STATION + "ik_message/dat/English/script/byebye.tbl",
    STATION + "ik_message/dat/English/script/byebye.dat",
    WORLD + "ik_message/dat/English/script/taxi.dat",
    WORLD + "ik_event/bin/event_taxi_data/taxi_destination_data.bin",
    WORLD + "world/ik_scene/field/area/p1_acad_/p1_acad_0.trscn",
    WORLD + "world/ik_data/field/area/field_scene_area/field_scene_area_array.bin",
    *ATLASES.values(),
)


def player_route(config, data, library, *, safe_output, require_files, file_hash):
    enabled = config.get("za_paldea_private", False)
    if type(enabled) is not bool:
        raise ValueError("Set za_paldea_private to true or false.")
    if not enabled:
        return None
    if config.get("za_station_return", False):
        raise ValueError("Choose one private Z-A travel profile.")
    base = safe_output(data, "paldea-play")
    play_data = safe_output(base, "data")
    host = safe_output(base, "lasrecomp.exe")
    record = safe_output(base, "profile.json")
    assets = {name: safe_output(base, name) for name in REQUIRED}
    require_files(host, record, *assets.values())
    info = json.loads(record.read_text(encoding="utf-8"))
    if not isinstance(info, dict) or info.get("contract") != CONTRACT:
        raise ValueError("Prepare a lead-verified interactive Paldea build for normal Play.")
    if (file_hash(host) != info.get("host_sha256")
            or file_hash(library) != info.get("library_sha256")
            or {name: file_hash(path) for name, path in assets.items()} != info.get("assets")):
        raise ValueError("The private Paldea host, game library, or required assets changed.")
    return host, FLAGS | {"LARECOMP_DATA_ROOT": str(play_data)} | {
        flag: str(assets[name]) for flag, name in ATLASES.items()
    }
