"""D1 Reader 7: The Four Elite Trials (Crispin, Amarys, Lacey, Drayton).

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

from d0_story_reader import TRDATA_PATH, extract_trainer_summary  # noqa: E402
from trpfs_reader import TrinityArchive  # noqa: E402

PATHS = {
    "honoo_config": "world/data/bb_challenge/honoo_challenge_config/honoo_challenge_config_array.bin",
    "honoo_area": "world/data/bb_challenge/honoo_challenge_area/honoo_challenge_area_array.bin",
    "honoo_npc": "world/data/bb_challenge/honoo_challenge_npc/honoo_challenge_npc_array.bin",
    "hagane_course": "world/data/bb_challenge/hagane_challenge_course/hagane_challenge_course_array.bin",
    "fairy_questions": "world/data/bb_challenge/fairy_challenge_questionInfos/fairy_challenge_questionInfos_array.bin",
    "fairy_targets": "world/data/bb_challenge/fairy_challenge_targetInfos/fairy_challenge_targetInfos_array.bin",
}
DRAGON_TRIAL_TRAINERS = ("dragonchallenge_01", "dragonchallenge_02", "dragonchallenge_03")
FAIRY_TRIAL_TRAINERS = (
    "fairychallenge_01",
    "fairychallenge_02",
    "fairychallenge_03",
    "fairychallenge_04",
    "fairychallenge_05",
)
ELITE_BOSS_TRAINERS = {
    "crispin": "hono4_02_01",
    "amarys": "hagane4_02_01",
    "lacey": "fairy4_02_02",
    "drayton": "dragon4_02_01",
}


def _time_to_seconds(t: dict) -> float:
    return int(t.get("Minutes", 0)) * 60 + int(t.get("Seconds", 0)) + int(t.get("Millisecond", 0)) / 1000.0


def validate_terarium_party(party_origins: list[str], terarium_areas: set[str]) -> tuple[bool, list[int]]:
    """Drayton trial party validator: returns (is_valid, list_of_ineligible_slot_indices)."""
    bad = [idx for idx, origin in enumerate(party_origins) if origin not in terarium_areas]
    return (len(bad) == 0 and len(party_origins) > 0), bad


def read_elite_trials(archive: TrinityArchive) -> dict:
    """Read all Four Elite Trials tables and trial/boss trainer rosters."""
    h_cfg = archive.read_table(PATHS["honoo_config"])["values"][0]
    h_area = archive.read_table(PATHS["honoo_area"])["values"][0]
    h_npcs = archive.read_table(PATHS["honoo_npc"])["values"]
    hagane = archive.read_table(PATHS["hagane_course"])["values"]
    f_qs = archive.read_table(PATHS["fairy_questions"])["values"]
    f_tgts = archive.read_table(PATHS["fairy_targets"])["values"]

    tr_by_id = {}
    if archive.has_file(TRDATA_PATH):
        tr_by_id = {
            str(r["trid"]): extract_trainer_summary(r)
            for r in archive.read_table(TRDATA_PATH)["values"]
        }

    # Crispin (Fire)
    crispin_npcs = []
    honoo_trainers = []
    for n in h_npcs:
        gives = [str(n[f"GetFood{i}"]) for i in (1, 2, 3) if str(n.get(f"GetFood{i}", "ITEMID_NONE")) != "ITEMID_NONE"]
        wants = [
            str(n["Trade"][f"GiveFood{i}"])
            for i in (1, 2, 3)
            if str(n.get("Trade", {}).get(f"GiveFood{i}", "ITEMID_NONE")) != "ITEMID_NONE"
        ]
        tid = str(n.get("Battle", {}).get("TrainerName", ""))
        if tid and tid in tr_by_id:
            honoo_trainers.append(tr_by_id[tid])
        crispin_npcs.append({
            "npc": str(n["NpcName"]),
            "finish_flag": str(n["FinishName"]),
            "gives": gives,
            "wants": wants,
            "enable_battle": bool(n["EnableBattle"]),
            "trainer_id": tid,
            "enable_trade": bool(n["EnableTrade"]),
            "enable_bribe": bool(n["EnableBride"]),
            "bribe_bp": int(n.get("Bride", {}).get("Money", 0)),
        })

    # Amarys (Steel)
    amarys_courses = [
        {
            "course_id": int(c["CourseId"]),
            "scene": str(c["SceneName"]),
            "clear_seconds": _time_to_seconds(c["ClearTime"]),
            "small_ring_bonus_seconds": _time_to_seconds(c["SmallBonusTime"]),
            "large_ring_bonus_seconds": _time_to_seconds(c["LargeBonusTime"]),
            "first_prize_bp": int(c["FirstPrizeBP"]),
            "repeat_prize_bp": int(c["PrizeBP"]),
            "clear_flag": str(c["IsClearName"]),
            "best_record_work": str(c["BestRecordTimeName"]),
            "is_debug_course": int(c["CourseId"]) >= 2000,
        }
        for c in sorted(hagane, key=lambda r: int(r["CourseId"]))
    ]

    # Lacey (Fairy)
    lacey_questions = []
    for idx, (q, t) in enumerate(zip(f_qs, f_tgts), 1):
        nodes = [v for v in t.values() if isinstance(v, dict) and v.get("nodeName")]
        answers = [str(v["nodeName"]) for v in nodes if v.get("answer")]
        lacey_questions.append({
            "question_index": idx,
            "scene": str(q["sceneName"]),
            "total_target_nodes": len(nodes),
            "correct_nodes": answers,
        })

    # Drayton (Dragon)
    dragon_trainers = [tr_by_id[t] for t in DRAGON_TRIAL_TRAINERS if t in tr_by_id]
    fairy_trainers = [tr_by_id[t] for t in FAIRY_TRIAL_TRAINERS if t in tr_by_id]
    bosses = {name: tr_by_id[tid] for name, tid in ELITE_BOSS_TRAINERS.items() if tid in tr_by_id}

    all_checked = honoo_trainers + fairy_trainers + dragon_trainers + list(bosses.values())
    doubles_stripped = [
        {"trid": tr["trid"], "species": p["species"], "stripped": p["stripped_doubles_moves"]}
        for tr in all_checked
        for p in tr["team"]
        if p["stripped_doubles_moves"]
    ]

    return {
        "crispin": {
            "cooking_pick": str(h_cfg["CookingPick"]),
            "range_radius": float(h_area["RangeRadius"]),
            "limit_range_radius": float(h_area["LimitRangeRadius"]),
            "npc_count": len(crispin_npcs),
            "npcs": crispin_npcs,
            "trial_trainers": honoo_trainers,
        },
        "amarys": {
            "course_count": len(amarys_courses),
            "playable_course_count": sum(1 for c in amarys_courses if not c["is_debug_course"]),
            "courses": amarys_courses,
        },
        "lacey": {
            "question_count": len(lacey_questions),
            "questions": lacey_questions,
            "fallback_trainers": fairy_trainers,
        },
        "drayton": {
            "challenge_flag": "FEVT_SDC02_DRAGON_CHALLENGE",
            "requires_terarium_caught_party": True,
            "trial_trainers": dragon_trainers,
        },
        "elite_bosses": bosses,
        "doubles_moves_stripped": doubles_stripped,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sv", required=True, help="Path to local SV 4.0.0 romfs.bin or fixture directory")
    parser.add_argument("--ooz", default=None, help="Optional path to ooz.dll / libooz.so")
    parser.add_argument("--json", dest="json_out", default=None, help="Optional output JSON path")
    args = parser.parse_args(argv)

    with TrinityArchive(args.sv, ooz_path=args.ooz) as sv:
        data = read_elite_trials(sv)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "crispin_npcs": data["crispin"]["npc_count"],
                "amarys_playable_courses": data["amarys"]["playable_course_count"],
                "lacey_questions": data["lacey"]["question_count"],
                "drayton_trial_trainers": len(data["drayton"]["trial_trainers"]),
                "elite_bosses": sorted(data["elite_bosses"]),
                "doubles_moves_stripped": data["doubles_moves_stripped"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
