"""Synthetic unit tests for all 7 D1 feature readers using small made-up binary fixtures."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

TESTS_DIR = Path(__file__).resolve().parent
READERS_DIR = TESTS_DIR.parent / "readers"
for p in (TESTS_DIR, READERS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import d1_bbq_reader as bbq  # noqa: E402
import d1_elite_trials_reader as trials  # noqa: E402
import d1_item_printer_reader as printer  # noqa: E402
import d1_league_club_reader as club  # noqa: E402
import d1_loyal_three_reader as loyal  # noqa: E402
import d1_ogre_oustin_reader as ogre  # noqa: E402
import d1_synchro_reader as synchro  # noqa: E402
from synthetic_fb import build_blua, build_tbl, write_table_fixture  # noqa: E402
from test_d0_story_reader import EV_BTL_SCHEMA, WAZA_SCHEMA, _mk_poke  # noqa: E402
from trpfs_reader import TrinityArchive  # noqa: E402


class TestD1Readers(unittest.TestCase):
    def test_ogre_oustin_reader(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_table_fixture(
                root,
                ogre.PATHS["game_base"],
                [
                    {
                        "name": "Param",
                        "fields": [
                            ("TimeLimit", "Int"),
                            ("PlayerHoldFruitsMax", "Int"),
                            ("DifficultyLevelMax", ("Vector", "Int")),
                            ("BaseFruitsNeedNum", "Int"),
                            ("AdjustMemberNums", ("Vector", "Float")),
                            ("RoarDistance", "Float"),
                            ("RoarAngle", "Float"),
                            ("BalloonAutoRepopTime", "Float"),
                        ],
                    },
                    {"name": "Row", "fields": [("Param", ("Obj", "Param"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [{
                        "Param": {
                            "TimeLimit": 90,
                            "PlayerHoldFruitsMax": 20,
                            "DifficultyLevelMax": [2, 4, 8],
                            "BaseFruitsNeedNum": 8,
                            "AdjustMemberNums": [1.0, 1.5],
                            "RoarDistance": 7.5,
                            "RoarAngle": 60.0,
                            "BalloonAutoRepopTime": 30.0,
                        }
                    }]
                },
            )
            write_table_fixture(
                root,
                ogre.PATHS["score_base"],
                [
                    {
                        "name": "Param",
                        "fields": [
                            ("OblationPoint", "Int"),
                            ("CrashBalloonPoint", "Int"),
                            ("LevelClearPoint", "Int"),
                            ("RemainTimePoint", "Int"),
                        ],
                    },
                    {"name": "Row", "fields": [("Param", ("Obj", "Param"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {"values": [{"Param": {"OblationPoint": 5, "CrashBalloonPoint": 1, "LevelClearPoint": 500, "RemainTimePoint": 25}}]},
            )
            write_table_fixture(
                root,
                ogre.PATHS["ojama_common"],
                [
                    {
                        "name": "Param",
                        "fields": [
                            ("PopRateBase", "Int"),
                            ("PopRateAdd", "Int"),
                            ("OblationPopTimingMin", "Int"),
                            ("OblationPopTimingMax", "Int"),
                        ],
                    },
                    {"name": "Row", "fields": [("Param", ("Obj", "Param"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {"values": [{"Param": {"PopRateBase": 0, "PopRateAdd": 2, "OblationPopTimingMin": 40, "OblationPopTimingMax": 50}}]},
            )
            write_table_fixture(
                root,
                ogre.PATHS["ojama_unique"],
                [
                    {
                        "name": "Param",
                        "fields": [
                            ("EatCount", "Int"),
                            ("Type", "Int"),
                            ("TargetRadius", "Float"),
                            ("StartEatSeconds", "Float"),
                            ("EatLimitNum", "Int"),
                        ],
                    },
                    {"name": "Row", "fields": [("Param", ("Obj", "Param"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [
                        {"Param": {"EatCount": 10, "Type": 1, "TargetRadius": 2.0, "StartEatSeconds": 3.0, "EatLimitNum": 5}},
                        {"Param": {"EatCount": 20, "Type": 0, "TargetRadius": 1.5, "StartEatSeconds": 3.0, "EatLimitNum": 3}},
                    ]
                },
            )
            write_table_fixture(
                root,
                ogre.PATHS["reward_action"],
                [
                    {"name": "Item", "fields": [("ItemId", "String"), ("Rate", "Int")]},
                    {
                        "name": "Param",
                        "fields": [
                            ("ActionRewardRate", "Int"),
                            ("LotteryCrashBalloonCountRate", "Int"),
                            ("LotteryOblationCountRate", "Int"),
                            ("RemainTimeRewardRate", "Int"),
                            ("RewardItems", ("Vector", "Item")),
                        ],
                    },
                    {"name": "Row", "fields": [("Param", ("Obj", "Param"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [{
                        "Param": {
                            "ActionRewardRate": 30,
                            "LotteryCrashBalloonCountRate": 100,
                            "LotteryOblationCountRate": 50,
                            "RemainTimeRewardRate": 50,
                            "RewardItems": [
                                {"ItemId": "ITEM_SYN_A", "Rate": 30},
                                {"ItemId": "ITEM_SYN_B", "Rate": 70},
                            ],
                        }
                    }]
                },
            )
            write_table_fixture(
                root,
                ogre.PATHS["reward_level"],
                [
                    {"name": "RItem", "fields": [("ItemId", "String"), ("Num", "Int")]},
                    {"name": "Param", "fields": [("RewardItems", ("Vector", "RItem")), ("DifficultyRating", ("Vector", "Int"))]},
                    {"name": "Row", "fields": [("Param", ("Obj", "Param"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [
                        {"Param": {"RewardItems": [{"ItemId": "MOCHI_A", "Num": 2}], "DifficultyRating": [40, 20, 0]}},
                        {"Param": {"RewardItems": [{"ItemId": "MOCHI_B", "Num": 4}], "DifficultyRating": [60, 80, 100]}},
                    ]
                },
            )
            write_table_fixture(
                root,
                ogre.FIRST_REWARD_LOOSE,
                [{"name": "Arr", "fields": [("tag", "String")]}],
                "Arr",
                {"tag": "synthetic_first"},
            )

            with TrinityArchive(root) as arc:
                res = ogre.read_ogre_oustin(arc)

            self.assertEqual(res["rules"]["time_limit_seconds"], 90)
            self.assertEqual(res["ojama"]["species_count"], 2)
            self.assertEqual([s["type_id"] for s in res["ojama"]["species_params"]], [0, 1])
            self.assertAlmostEqual(res["level_rewards"]["easy"]["entries"][0]["probability"], 0.4)
            self.assertAlmostEqual(res["level_rewards"]["hard"]["entries"][0]["probability"], 1.0)
            self.assertAlmostEqual(res["action_rewards"]["items"][1]["probability"], 0.7)
            self.assertTrue(res["has_first_clear_rewards"])

    def test_loyal_three_reader(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = []
            for key, spec in loyal.LOYAL_THREE_SPECIES.items():
                for pname in ("skirmish_normal", "skirmish_strong", "story_normal", "story_strong", "capture"):
                    lbl = spec.get(pname)
                    if lbl:
                        lvl = 85 if "strong" in pname else (70 if pname == "capture" else 35)
                        rows.append({"label": lbl, "pokeData": _mk_poke(f"DEV_{key.upper()}", lvl, ["WAZA_POISON_JAB"])})
            write_table_fixture(root, loyal.EVENT_BATTLE_PATH, EV_BTL_SCHEMA, "EvArray", {"values": rows})
            write_table_fixture(
                root,
                loyal.TRDATA_PATH,
                WAZA_SCHEMA,
                "TrArray",
                {
                    "values": [{
                        "trid": "sister_onitaizi",
                        "battleType": "_1vs1",
                        "changeGem": False,
                        "poke1": _mk_poke("DEV_MORUPEKO", 28, ["WAZA_BITE"]),
                        "poke2": _mk_poke("DEV_NULL", 0, []),
                    }]
                },
            )
            with TrinityArchive(root) as arc:
                res = loyal.read_loyal_three(arc)

            self.assertEqual(res["encounters"]["okidogi"]["phases"]["story_strong"]["level"], 85)
            self.assertEqual(res["encounters"]["munkidori"]["phases"]["capture"]["level"], 70)
            self.assertIn("sister_onitaizi", res["sv_carmine_allies_omitted_in_za_singles"])
            self.assertEqual(res["doubles_moves_stripped"], [])

    def test_bbq_reader(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_table_fixture(
                root,
                bbq.MISSION_INFO_PATH,
                [
                    {
                        "name": "MInfo",
                        "fields": [
                            ("mission_category", "String"),
                            ("mission_type", "String"),
                            ("mission_id", "Int"),
                            ("goal", "Int"),
                            ("reward_bp", "Int"),
                            ("reload_bp", "Int"),
                            ("mission_grade", "String"),
                            ("difficulty", "String"),
                            ("weight", "Float"),
                        ],
                    },
                    {"name": "Row", "fields": [("mission_info", ("Obj", "MInfo"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [
                        {"mission_info": {"mission_category": "Battle", "mission_type": "GOT_ANYPOKEMON", "mission_id": 0, "goal": 1, "reward_bp": 20, "reload_bp": 10, "mission_grade": "Normal", "difficulty": "Beginner", "weight": 25.0}},
                        {"mission_info": {"mission_category": "Field", "mission_type": "MOVE", "mission_id": 1, "goal": 500, "reward_bp": 20, "reload_bp": 10, "mission_grade": "Normal", "difficulty": "Beginner", "weight": 75.0}},
                        {"mission_info": {"mission_category": "Camera", "mission_type": "TAKE_PICTURE_WITH", "mission_id": 0, "goal": 1, "reward_bp": 400, "reload_bp": 99, "mission_grade": "Team", "difficulty": "Advanced", "weight": 20.0}},
                        {"mission_info": {"mission_category": "Field", "mission_type": "METAMON_BLOCK", "mission_id": 1, "goal": 3, "reward_bp": 500, "reload_bp": 99, "mission_grade": "Team", "difficulty": "Advanced", "weight": 80.0}},
                    ]
                },
            )
            write_table_fixture(
                root,
                bbq.MISSION_SETTINGS_PATH,
                [
                    {"name": "Row", "fields": [("mission_type", "String"), ("variation", "Int")]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {"values": [{"mission_type": "MOVE", "variation": 1}, {"mission_type": "GOT_ANYPOKEMON", "variation": 2}]},
            )
            w_schema = [{"name": "Weight", "fields": [("difficulty", "String"), ("weight", "Int")]}]
            for diff, val in (("Beginner", 30), ("Intermediate", 10), ("Advanced", 60)):
                write_table_fixture(root, bbq.WEIGHT_PATHS[diff], w_schema, "Weight", {"difficulty": diff, "weight": val})

            with TrinityArchive(root) as arc:
                res = bbq.read_bbq_tables(arc)

            self.assertAlmostEqual(res["difficulty_odds"]["Advanced"]["probability"], 0.6)
            self.assertEqual(res["bucket_odds_stock"]["Team:Advanced"]["mission_count"], 2)
            # Offline filter drops multiplayer TAKE_PICTURE_WITH and renormalizes METAMON_BLOCK to 1.0
            self.assertEqual(res["bucket_odds_za_offline"]["Team:Advanced"]["mission_count"], 1)
            self.assertAlmostEqual(res["bucket_odds_za_offline"]["Team:Advanced"]["entries"][0]["probability"], 1.0)

    def test_item_printer_reader(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_table_fixture(
                root,
                printer.PATHS["base_param"],
                [
                    {"name": "Rankup", "fields": [("LotteryCount", ("Vector", "Int")), ("NeedBP", ("Vector", "Int"))]},
                    {"name": "Bonus", "fields": [("BPDownRate", ("Vector", "Int")), ("MaterialPointUpRate", ("Vector", "Int"))]},
                    {
                        "name": "Row",
                        "fields": [
                            ("NeedLotteryBP", "Int"),
                            ("MaterialPointPercent", "Int"),
                            ("NeedRankupInfos", ("Obj", "Rankup")),
                            ("RankupBonusInfos", ("Obj", "Bonus")),
                            ("FluctuationCount", "Int"),
                        ],
                    },
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [{
                        "NeedLotteryBP": 5,
                        "MaterialPointPercent": 30,
                        "NeedRankupInfos": {"LotteryCount": [25, 75, 175], "NeedBP": [200, 500, 1000]},
                        "RankupBonusInfos": {"BPDownRate": [0, 20, 40, 40], "MaterialPointUpRate": [0, 20, 50, 50]},
                        "FluctuationCount": 10,
                    }]
                },
            )
            write_table_fixture(
                root,
                printer.PATHS["lottery_rate"],
                [
                    {"name": "LVal", "fields": [("DefaultRate", "Int"), ("BonusRate", "Int"), ("SpecialRate", "Int")]},
                    {"name": "LParam", "fields": [("Value", ("Vector", "LVal"))]},
                    {"name": "Row", "fields": [("Param", ("Obj", "LParam"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [{
                        "Param": {
                            "Value": [
                                {"DefaultRate": 950, "BonusRate": 1000, "SpecialRate": 0},
                                {"DefaultRate": 50, "BonusRate": 0, "SpecialRate": 0},
                                {"DefaultRate": 0, "BonusRate": 0, "SpecialRate": 1000},
                            ]
                        }
                    }]
                },
            )
            write_table_fixture(
                root,
                printer.PATHS["effect_table"],
                [
                    {"name": "Eff", "fields": [("Default", "Int"), ("Gold", "Int")]},
                    {"name": "EParam", "fields": [("Default", ("Vector", "Eff")), ("Special", ("Vector", "Eff"))]},
                    {"name": "Row", "fields": [("Param", ("Obj", "EParam"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {"values": [{"Param": {"Default": [{"Default": 100, "Gold": 0}], "Special": [{"Default": 30, "Gold": 70}]}}]},
            )
            write_table_fixture(
                root,
                printer.PATHS["item_table"],
                [
                    {
                        "name": "IVal",
                        "fields": [
                            ("ItemId", "String"),
                            ("ProductionPriority", "Int"),
                            ("EmergePercent", "Int"),
                            ("LotteryItemNumMin", "Int"),
                            ("LotteryItemNumMax", "Int"),
                        ],
                    },
                    {"name": "IParam", "fields": [("FlagName", "String"), ("Value", ("Obj", "IVal"))]},
                    {"name": "Row", "fields": [("Param", ("Obj", "IParam"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [
                        {"Param": {"FlagName": "", "Value": {"ItemId": "ITEM_COMMON", "ProductionPriority": 0, "EmergePercent": 750, "LotteryItemNumMin": 1, "LotteryItemNumMax": 3}}},
                        {"Param": {"FlagName": "FSYS_CLEAR", "Value": {"ItemId": "ITEM_GATED", "ProductionPriority": 3, "EmergePercent": 250, "LotteryItemNumMin": 1, "LotteryItemNumMax": 1}}},
                    ]
                },
            )
            write_table_fixture(
                root,
                printer.PATHS["special_table"],
                [
                    {"name": "SVal", "fields": [("ItemId", "String"), ("EmergePercent", "Int"), ("Num", "Int"), ("ProductionPriority", "Int")]},
                    {"name": "SParam", "fields": [("Value", ("Vector", "SVal"))]},
                    {"name": "Row", "fields": [("Param", ("Obj", "SParam"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [{
                        "Param": {
                            "Value": [
                                {"ItemId": "BALL_MASTER", "EmergePercent": 10, "Num": 1, "ProductionPriority": 4},
                                {"ItemId": "BALL_POKE", "EmergePercent": 990, "Num": 5, "ProductionPriority": 0},
                            ]
                        }
                    }]
                },
            )

            with TrinityArchive(root) as arc:
                res = printer.read_item_printer(arc)

            self.assertEqual([t["bp_per_print"] for t in res["tiers"]], [5, 4, 3, 3])
            self.assertAlmostEqual(res["mode_transition_odds"]["from_default"]["double_item_bonus"], 0.05)
            self.assertEqual(res["regular_pool_full"]["item_count"], 2)
            self.assertEqual(res["regular_pool_pre_clear"]["item_count"], 1)
            self.assertAlmostEqual(res["regular_pool_pre_clear"]["entries"][0]["probability"], 1.0)
            self.assertAlmostEqual(res["pokeball_lotto_pool"]["entries"][0]["probability"], 0.01)

    def test_league_club_reader(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_table_fixture(
                root,
                club.PATHS["board_info"],
                [
                    {
                        "name": "Row",
                        "fields": [
                            ("info_type", "String"),
                            ("club_type", "String"),
                            ("lock_type", "String"),
                            ("locked_board", "String"),
                            ("bp", "Int"),
                            ("once", "Bool"),
                            ("sort_index", "Int"),
                        ],
                    },
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [
                        {"info_type": "ReleaseItemMachine", "club_type": "SCIENCE", "lock_type": "None", "locked_board": "Max", "bp": 200, "once": True, "sort_index": 1},
                        {"info_type": "DoomEncount1", "club_type": "DOME", "lock_type": "All", "locked_board": "Max", "bp": 3000, "once": True, "sort_index": 2},
                        {"info_type": "BBSchoolHead", "club_type": "BOSS", "lock_type": "Boss", "locked_board": "Max", "bp": 10, "once": False, "sort_index": 3},
                    ]
                },
            )
            write_table_fixture(
                root,
                club.PATHS["npc_pairs"],
                [
                    {"name": "Row", "fields": [("npc_type_1", "String"), ("npc_type_2", "String"), ("pair_type", "String")]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {"values": [{"npc_type_1": "COACH_A", "npc_type_2": "COACH_B", "pair_type": "pair_01"}]},
            )
            write_table_fixture(
                root,
                club.PATHS["npc_rewards"],
                [
                    {"name": "Rw", "fields": [("reward_type", "String"), ("reward_id", "Int"), ("count", "Int")]},
                    {"name": "Row", "fields": [("coach", "String"), ("reward_01", ("Obj", "Rw"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {"values": [{"coach": "COACH_A", "reward_01": {"reward_type": "ITEM", "reward_id": 100, "count": 3}}]},
            )
            write_table_fixture(
                root,
                club.PATHS["npc_random_rewards"],
                [
                    {"name": "Row", "fields": [("item_id", "String"), ("count", "Int")]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {"values": [{"item_id": "GIFT_1", "count": 1}, {"item_id": "GIFT_2", "count": 2}]},
            )
            write_table_fixture(
                root,
                club.PATHS["npc_trades"],
                [
                    {"name": "Row", "fields": [("coach", "String"), ("eventTradeLabel", "String")]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {"values": [{"coach": "COACH_A", "eventTradeLabel": "trade_coach_a"}]},
            )
            write_table_fixture(
                root,
                club.TRDATA_PATH,
                WAZA_SCHEMA,
                "TrArray",
                {
                    "values": [
                        {
                            "trid": "su2_bukatu_taro",
                            "battleType": "_2vs2",
                            "changeGem": True,
                            "poke1": _mk_poke("DEV_MAHOIPPU", 84, ["WAZA_DEKOREESYON", "WAZA_GIGADOREIN"]),
                            "poke2": _mk_poke("DEV_NULL", 0, []),
                        },
                        {
                            "trid": "shiano",
                            "battleType": "_2vs2",
                            "changeGem": True,
                            "poke1": _mk_poke("DEV_ZYAROODA", 87, ["WAZA_RIIHUSUTOOMU"]),
                            "poke2": _mk_poke("DEV_NULL", 0, []),
                        },
                    ]
                },
            )

            with TrinityArchive(root) as arc:
                res = club.read_league_club(arc)

            self.assertEqual(res["total_one_time_bp"], 3200)
            self.assertEqual(res["one_time_bp_by_club"]["BOSS"], 0)
            self.assertAlmostEqual(res["random_gifts"][0]["probability"], 0.5)
            self.assertEqual(res["coach_rematch_count"], 2)
            self.assertEqual(res["doubles_moves_stripped"][0]["stripped"], ["WAZA_DEKOREESYON"])

    def test_synchro_reader(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p_blua = root / synchro.MAIN_DYNAMIC_LOOSE
            p_blua.parent.mkdir(parents=True, exist_ok=True)
            p_blua.write_bytes(
                build_blua([
                    ["s2_sub_041", "FEVT_S2_SUB_041_GUIDE_TALK", "FEVT_S2_SUB_041_TUTORIAL", "FSYS_SYNCHRO_POKEMON_ENABLE"],
                ])
            )
            for rel, labels in (
                (synchro.QUEST_TBL, ["s2_sub_041_synchro_01", "s2_sub_041_synchro_02"]),
                (synchro.UI_TBL, ["synchromachine_00_00", "synchromachine_00_01"]),
            ):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(build_tbl(labels))
            eff = root / synchro.START_EFFECT
            eff.parent.mkdir(parents=True, exist_ok=True)
            eff.write_bytes(b"SYNTH")

            with TrinityArchive(root) as arc:
                res = synchro.read_synchro_machine(arc)

            self.assertEqual(res["missing_expected_flags"], [])
            self.assertEqual(res["quest_label_count"], 2)
            self.assertEqual(res["ui_label_count"], 2)
            self.assertTrue(res["start_effect_present"])

    def test_elite_trials_reader_and_party_validator(self) -> None:
        ok, bad = trials.validate_terarium_party(["savanna", "polar"], {"savanna", "coastal", "canyon", "polar"})
        self.assertTrue(ok)
        self.assertEqual(bad, [])
        ok2, bad2 = trials.validate_terarium_party(["savanna", "paldea_south", "kitakami"], {"savanna", "polar"})
        self.assertFalse(ok2)
        self.assertEqual(bad2, [1, 2])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_table_fixture(
                root,
                trials.PATHS["honoo_config"],
                [{"name": "Row", "fields": [("Name", "String"), ("CookingPick", "String")]}, {"name": "Arr", "fields": [("values", ("Vector", "Row"))]}],
                "Arr",
                {"values": [{"Name": "default", "CookingPick": "PICK_SYN"}]},
            )
            write_table_fixture(
                root,
                trials.PATHS["honoo_area"],
                [{"name": "Row", "fields": [("RangeRadius", "Float"), ("LimitRangeRadius", "Float")]}, {"name": "Arr", "fields": [("values", ("Vector", "Row"))]}],
                "Arr",
                {"values": [{"RangeRadius": 33.0, "LimitRangeRadius": 35.0}]},
            )
            write_table_fixture(
                root,
                trials.PATHS["honoo_npc"],
                [
                    {"name": "Btl", "fields": [("TrainerName", "String")]},
                    {"name": "Trd", "fields": [("GiveFood1", "String")]},
                    {"name": "Bri", "fields": [("Money", "Int")]},
                    {
                        "name": "Row",
                        "fields": [
                            ("NpcName", "String"),
                            ("GetFood1", "String"),
                            ("EnableBattle", "Bool"),
                            ("Battle", ("Obj", "Btl")),
                            ("EnableTrade", "Bool"),
                            ("Trade", ("Obj", "Trd")),
                            ("EnableBride", "Bool"),
                            ("Bride", ("Obj", "Bri")),
                            ("FinishName", "String"),
                        ],
                    },
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [{
                        "NpcName": "npc_01",
                        "GetFood1": "ITEM_MAYO",
                        "EnableBattle": True,
                        "Battle": {"TrainerName": "honochallenge_01"},
                        "EnableTrade": False,
                        "Trade": {"GiveFood1": "ITEMID_NONE"},
                        "EnableBride": True,
                        "Bride": {"Money": 50},
                        "FinishName": "FEVT_SDC02_HONOO_FINISH_01",
                    }]
                },
            )
            write_table_fixture(
                root,
                trials.PATHS["hagane_course"],
                [
                    {"name": "Tm", "fields": [("Minutes", "Int"), ("Seconds", "Int"), ("Millisecond", "Int")]},
                    {
                        "name": "Row",
                        "fields": [
                            ("CourseId", "Int"),
                            ("SceneName", "String"),
                            ("ClearTime", ("Obj", "Tm")),
                            ("SmallBonusTime", ("Obj", "Tm")),
                            ("LargeBonusTime", ("Obj", "Tm")),
                            ("BestRecordTimeName", "String"),
                            ("IsClearName", "String"),
                            ("PrizeBP", "Int"),
                            ("FirstPrizeBP", "Int"),
                        ],
                    },
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {
                    "values": [
                        {"CourseId": 1001, "SceneName": "course_story", "ClearTime": {"Minutes": 0, "Seconds": 30, "Millisecond": 0}, "SmallBonusTime": {"Minutes": 0, "Seconds": 5, "Millisecond": 0}, "LargeBonusTime": {"Minutes": 0, "Seconds": 3, "Millisecond": 0}, "BestRecordTimeName": "W_BEST", "IsClearName": "", "PrizeBP": 0, "FirstPrizeBP": 0},
                        {"CourseId": 2001, "SceneName": "course_debug", "ClearTime": {"Minutes": 30, "Seconds": 0, "Millisecond": 0}, "SmallBonusTime": {"Minutes": 0, "Seconds": 5, "Millisecond": 0}, "LargeBonusTime": {"Minutes": 0, "Seconds": 3, "Millisecond": 0}, "BestRecordTimeName": "W_BEST", "IsClearName": "", "PrizeBP": 0, "FirstPrizeBP": 0},
                    ]
                },
            )
            write_table_fixture(
                root,
                trials.PATHS["fairy_questions"],
                [{"name": "Row", "fields": [("sceneName", "String")]}, {"name": "Arr", "fields": [("values", ("Vector", "Row"))]}],
                "Arr",
                {"values": [{"sceneName": "question1"}]},
            )
            write_table_fixture(
                root,
                trials.PATHS["fairy_targets"],
                [
                    {"name": "Node", "fields": [("nodeName", "String"), ("answer", "Bool")]},
                    {"name": "Row", "fields": [("info_0", ("Obj", "Node")), ("info_1", ("Obj", "Node"))]},
                    {"name": "Arr", "fields": [("values", ("Vector", "Row"))]},
                ],
                "Arr",
                {"values": [{"info_0": {"nodeName": "waist", "answer": False}, "info_1": {"nodeName": "cheeks", "answer": True}}]},
            )
            write_table_fixture(
                root,
                trials.TRDATA_PATH,
                WAZA_SCHEMA,
                "TrArray",
                {
                    "values": [
                        {"trid": "honochallenge_01", "battleType": "_2vs2", "changeGem": False, "poke1": _mk_poke("DEV_KAENZISI", 75, ["WAZA_TEDASUKE", "WAZA_KAENHOUSYA"]), "poke2": _mk_poke("DEV_NULL", 0, [])},
                        {"trid": "dragonchallenge_01", "battleType": "_2vs2", "changeGem": False, "poke1": _mk_poke("DEV_RAMUPARUDO", 68, ["WAZA_TATAKITUKERU"]), "poke2": _mk_poke("DEV_NULL", 0, [])},
                        {"trid": "fairy4_02_02", "battleType": "_2vs2", "changeGem": True, "poke1": _mk_poke("DEV_MAHOIPPU", 79, ["WAZA_DEKOREESYON", "WAZA_GIGADOREIN"]), "poke2": _mk_poke("DEV_NULL", 0, [])},
                    ]
                },
            )

            with TrinityArchive(root) as arc:
                res = trials.read_elite_trials(arc)

            self.assertEqual(res["crispin"]["npc_count"], 1)
            self.assertEqual(res["amarys"]["playable_course_count"], 1)
            self.assertEqual(res["lacey"]["questions"][0]["correct_nodes"], ["cheeks"])
            self.assertEqual(len(res["drayton"]["trial_trainers"]), 1)
            self.assertEqual(len(res["doubles_moves_stripped"]), 2)


if __name__ == "__main__":
    unittest.main()
