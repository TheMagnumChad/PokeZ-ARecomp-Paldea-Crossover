"""D1 Reader 1: Ogre Oustin' (oniballoon) parameters, scoring, thieves, and reward odds.

Reads directly from a local SV 4.0.0 RomFS image or synthetic fixture directory.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PC_WORK = HERE.parents[1] / ".pc-work"
for p in (HERE, PC_WORK):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from trpfs_reader import TrinityArchive, fnv1a64  # noqa: E402
from W9_flat import Schema  # noqa: E402

ONIBALLOON_PACK = "arc/worlddataoniballoonojama_pokemon_common_paramojama_pokemon_common_param_array.bin.trpak"
PATHS = {
    "game_base": "world/data/oniballoon/game_base_param/game_base_param_array.bin",
    "score_base": "world/data/oniballoon/score_base_param/score_base_param_array.bin",
    "ojama_common": "world/data/oniballoon/ojama_pokemon_common_param/ojama_pokemon_common_param_array.bin",
    "ojama_unique": "world/data/oniballoon/ojama_pokemon_unique_param/ojama_pokemon_unique_param_array.bin",
    "reward_action": "world/data/oniballoon/reward_action_param/reward_action_param_array.bin",
    "reward_level": "world/data/oniballoon/reward_level_param/reward_level_param_array.bin",
    "result_demo": "world/data/oniballoon/result_demo_param/result_demo_param_array.bin",
}
FIRST_REWARD_LOOSE = "world/data/oniballoon/first_reward_param/first_reward_param_array.bin"
DIFFICULTIES = ("easy", "normal", "hard")


def _read_first_reward(archive: TrinityArchive) -> dict | None:
    if archive.has_file(FIRST_REWARD_LOOSE):
        return archive.read_table(FIRST_REWARD_LOOSE)
    if ONIBALLOON_PACK in archive.list_packs("oniballoon"):
        members = archive.read_pack_members(ONIBALLOON_PACK)
        used = {fnv1a64(p) for p in PATHS.values()} | {fnv1a64(p[:-4] + ".bfbs") for p in PATHS.values()}
        rem = [d for h, d in members.items() if h not in used]
        bfbs = [d for d in rem if len(d) >= 8 and d[4:8] == b"BFBS"]
        bins = [d for d in rem if not (len(d) >= 8 and d[4:8] == b"BFBS")]
        if len(bfbs) == 1 and len(bins) == 1:
            return Schema(bfbs[0]).decode(bins[0])
    return None


def compute_level_reward_odds(reward_rows: list[dict]) -> dict[str, dict]:
    """Compute normalized drop probabilities per difficulty from RewardTableArray rows."""
    out: dict[str, dict] = {}
    for idx, diff in enumerate(DIFFICULTIES):
        weighted = []
        total = 0
        for row in reward_rows:
            param = row["Param"]
            ratings = param["DifficultyRating"]
            w = int(ratings[idx]) if idx < len(ratings) else 0
            if w <= 0:
                continue
            items = [
                {"item": str(it["ItemId"]), "count": int(it["Num"])}
                for it in param["RewardItems"]
                if str(it["ItemId"]) != "ITEMID_NONE" and int(it["Num"]) > 0
            ]
            weighted.append((w, items))
            total += w
        out[diff] = {
            "weight_sum": total,
            "entry_count": len(weighted),
            "entries": [
                {"weight": w, "probability": round(w / total, 6) if total else 0.0, "items": items}
                for w, items in weighted
            ],
        }
    return out


def compute_action_reward_odds(action_param: dict) -> dict:
    """Compute normalized probabilities for Ogre Oustin' action bonus items."""
    raw = action_param["RewardItems"]
    total = sum(int(r["Rate"]) for r in raw if int(r["Rate"]) > 0)
    return {
        "action_reward_rate": int(action_param["ActionRewardRate"]),
        "crash_balloon_rate": int(action_param["LotteryCrashBalloonCountRate"]),
        "oblation_rate": int(action_param["LotteryOblationCountRate"]),
        "remain_time_rate": int(action_param["RemainTimeRewardRate"]),
        "weight_sum": total,
        "item_count": len(raw),
        "items": [
            {
                "item": str(r["ItemId"]),
                "weight": int(r["Rate"]),
                "probability": round(int(r["Rate"]) / total, 6) if total else 0.0,
            }
            for r in raw
            if int(r["Rate"]) > 0
        ],
    }


