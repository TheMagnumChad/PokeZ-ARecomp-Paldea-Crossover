"""Build a private EK opening delta over the sealed W6C Fix 7 layer."""
import argparse
from pathlib import Path

import W6C_build as w
from W7_sv_registration import append_rows, rows
from W9_archive import fnv

BEATS = ("BEDROOM_CLAVELL", "ESTATE_ARRIVAL", "STARTER_GRANTED", "NEMONA_RESULT")
FLAGS = ["PLD_EK_S1_" + beat for beat in BEATS]
NPCS = ("npc_pld_ek_clavell", "npc_pld_ek_estate_nemona")
ROOT = w.PRIVATE / "chatgpt/EK/stage1"


def payload(tf20=False):
    if tf20:
        import W6T_trainers as trainers
        trainers.verify_stage()
        romfs = trainers.ROMFS
    else:
        w.use_stage(w.TRAINER_STAGE_09)
        romfs = w.ROMFS
    paths = (w.MAP_TRIGGER, w.NPC_TALK, w.L["flags"])
    base = {p: (romfs / p).read_bytes() for p in paths}
    _, names = rows(base[w.L["flags"]])
    combined = list(names) + FLAGS
    if len(combined) > 2048 or len({fnv(n) for n in combined}) != len(combined):
        raise ValueError("flag capacity or hash collision")
    # Speech-only records. TODO bind the verified placement and completion callbacks.
    files = {w.NPC_TALK: w.build_npc_talk(NPCS, base=base[w.NPC_TALK])[0],
             w.L["flags"]: append_rows(base[w.L["flags"]], FLAGS)}
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--tf20", action="store_true")
    args = parser.parse_args()
    files = payload(args.tf20)
    root = ROOT.with_name("stage1-tf20") if args.tf20 else ROOT
    target = root / "overlay/mods/ek-opening-s1/romfs"
    if not args.check:
        root.mkdir(exist_ok=False)
        for rel, data in files.items():
            path = target / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
    for rel, expected in files.items():
        if (target / rel).read_bytes() != expected:
            raise ValueError(rel)
    print("Verified four flag registrations and two speech records")


if __name__ == "__main__":
    main()
