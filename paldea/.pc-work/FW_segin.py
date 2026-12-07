"""Prepare private Segin placement inputs and W7 gate-state rows."""
import json
from pathlib import Path

from EG_star_data import OUT
from W7_sv_registration import append_rows, rows


def gate_files(xyz):
    import W6C_build as b
    import W6C_trigger as trig
    import W6T_trainers as w
    import W25C_menu as menu
    from W25_gym_tests import branch, SET, LANGS
    from W17_msg import write_dat, write_tbl
    import W4_scene_write as scene

    npc, spawner, bank = "npc_fw_segin", "spawner_pld_fws_00000000", "fw_segin"
    member = [(npc, spawner, 124)]
    asset, placement, transform = (b.L[k] + ".bin" for k in ("asset", "placement", "transform"))
    files = {}
    files[asset], ids = b.build_asset(member)
    files[placement], _ = b.build_placement(member, ids)
    files[transform], _ = b.build_transform([(spawner, xyz, [0., 0., 0.])])
    actor = dict(spawner=spawner, court="bae_pld_fws_0000", za_xyz=xyz, za_rot=[0., 0., 0.],
                 tile=w.tile_of(xyz[0], xyz[2]))
    actors, _ = w.scene_files([actor], namespace="fws")
    files.update({k:v for k,v in actors.items() if "/bae_pld_" not in k})
    holder = b.HOLDER
    for suffix in ("", "_0"):
        files[f"{w.SCN}/p1_wrld/sub_scene/p1_wrld_fws_npc/{holder}_/{holder}{suffix}.trscn"] = scene.write(b.holder_scene())
    key = menu.key("segin")
    labels = ["msg_fw_prompt", "msg_fw_yes", "msg_fw_no"]
    strings = ["Start Star Barrage?", "Yes", "No"]
    menus = {key: dict(menu="Ev_fw_segin", prompt=labels[0], options=labels[1:], bank=bank, speaker=npc,
                       base=9600, cancel=True, sv_prompt=strings[0], sv_options=strings[1:])}
    files[menu.EVENT] = menu.patch(menu.read_stock(), menus)
    menu.check(files[menu.EVENT], menus)
    for lang in LANGS:
        prefix = f"ik_message/dat/{lang}/script/{bank}"
        files[prefix+".dat"] = write_dat([(tuple(map(ord, s))+(0,), 0) for s in strings])
        files[prefix+".tbl"] = write_tbl(labels+[f"msg_{bank}_max"])
    talk = dict(kind=1, params=[npc], branches=[branch([], SET("FSYS_FW_SEGIN_READY"), {"code":22,"params":[menu.HOST,key]})])
    result = dict(kind=10, params=[menu.HOST,"9600"], branches=[branch([], SET("FEVT_FW_SEGIN_STARTED"))])
    files[b.NPC_TALK], _ = b.build_npc_talk([npc])
    files[b.MAP_TRIGGER] = trig.append(b.build_map_talk([talk]), [result], before=0)
    return files

def main():
    base = json.loads(OUT.read_bytes())["bases"]["Segin"]
    points = base["rush_candidate"]["za_grunt_points"]
    if len(points) != 48:
        raise ValueError("Segin placement census changed")
    stage = OUT.parents[2] / "chatgpt/FW/segin"
    stage.mkdir(parents=True, exist_ok=True)
    member = Path("romfs/ik_event/bin/flag/system_flag.bin")
    stock = OUT.parents[2] / "claude2/w7-sv-flags-01/mods/w7-sv-flags" / member
    flags = ["FSYS_FW_SEGIN_READY", "FEVT_FW_SEGIN_STARTED"]
    original = stock.read_bytes()
    _, names = rows(original)
    if any(flag in names for flag in flags) or len(names) + len(flags) > 2048:
        raise ValueError("Incompatible W7 flag base")
    dest = stage / member
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(append_rows(original, flags))
    from W4_area_import import resolve, tile_of
    from W6T_trainers import enum_maps, SV_TRDATA
    from W9_flat import Schema
    from W5D_build_spawns import project, w12_inputs, w16_stems, f32

    schema = SV_TRDATA + ".bfbs"
    numbers = enum_maps(Schema(resolve([schema])[schema][1]))["DevID"]
    inputs = w12_inputs()
    import EZ_w16 as ez
    from W5D_build_spawns import W16_CATALOGUE
    from W16_flatwalk import Walk
    catalogue, = [r for r in ez.manifest(ez.REV)["files"] if r["logical_path"] == W16_CATALOGUE]
    body = ez.di.verified(ez.REV/catalogue["relative_file"], catalogue["sha256"])
    stems = w16_stems().intersection(Walk(body).root()["f0"])
    species = sorted({(p["devId"], p["formNo"]) for unit in base["grunt_units"] for p in unit})
    pool = []
    for ordinal, (symbol, form) in enumerate(species):
        dev = numbers[symbol]
        slot = inputs["remap"]["map"].get(str(dev), dev)
        if f"{slot:04d}_{form:02d}_00" not in stems:
            raise ValueError(f"Missing W16 record for {symbol}")
        pool.append((ordinal, slot, form, 10, 15, 0, 1, 15, ""))
    tiles = {tile_of(x, z) for x, _, z in points.values()}
    zone = "p1_wrld_wild_sg01"
    placements = [(i, tuple(map(f32, points[f"PPPoint_{i}"])), (None, 0, None), tuple(pool)) for i in range(len(points))]
    tables = project("sg", zone, "sg01", placements, single=True)
    (stage / "wild-rows.json").write_text(json.dumps(tables, indent=2))
    import AO_build_spawns as ao
    import W5D_build_spawns as wild
    import DT_town_npcs as towns
    names = dict(area="p1_wrld", carrier="sg01", zone=zone, leaf=zone+"_pokemon_spawner",
                 base=f"{towns.za.SCN}/p1_wrld/sub_scene/p1_wrld_zone")
    scenes = wild.ZoneScenes(None, scene_names=names)
    stock = {key: ao.za_table(key) for key in ao.LOGICAL}
    encoded = ao.encode_tables(stock, tables) | scenes.zone_tables()
    objects = [(r["Name"], [r["Position"][axis] for axis in "XYZ"]) for r in tables["transform"]]
    files = scenes.files({"yard": objects}, smoke=True)
    files.update({path: pair[0] for path, pair in encoded.items()})
    # The EG entrance actors have no recovered world pose. Place the observation
    # gate alongside the first yard point, clear of its spawner.
    x, y, z = points["PPPoint_0"]
    gate_xyz = [f32(x+3), f32(y), f32(z)]
    files.update(gate_files(gate_xyz))
    for path, body in files.items():
        target = stage / "romfs" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    x, y, z = gate_xyz
    control = dict(label="fw1", stop_frame=6100, capture_frames=[4220,4700,4940,5200,5600,6000],
                   input="900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10,4520:B:10,4610:STICK_UP:5,4680:A:10,4880:A:10,5090:B:10,5320:STICK_RIGHT:60",
                   trace_reads=True, supplied_save_seed="lumiose-open-01",
                   w4_area_ingredient=dict(area="p1_wrld", travel_position=[x,y,z+1.0]))
    (stage/"control.json").write_text(json.dumps(control, indent=2))
    plan = dict(gate_xyz=gate_xyz, tiles=sorted(tiles), points=points, candidate_units=base["grunt_units"], gate=base["gate"],
                prompt="Start Star Barrage?", flags=flags)
    (stage / "placement-input.json").write_text(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()
