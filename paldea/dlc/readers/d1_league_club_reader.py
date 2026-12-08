"""D1 Reader 5: League Club Room — PC upgrades, BP costs, Special Coaches, trades & rematches.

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

from d0_story_reader import TRDATA_PATH, extract_trainer_summary  # noqa: E402
from trpfs_reader import TrinityArchive  # noqa: E402

PATHS = {
    "board_info": "world/data/club/ClubRoomBoardInfo/ClubRoomBoardInfo_array.bin",
    "npc_pairs": "world/data/club/ClubRoomNpcPairTable/ClubRoomNpcPairTable_array.bin",
    "npc_rewards": "world/data/club/ClubNpcRewardList/ClubNpcRewardList_array.bin",
    "npc_random_rewards": "world/data/club/ClubNpcRandomRewardList/ClubNpcRandomRewardList_array.bin",
    "npc_trades": "world/data/club/ClubNpcTradeList/ClubNpcTradeList_array.bin",
}


def read_league_club(archive: TrinityArchive) -> dict:
    """Read League Club PC board upgrades, coach reward/trade tables, pairs, and rematch rosters."""
    board = archive.read_table(PATHS["board_info"])["values"]
    pairs = archive.read_table(PATHS["npc_pairs"])["values"]
    rewards = archive.read_table(PATHS["npc_rewards"])["values"]
    rand_rewards = archive.read_table(PATHS["npc_random_rewards"])["values"]
    trades = archive.read_table(PATHS["npc_trades"])["values"]

    upgrades_by_club: dict[str, list[dict]] = {}
    total_one_time_bp = 0
    for row in sorted(board, key=lambda r: int(r.get("sort_index", 0))):
        club = str(row["club_type"])
        bp = int(row["bp"])
        once = bool(row["once"])
        if once:
            total_one_time_bp += bp
        upgrades_by_club.setdefault(club, []).append({
            "info_type": str(row["info_type"]),
            "bp": bp,
            "once": once,
            "lock_type": str(row.get("lock_type", "None")),
            "locked_board": str(row.get("locked_board", "Max")),
            "sort_index": int(row.get("sort_index", 0)),
        })

    bp_by_club = {
        club: sum(u["bp"] for u in rows if u["once"])
        for club, rows in upgrades_by_club.items()
    }

    trade_by_coach = {str(r["coach"]): str(r["eventTradeLabel"]) for r in trades}
    coaches = []
    for r in rewards:
        cid = str(r["coach"])
        rw1 = r["reward_01"]
        coaches.append({
            "coach": cid,
            "first_reward_type": str(rw1["reward_type"]),
            "first_reward_id": int(rw1["reward_id"]),
            "first_reward_count": int(rw1["count"]),
            "trade_label": trade_by_coach.get(cid, ""),
        })

    # Optional trainer table read for Special Coach rematch teams & Cyrano (`shiano`)
    coach_rematches = {}
    doubles_stripped = []
    if archive.has_file(TRDATA_PATH):
        for r in archive.read_table(TRDATA_PATH)["values"]:
            tid = str(r["trid"])
            if tid.startswith("su2_bukatu_") or tid == "shiano":
                summary = extract_trainer_summary(r)
                coach_rematches[tid] = summary
                for p in summary["team"]:
                    if p["stripped_doubles_moves"]:
                        doubles_stripped.append({
                            "trid": tid,
                            "species": p["species"],
                            "stripped": p["stripped_doubles_moves"],
                        })

    rand_count = len(rand_rewards)
    random_gifts = [
        {
            "item": str(r["item_id"]),
            "count": int(r["count"]),
            "probability": round(1.0 / rand_count, 6) if rand_count else 0.0,
        }
        for r in rand_rewards
    ]

    return {
        "board_upgrade_count": len(board),
        "total_one_time_bp": total_one_time_bp,
        "one_time_bp_by_club": bp_by_club,
        "upgrades_by_club": upgrades_by_club,
        "coach_count": len(coaches),
        "coaches": coaches,
        "pair_conversation_count": len(pairs),
        "random_gift_count": rand_count,
        "random_gifts": random_gifts,
        "coach_rematch_count": len(coach_rematches),
        "coach_rematches": coach_rematches,
        "doubles_moves_stripped": doubles_stripped,
        "reward_types": dict(Counter(c["first_reward_type"] for c in coaches)),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sv", required=True, help="Path to local SV 4.0.0 romfs.bin or fixture directory")
    parser.add_argument("--ooz", default=None, help="Optional path to ooz.dll / libooz.so")
    parser.add_argument("--json", dest="json_out", default=None, help="Optional output JSON path")
    args = parser.parse_args(argv)

    with TrinityArchive(args.sv, ooz_path=args.ooz) as sv:
        data = read_league_club(sv)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "board_upgrade_count": data["board_upgrade_count"],
                "total_one_time_bp": data["total_one_time_bp"],
                "one_time_bp_by_club": data["one_time_bp_by_club"],
                "coach_count": data["coach_count"],
                "pair_conversation_count": data["pair_conversation_count"],
                "random_gift_count": data["random_gift_count"],
                "coach_rematch_count": data["coach_rematch_count"],
                "doubles_moves_stripped": data["doubles_moves_stripped"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
