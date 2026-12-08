"""D1 Reader 2: The Loyal Three fights (story skirmish, Titan bosses, post-story captures).

Reads directly from a local SV 4.0.0 RomFS image or synthetic fixture directory.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from d0_story_reader import EVENT_BATTLE_PATH, TRDATA_PATH, convert_pokemon_to_singles, extract_trainer_summary  # noqa: E402
from trpfs_reader import TrinityArchive  # noqa: E402

LOYAL_THREE_SPECIES = {
    "okidogi": {
        "story_normal": "SDC01_onitaizi_dokuinu",
        "story_strong": "SDC01_onitaizi_dokuinu_strong",
        "capture": "SDC01_get_dokuinu",
        "clear_work": "WEVT_S1_INU_CLEAR_NUM",
        "capture_flag": "FEVT_S1_SUB_011_CAPTURED",
    },
    "munkidori": {
        "skirmish_normal": "SDC01_dokuzaru_01",
        "skirmish_strong": "SDC01_dokuzaru_01_strong",
        "story_normal": "SDC01_onitaizi_monkey",
        "story_strong": "SDC01_onitaizi_monkey_strong",
        "capture": "SDC01_get_dokuzaru",
        "clear_work": "WEVT_S1_SARU_CLEAR_NUM",
        "capture_flag": "FEVT_S1_SUB_012_CAPTURED",
    },
    "fezandipiti": {
        "story_normal": "SDC01_onitaizi_bird",
        "story_strong": "SDC01_onitaizi_bird_strong",
        "capture": "SDC01_get_dokukizi",
        "clear_work": "WEVT_S1_KIZI_CLEAR_NUM",
        "capture_flag": "FEVT_S1_SUB_016_CAPTURED",
    },
}
ALLY_TRAINERS = ("sister_onitaizi", "sister_onitaizi_strong")


def read_loyal_three(archive: TrinityArchive) -> dict:
    """Read all Loyal Three story bosses, post-story captures, and SV ally metadata."""
    ev_rows = {
        str(r["label"]): convert_pokemon_to_singles(r["pokeData"])
        for r in archive.read_table(EVENT_BATTLE_PATH)["values"]
    }
    tr_rows = {
        str(r["trid"]): extract_trainer_summary(r)
        for r in archive.read_table(TRDATA_PATH)["values"]
    }

    encounters: dict[str, dict] = {}
    for key, spec in LOYAL_THREE_SPECIES.items():
        rec = {
            "clear_work": spec["clear_work"],
            "capture_flag": spec["capture_flag"],
            "story_giant_uncatchable": True,
            "post_story_repop": 0,
            "phases": {},
        }
        for phase_name in ("skirmish_normal", "skirmish_strong", "story_normal", "story_strong", "capture"):
            lbl = spec.get(phase_name)
            if lbl is None:
                continue
            if lbl not in ev_rows:
                raise KeyError(f"Missing expected Loyal Three event battle row: {lbl}")
            rec["phases"][phase_name] = {"label": lbl, **ev_rows[lbl]}
        encounters[key] = rec

    allies = {tid: tr_rows[tid] for tid in ALLY_TRAINERS if tid in tr_rows}
    doubles_stripped = [
        {"boss": key, "phase": pname, "stripped": p["stripped_doubles_moves"]}
        for key, rec in encounters.items()
        for pname, p in rec["phases"].items()
        if p["stripped_doubles_moves"]
    ]
    return {
        "encounters": encounters,
        "sv_carmine_allies_omitted_in_za_singles": allies,
        "doubles_moves_stripped": doubles_stripped,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sv", required=True, help="Path to local SV 4.0.0 romfs.bin or fixture directory")
    parser.add_argument("--ooz", default=None, help="Optional path to ooz.dll / libooz.so")
    parser.add_argument("--json", dest="json_out", default=None, help="Optional output JSON path")
    args = parser.parse_args(argv)

    with TrinityArchive(args.sv, ooz_path=args.ooz) as sv:
        data = read_loyal_three(sv)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "bosses": {
                    k: {pn: f"{pv['species']} Lv{pv['level']}" for pn, pv in v["phases"].items()}
                    for k, v in data["encounters"].items()
                },
                "allies_found": sorted(data["sv_carmine_allies_omitted_in_za_singles"]),
                "doubles_moves_stripped": len(data["doubles_moves_stripped"]),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