def read_ogre_oustin(archive: TrinityArchive) -> dict:
    """Read all Ogre Oustin' tables and return rules, parameters, and normalized reward odds."""
    base = archive.read_table(PATHS["game_base"])["values"][0]["Param"]
    score = archive.read_table(PATHS["score_base"])["values"][0]["Param"]
    oj_common = archive.read_table(PATHS["ojama_common"])["values"][0]["Param"]
    oj_unique = [r["Param"] for r in archive.read_table(PATHS["ojama_unique"])["values"]]
    action = archive.read_table(PATHS["reward_action"])["values"][0]["Param"]
    levels = archive.read_table(PATHS["reward_level"])["values"]
    first = _read_first_reward(archive)

    return {
        "rules": {
            "time_limit_seconds": int(base["TimeLimit"]),
            "player_hold_fruits_max": int(base["PlayerHoldFruitsMax"]),
            "difficulty_level_max": [int(x) for x in base["DifficultyLevelMax"]],
            "base_fruits_need_num": int(base["BaseFruitsNeedNum"]),
            "solo_adjust_multiplier": float(base["AdjustMemberNums"][0]),
            "roar_distance": float(base["RoarDistance"]),
            "roar_angle_deg": float(base["RoarAngle"]),
            "balloon_auto_repop_seconds": float(base["BalloonAutoRepopTime"]),
        },
        "scoring": {
            "oblation_point": int(score["OblationPoint"]),
            "crash_balloon_point": int(score["CrashBalloonPoint"]),
            "level_clear_point": int(score["LevelClearPoint"]),
            "remain_time_point": int(score["RemainTimePoint"]),
        },
        "ojama": {
            "pop_rate_base": int(oj_common["PopRateBase"]),
            "pop_rate_add": int(oj_common["PopRateAdd"]),
            "oblation_pop_timing_pct": [
                int(oj_common["OblationPopTimingMin"]),
                int(oj_common["OblationPopTimingMax"]),
            ],
            "species_count": len(oj_unique),
            "species_params": [
                {
                    "type_id": int(u["Type"]),
                    "eat_count": int(u["EatCount"]),
                    "eat_limit": int(u["EatLimitNum"]),
                    "target_radius": float(u["TargetRadius"]),
                    "start_eat_seconds": float(u["StartEatSeconds"]),
                }
                for u in sorted(oj_unique, key=lambda x: int(x["Type"]))
            ],
        },
        "level_rewards": compute_level_reward_odds(levels),
        "action_rewards": compute_action_reward_odds(action),
        "has_first_clear_rewards": first is not None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sv", required=True, help="Path to local SV 4.0.0 romfs.bin or fixture directory")
    parser.add_argument("--ooz", default=None, help="Optional path to ooz.dll / libooz.so")
    parser.add_argument("--json", dest="json_out", default=None, help="Optional output JSON path")
    args = parser.parse_args(argv)

    with TrinityArchive(args.sv, ooz_path=args.ooz) as sv:
        data = read_ogre_oustin(sv)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "rules": data["rules"],
                "scoring": data["scoring"],
                "ojama_species": data["ojama"]["species_count"],
                "level_reward_counts": {k: v["entry_count"] for k, v in data["level_rewards"].items()},
                "action_reward_items": data["action_rewards"]["item_count"],
                "has_first_clear_rewards": data["has_first_clear_rewards"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
