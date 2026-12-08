"""D1 Reader 4: The Item Printer — tiers, upgrade thresholds, bonus odds, and drop pools.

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

from trpfs_reader import TrinityArchive  # noqa: E402

PATHS = {
    "base_param": "world/data/ui/item_machine/base_param/base_param_array.bin",
    "lottery_rate": "world/data/ui/item_machine/lottery_rate/lottery_rate_array.bin",
    "effect_table": "world/data/ui/item_machine/effect_table/effect_table_array.bin",
    "item_table": "world/data/ui/item_machine/item_table/item_table_array.bin",
    "special_table": "world/data/ui/item_machine/special_item_table/special_item_table_array.bin",
}
TIER_NAMES = ("poke_ball", "great_ball", "ultra_ball", "master_ball")


def effective_bp_cost(base_bp: int, bp_down_rate_pct: int) -> int:
    """Compute per-print BP cost for a tier given SV's percentage discount."""
    return max(1, (base_bp * (100 - bp_down_rate_pct)) // 100)


def normalize_regular_pool(rows: list[dict], *, include_flag_gated: bool = True) -> dict:
    """Compute exact normalized probabilities for the regular Item Printer pool."""
    entries = []
    for r in rows:
        param = r["Param"]
        flag = str(param.get("FlagName", ""))
        if not include_flag_gated and flag:
            continue
        val = param["Value"]
        w = int(val["EmergePercent"])
        if w <= 0:
            continue
        entries.append({
            "item": str(val["ItemId"]),
            "weight": w,
            "qty_min": int(val["LotteryItemNumMin"]),
            "qty_max": int(val["LotteryItemNumMax"]),
            "priority": int(val["ProductionPriority"]),
            "flag": flag,
        })
    total = sum(e["weight"] for e in entries)
    for e in entries:
        e["probability"] = round(e["weight"] / total, 6) if total else 0.0
    return {"item_count": len(entries), "weight_sum": total, "entries": entries}


def normalize_special_pool(rows: list[dict]) -> dict:
    """Compute exact normalized probabilities for the Poké Ball Lotto pool."""
    entries = []
    for val in rows:
        w = int(val["EmergePercent"])
        if w <= 0:
            continue
        entries.append({
            "item": str(val["ItemId"]),
            "weight": w,
            "qty": int(val["Num"]),
            "priority": int(val["ProductionPriority"]),
        })
    total = sum(e["weight"] for e in entries)
    for e in entries:
        e["probability"] = round(e["weight"] / total, 6) if total else 0.0
    return {"item_count": len(entries), "weight_sum": total, "entries": entries}


def read_item_printer(archive: TrinityArchive) -> dict:
    """Read all 5 Item Printer tables and return tiers, costs, mode rates, and drop odds."""
    base = archive.read_table(PATHS["base_param"])["values"][0]
    lotto_rows = archive.read_table(PATHS["lottery_rate"])["values"][0]["Param"]["Value"]
    effect = archive.read_table(PATHS["effect_table"])["values"][0]["Param"]
    item_rows = archive.read_table(PATHS["item_table"])["values"]
    spec_rows = archive.read_table(PATHS["special_table"])["values"][0]["Param"]["Value"]

    need_bp = int(base["NeedLotteryBP"])
    up_counts = [int(x) for x in base["NeedRankupInfos"]["LotteryCount"]]
    up_bps = [int(x) for x in base["NeedRankupInfos"]["NeedBP"]]
    bp_downs = [int(x) for x in base["RankupBonusInfos"]["BPDownRate"]]
    mat_ups = [int(x) for x in base["RankupBonusInfos"]["MaterialPointUpRate"]]

    tiers = []
    for idx, name in enumerate(TIER_NAMES[: len(bp_downs)]):
        tiers.append({
            "tier": name,
            "unlock_prints": 0 if idx == 0 else up_counts[idx - 1],
            "unlock_bp": 0 if idx == 0 else up_bps[idx - 1],
            "bp_down_rate_pct": bp_downs[idx],
            "bp_per_print": effective_bp_cost(need_bp, bp_downs[idx]),
            "material_bonus_pct": mat_ups[idx],
        })

    def norm_mode(col: str) -> dict[str, float]:
        vals = [int(r[col]) for r in lotto_rows]
        tot = sum(vals)
        names = ("normal", "double_item_bonus", "pokeball_lotto")
        return {
            names[i]: round(vals[i] / tot, 6) if tot else 0.0
            for i in range(min(len(vals), len(names)))
        }

    return {
        "base_bp": need_bp,
        "material_point_percent": int(base["MaterialPointPercent"]),
        "fluctuation_count": int(base["FluctuationCount"]),
        "tiers": tiers,
        "mode_transition_odds": {
            "from_default": norm_mode("DefaultRate"),
            "from_bonus": norm_mode("BonusRate"),
            "from_special": norm_mode("SpecialRate"),
        },
        "effect_priorities": {k: len(v) for k, v in effect.items()},
        "regular_pool_full": normalize_regular_pool(item_rows, include_flag_gated=True),
        "regular_pool_pre_clear": normalize_regular_pool(item_rows, include_flag_gated=False),
        "pokeball_lotto_pool": normalize_special_pool(spec_rows),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sv", required=True, help="Path to local SV 4.0.0 romfs.bin or fixture directory")
    parser.add_argument("--ooz", default=None, help="Optional path to ooz.dll / libooz.so")
    parser.add_argument("--json", dest="json_out", default=None, help="Optional output JSON path")
    args = parser.parse_args(argv)

    with TrinityArchive(args.sv, ooz_path=args.ooz) as sv:
        data = read_item_printer(sv)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "tiers": data["tiers"],
                "fluctuation_count": data["fluctuation_count"],
                "mode_transition_odds": data["mode_transition_odds"],
                "regular_items": data["regular_pool_full"]["item_count"],
                "regular_weight_sum": data["regular_pool_full"]["weight_sum"],
                "pokeball_lotto_items": data["pokeball_lotto_pool"]["item_count"],
                "pokeball_lotto_weight_sum": data["pokeball_lotto_pool"]["weight_sum"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
