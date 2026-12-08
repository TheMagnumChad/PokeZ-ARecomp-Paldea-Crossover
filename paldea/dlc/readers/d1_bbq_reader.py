"""D1 Reader 3: Blueberry Quests (BBQs) — mission pools, BP payouts, and draw odds.

Reads directly from a local SV 4.0.0 RomFS image or synthetic fixture directory.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from trpfs_reader import TrinityArchive  # noqa: E402

MISSION_INFO_PATH = "world/data/club/MissionInfo/MissionInfo_array.bin"
MISSION_SETTINGS_PATH = "world/data/club/MissionSettings/MissionSettings_array.bin"
WEIGHT_PATHS = {
    "Beginner": "world/data/club/MissionDifficultyWeight/Beginner.bin",
    "Intermediate": "world/data/club/MissionDifficultyWeight/Intermediate.bin",
    "Advanced": "world/data/club/MissionDifficultyWeight/Advanced.bin",
}

# Mission types requiring Union Circle multiplayer (filtered or solo-adapted for offline Z-A).
MULTIPLAYER_ONLY_TYPES = frozenset({"TAKE_PICTURE_WITH"})


def compute_difficulty_odds(weights: dict[str, int]) -> dict[str, dict]:
    total = sum(weights.values())
    return {
        diff: {"weight": int(w), "probability": round(w / total, 6) if total else 0.0}
        for diff, w in weights.items()
    }


def compute_bucket_odds(missions: list[dict], *, offline_only: bool = False) -> dict[str, dict]:
    """Group missions by (grade, difficulty) and compute normalized selection probabilities."""
    buckets: dict[str, list[dict]] = {}
    for m in missions:
        if offline_only and m["mission_type"] in MULTIPLAYER_ONLY_TYPES:
            continue
        key = f"{m['mission_grade']}:{m['difficulty']}"
        buckets.setdefault(key, []).append(m)

    out: dict[str, dict] = {}
    for key, rows in sorted(buckets.items()):
        total = sum(float(r["weight"]) for r in rows)
        out[key] = {
            "mission_count": len(rows),
            "weight_sum": round(total, 4),
            "entries": [
                {
                    "mission_type": r["mission_type"],
                    "mission_id": int(r["mission_id"]),
                    "category": r["mission_category"],
                    "goal": int(r["goal"]),
                    "reward_bp": int(r["reward_bp"]),
                    "reload_bp": int(r["reload_bp"]),
                    "probability": round(float(r["weight"]) / total, 6) if total else 0.0,
                }
                for r in rows
            ],
        }
    return out


def read_bbq_tables(archive: TrinityArchive) -> dict:
    """Read BBQ MissionInfo, MissionSettings, and Beginner/Intermediate/Advanced weights."""
    raw_info = archive.read_table(MISSION_INFO_PATH)["values"]
    missions = [r["mission_info"] for r in raw_info]
    settings = archive.read_table(MISSION_SETTINGS_PATH)["values"]

    diff_weights = {}
    for diff, path in WEIGHT_PATHS.items():
        row = archive.read_table(path)
        diff_weights[str(row.get("difficulty", diff))] = int(row["weight"])

    grades = Counter(str(m["mission_grade"]) for m in missions)
    categories = Counter(str(m["mission_category"]) for m in missions)
    bp_by_grade = {
        g: sorted({int(m["reward_bp"]) for m in missions if str(m["mission_grade"]) == g})
        for g in sorted(grades)
    }
    reload_by_grade = {
        g: sorted({int(m["reload_bp"]) for m in missions if str(m["mission_grade"]) == g})
        for g in sorted(grades)
    }

    return {
        "mission_count": len(missions),
        "settings_variation_count": len(settings),
        "counts_by_grade": dict(grades),
        "counts_by_category": dict(categories),
        "bp_rewards_by_grade": bp_by_grade,
        "reload_bp_by_grade": reload_by_grade,
        "difficulty_odds": compute_difficulty_odds(diff_weights),
        "bucket_odds_stock": compute_bucket_odds(missions, offline_only=False),
        "bucket_odds_za_offline": compute_bucket_odds(missions, offline_only=True),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sv", required=True, help="Path to local SV 4.0.0 romfs.bin or fixture directory")
    parser.add_argument("--ooz", default=None, help="Optional path to ooz.dll / libooz.so")
    parser.add_argument("--json", dest="json_out", default=None, help="Optional output JSON path")
    args = parser.parse_args(argv)

    with TrinityArchive(args.sv, ooz_path=args.ooz) as sv:
        data = read_bbq_tables(sv)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "mission_count": data["mission_count"],
                "settings_variation_count": data["settings_variation_count"],
                "counts_by_grade": data["counts_by_grade"],
                "counts_by_category": data["counts_by_category"],
                "bp_rewards_by_grade": data["bp_rewards_by_grade"],
                "difficulty_odds": data["difficulty_odds"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
