"""Stage EK speech dispatch and progression flag registrations over W6C Fix 19."""
import argparse

import EK_stage1 as ek
from W7_sv_registration import append_rows, rows
from W9_archive import fnv

w = ek.w
NPCS = [*ek.NPCS, "npc_pld_ek_mom", "npc_pld_ek_beach_legend"]
FLAGS = [*ek.FLAGS, "PLD_EK_BEACH_LEGEND_MET"]
ROOT = ek.ROOT.parent / "fv01"


def payload():
    w.use_stage(w.TRAINER_STAGE_20)
    paths = (w.MAP_TRIGGER, w.NPC_TALK, w.L["flags"])
    base = {path: (w.ROMFS / path).read_bytes() for path in paths}
    stock = w._za(w.L["talk"])
    speech = w.T.rows(stock)[w.T.wildcard_talk_index(stock)]
    triggers = [dict(speech, params=[npc]) for npc in NPCS]
    files = w.talk_tables(triggers, base)
    flag_path = w.L["flags"]
    files[flag_path] = append_rows(base[flag_path], FLAGS)
    _, names = rows(files[flag_path])
    if len(names) > 2048 or len(set(map(fnv, names))) != len(names):
        raise ValueError("Flag capacity or hash collision")
    if w.T.rows(files[w.MAP_TRIGGER])[-len(triggers):] != triggers:
        raise ValueError("Map dispatch readback failed")
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    files = payload()
    if not check:
        ROOT.mkdir(exist_ok=False)
    for path, body in files.items():
        target = ROOT / "overlay/mods/ek-fv01/romfs" / path
        if not check:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
        if target.read_bytes() != body:
            raise ValueError(f"Stage mismatch at {path}")
