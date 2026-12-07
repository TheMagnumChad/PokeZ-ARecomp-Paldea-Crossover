"""Compose private Academy staff using the existing DT interior generator."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
import DT_town_npcs as dt
from CH_native import HEAL, MART
from XB13_academy import a, ce, old
from EK5_stage import on, off
from W6C_trigger import rows
import W25C_menu as menus

TEMP = Path("D:/Games/Paldea/temp/xb")
ROOT = ce.PRIVATE
PACKS = ROOT / "w24/chars3g-full-02"
COURSE = [
    ("event_npc_common_0240_teacher", "tr0140_tecology-tr0140_00", "common_0240", "common_0240_teacher_00"),
    ("event_kizuna_bio_teacher", "tr0140_tecology-tr0140_00", "kizuna_ecology_a", "kizuna_ecology_a_01"),
    ("tr0430_chef", "tr0430_chef-tr0430_00", None, None),
    ("tr0810_middlef", "tr0810_middlef-tr0810_00_00", None, None),
    ("event_npc_kizuna_head_teacher", "tr0080_principal-tr0080_00", "kizuna_head_a", "kizuna_head_a_01"),
    ("event_kizuna_math_teacher", "tr0100_tmath-tr0100_00", "kizuna_math_a", "kizuna_math_a_01"),
    ("event_kizuna_history_teacher", "tr0110_thistory-tr0110_00", "kizuna_history_a", "kizuna_history_a_01"),
    ("event_kizuna_language_teacher", "tr0150_tlanguage-tr0150_00", "kizuna_language_a", "kizuna_language_a_01"),
    ("event_kizuna_health_teacher", "tr0120_tnursing-tr0120_00", "kizuna_health_a", "kizuna_health_a_01"),
    ("event_kizuna_battle_teacher", "tr0090_tbattle-tr0090_00", "kizuna_battle_a", "kizuna_battle_a_01"),
    ("event_kizuna_home_heacher", "tr0130_thome-tr0130_00", "kizuna_home_a", "kizuna_home_a_01"),
    ("event_kizuna_art_teacher", "tr0160_dragon-tr0160_00", "kizuna_dragon_a", "kizuna_dragon_a_01"),
]

def food():
    from HC_shop_menus import compass_text, plain
    from W17_dex import SV_LANG
    bank="xba1"
    files={}
    for lang, src in SV_LANG.items():
        def book(stem):
            path=f"message/dat/{src}/{stem}"
            raw=dt.towns._violet([path+".dat",path+".tbl"])
            messages=old.Msg(raw[path+".dat"],raw[path+".tbl"])
            return {k:messages.get(k) for k in messages.labels} | compass_text(src,stem)
        prompts=book("common/shop_restaurant")
        dishes=book("common/restaurant_menu")
        option_keys=[f"restaurant10_name_{i:02}" for i in range(5)]
        if not all(k in dishes for k in option_keys) or "msg_restaurant10_00" not in prompts:
            raise ValueError(f"Missing retail cafeteria labels for {src}")
        lines=[prompts["msg_restaurant10_00"],*(dishes[k] for k in option_keys)]
        dat=old.write_dat([(plain(units),flag) for units,flag in lines])
        tbl=old.write_tbl(["xba_prompt",*(f"xba_dish{i}" for i in range(5)),"xba_max"])
        files[f"ik_message/dat/{lang}/script/{bank}.dat"]=dat
        files[f"ik_message/dat/{lang}/script/{bank}.tbl"]=tbl
    config={"W25C_xba_cafe":dict(prompt="xba_prompt", options=[f"xba_dish{i}" for i in range(5)],
                                 bank=bank, speaker=None,base=29620,cancel=True)}
    body=menus.patch(menus.read_stock(),config)
    menus.check(body,config)
    files[menus.EVENT]=body
    return files

def build(destination):
    source=json.loads((TEMP/"xb15-academy-source-actors-class.json").read_bytes())
    aggregate=json.loads((ROOT/"xn-chars-all-03/xn-chars-all-03-report.json").read_bytes())
    pieces=json.loads((ROOT/"w24/chars3g-xnpc-01/keys.json").read_bytes())["races"]
    mapped, packs, missing, lines_open = [],{},[],[]
    areas=a.rooms()
    for i,(name,key,bank,label) in enumerate(COURSE):
        options=[r for r in source if r["name"]==name and
                 (name!="tr0810_middlef" or r["room"]=="a_sch_shop01")]
        by_pose={(tuple(r["xyz"]),r["yaw"],r["room"]):r for r in options}
        rec,=by_pose.values()
        path=PACKS/key/"pack-manifest.json"
        if not path.is_file() or (key not in aggregate and key not in pieces):
            missing.append((name,key)); continue
        pack=json.loads(path.read_bytes()); packs[key]=pack
        assert pack["key"]==key
        actor="npc_dt_jacqbio" if name=="event_kizuna_bio_teacher" else f"npc_xb15_staff_{i:02}"
        talk=[dict(kind="talk",bank=bank,label=label,condition=0)] if bank else rec["lines"][:1]
        item=dict(rec,id=actor,spawner=f"spawner_dt_xb15staff{i:04}",town="academy",
                  area=areas[rec["room"]],key=key,template_id=pack["template"]["id"],lines=talk)
        assert len(item["spawner"])==24
        mapped.append(item)
    requested={r["area"]:["academy"] for r in mapped}
    initial_shared=dt.shared_files
    rewards=json.loads((ROOT/"wj-jacq-bio-01/rows.json").read_bytes())["talk"]
    service_events={"event_kizuna_health_teacher":HEAL,"tr0810_middlef":MART}
    cafeteria={}
    try:
        cafeteria=food()
        service_events["tr0430_chef"]="W25C_xba_cafe"
    except (ValueError,KeyError,TypeError,AttributeError) as ex:
        lines_open.append(f"cafeteria menu: {ex}")
    for item in mapped:
        if not item["lines"]:
            continue
        try: dt.message_files([item])
        except (ValueError,KeyError,TypeError,AttributeError) as ex:
            lines_open.append(f"{item['name']}: {ex}")
            item["lines"]=[]
    def order_talk(selected):
        tables=dt.talk_tables(selected)
        stock=dt.za._za(dt.za.MAP_TRIGGER)
        base=rows(stock)
        generated=rows(tables[dt.za.MAP_TRIGGER])
        assert generated[:len(base)]==base
        additions={r["params"][0]:r for r in generated[len(base):]}
        for actor in selected:
            event=service_events.get(actor["name"])
            if not event:
                continue
            r=old.row(1,[actor["id"]],22,[menus.HOST,event])
            if actor["name"]=="event_kizuna_health_teacher" and actor["lines"]:
                normal=additions[actor["id"]]["branches"][0]["cmds"][0]
                r["branches"][0]["cmds"][0]=[*normal,*r["branches"][0]["cmds"][0]]
            additions[actor["id"]]=r
        if "npc_dt_jacqbio" in additions:
            inherited=additions["npc_dt_jacqbio"]
            branches=[]
            for reward in rewards:
                cond=reward["condition"]
                cmds=[dict(code=c["command"],params=[*map(str,c["give"])] if "give" in c else [c["set"],"TRUE"])
                      for c in reward["commands"]]
                branches.append(dict(conds=[on(cond["on"]),off(cond["off"])],cmds=[cmds]))
            inherited["branches"]=branches+inherited["branches"]
        tables[dt.za.MAP_TRIGGER]=dt.za.build_map_talk(list(additions.values()),base=stock)
        return tables

    def shared(selected, claimed_packs, leaves, *, interior=False):
        return (initial_shared(selected,claimed_packs,leaves,interior=interior)
                | order_talk(selected) | dt.message_files(selected) | cafeteria)

    initial_scenes=dt.area_scenes
    def area_scenes(area, selected):
        files, link, leaves=initial_scenes(area, selected)
        room=a.BASE/area
        report=a.du.checked_files(room)
        for rel in ce.aliases(ce.root_path(area)):
            raw=ce.verified(room/"romfs"/rel,report["files"][rel])
            files[rel]=dt.patch_root(raw,area,link)
        return files,link,leaves

    with patch.object(dt,"area_scenes",area_scenes), patch.object(dt,"release_dir",lambda label: destination), patch.object(dt,"resolve",lambda _: (mapped,[],packs)), \
         patch.object(dt,"shared_files",shared), patch.object(dt.cast,"ROOT",PACKS):
        report=dt.stage("dt-xb15-academy-staff",mapped,requested,interior=True)
    (TEMP/("xb15-staff-dependencies-"+destination.name.rsplit("-",1)[-1]+".json")).write_text(json.dumps({
        "stage":str(destination), "missing_packs":missing, "open_lines":lines_open,
        "service_events":service_events, "areas":list(report["areas"]),
        "requires":["EH rooms", "XN character overlay", "merge DT tables", "CH heal/mart event prefix",
                    "WJ reward flag and milestone writers", "attach DT area scene links to winning EH roots"],
        "limits":"HC-style cafeteria is a browse menu. School Store uses CH stock mart catalogue pending exact school stock."
    },indent=2),encoding="utf-8")

if __name__=="__main__":
    build(Path(sys.argv[1]))

