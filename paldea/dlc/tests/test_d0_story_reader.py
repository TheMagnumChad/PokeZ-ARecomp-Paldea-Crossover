"""Synthetic unit tests for trpfs_reader, blua_reader, and d0_story_reader."""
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

from blua_reader import parse_blua  # noqa: E402
import d0_story_reader as d0  # noqa: E402
from synthetic_fb import build_blua, build_tbl, write_table_fixture  # noqa: E402
from trpfs_reader import TrinityArchive, fnv1a64, read_tbl_labels  # noqa: E402


WAZA_SCHEMA = [
    {"name": "Waza", "fields": [("wazaId", "String")]},
    {
        "name": "Poke",
        "fields": [
            ("devId", "String"),
            ("formId", "Int"),
            ("level", "Int"),
            ("item", "String"),
            ("gemType", "String"),
            ("waza1", ("Obj", "Waza")),
            ("waza2", ("Obj", "Waza")),
            ("waza3", ("Obj", "Waza")),
            ("waza4", ("Obj", "Waza")),
        ],
    },
    {
        "name": "TrRow",
        "fields": [
            ("trid", "String"),
            ("battleType", "String"),
            ("changeGem", "Bool"),
            ("poke1", ("Obj", "Poke")),
            ("poke2", ("Obj", "Poke")),
        ],
    },
    {"name": "TrArray", "fields": [("values", ("Vector", "TrRow"))]},
]

EV_BTL_SCHEMA = [
    {"name": "Waza", "fields": [("wazaId", "String")]},
    {
        "name": "Poke",
        "fields": [
            ("devId", "String"),
            ("formId", "Int"),
            ("level", "Int"),
            ("item", "String"),
            ("gemType", "String"),
            ("waza1", ("Obj", "Waza")),
            ("waza2", ("Obj", "Waza")),
            ("waza3", ("Obj", "Waza")),
            ("waza4", ("Obj", "Waza")),
        ],
    },
    {"name": "EvRow", "fields": [("label", "String"), ("pokeData", ("Obj", "Poke"))]},
    {"name": "EvArray", "fields": [("values", ("Vector", "EvRow"))]},
]


def _mk_poke(dev: str, level: int, moves: list[str], *, form: int = 0, item: str = "ITEMID_NONE", gem: str = "DEFAULT") -> dict:
    padded = list(moves) + ["WAZA_NULL"] * (4 - len(moves))
    return {
        "devId": dev,
        "formId": form,
        "level": level,
        "item": item,
        "gemType": gem,
        "waza1": {"wazaId": padded[0]},
        "waza2": {"wazaId": padded[1]},
        "waza3": {"wazaId": padded[2]},
        "waza4": {"wazaId": padded[3]},
    }


class TestD0StoryReader(unittest.TestCase):
    def test_fnv1a64_and_tbl_roundtrip(self) -> None:
        self.assertEqual(fnv1a64("avalon/data/personal_array.bin"), fnv1a64("avalon/data/personal_array.bin"))
        self.assertNotEqual(fnv1a64("a"), fnv1a64("b"))
        tbl = build_tbl(["sdc01_0010_bbteacher_01", "sdc01_0010_select_01"])
        self.assertEqual(read_tbl_labels(tbl), ["sdc01_0010_bbteacher_01", "sdc01_0010_select_01"])

    def test_blua_parser_extracts_constants(self) -> None:
        blob = build_blua([["sdc01_0050", "FSYS_YMAP_SCENARIO_SDC01_0050", 42, True]])
        root = parse_blua(blob)
        self.assertEqual(len(root.children), 1)
        self.assertIn("FSYS_YMAP_SCENARIO_SDC01_0050", root.children[0].string_constants())

    def test_d0_story_reader_synthetic_campaigns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_table_fixture(
                root,
                d0.TRDATA_PATH,
                WAZA_SCHEMA,
                "TrArray",
                {
                    "values": [
                        {
                            "trid": "sister_01_01",
                            "battleType": "_1vs1",
                            "changeGem": False,
                            "poke1": _mk_poke("DEV_SYN_A", 12, ["WAZA_BITE"]),
                            "poke2": _mk_poke("DEV_NULL", 0, []),
                        },
                        {
                            "trid": "brother_02_01",
                            "battleType": "_2vs2",
                            "changeGem": True,
                            "poke1": _mk_poke("DEV_SYN_B", 80, ["WAZA_ICE_BEAM", "WAZA_TEDASUKE"]),
                            "poke2": _mk_poke("DEV_SYN_C", 82, ["WAZA_DRAGON_PULSE"]),
                        },
                        {
                            "trid": "rival_02_01hono",
                            "battleType": "_1vs1",
                            "changeGem": True,
                            "poke1": _mk_poke("DEV_SYN_D", 87, ["WAZA_FLOWER_TRICK"], gem="AKU"),
                            "poke2": _mk_poke("DEV_NULL", 0, []),
                        },
                    ]
                },
            )
            write_table_fixture(
                root,
                d0.EVENT_BATTLE_PATH,
                EV_BTL_SCHEMA,
                "EvArray",
                {
                    "values": [
                        {"label": "SDC01_kamenoni_1", "pokeData": _mk_poke("DEV_KAMENONI", 20, ["WAZA_ONIKANABOO"], form=2, gem="HONOO")},
                        {"label": "SDC02_0330_kodaikame", "pokeData": _mk_poke("DEV_KODAIGAME", 85, ["WAZA_TERAKURASUTAA"], form=2, gem="NIJI")},
                        {"label": "su2_dokutarou", "pokeData": _mk_poke("DEV_DOKUTAROU", 88, ["WAZA_KUSARIENN"], gem="DOKU")},
                    ]
                },
            )

            blua_path = root / d0.MAIN_DYNAMIC_LOOSE
            blua_path.parent.mkdir(parents=True, exist_ok=True)
            blua_path.write_bytes(
                build_blua([
                    ["sdc01_0050", "EV_SDC01_0050_A", "sister_01_01", "sdc01_0050_tr1010_sister"],
                    ["sdc01_0460", "EV_SDC01_0460_A", "SDC01_kamenoni_1", "FSYS_SCENARIO_GAME_CLEAR_SU1"],
                    ["sdc02_0180", "EV_SDC02_0180_A", "brother_02_01", "FEVT_SDC02_0180_FIRST_TALK"],
                    ["sdc02_0310", "EV_SDC02_0310_A", "SDC02_0330_kodaikame"],
                    ["s2_side01_0185", "rival_02_01hono", "WEVT_COMMON_0080_FIRST_POKEMON"],
                    ["s2_side01_0190", "su2_dokutarou", "FSYS_SCENARIO_LAST_EPISODE_CLEAR"],
                ])
            )
            tbl_p = root / "message/dat/English/script/sdc01_0050.tbl"
            tbl_p.parent.mkdir(parents=True, exist_ok=True)
            tbl_p.write_bytes(build_tbl(["sdc01_0050_sister_01", "sdc01_0050_brother_01"]))

            with TrinityArchive(root) as arc:
                res = d0.read_dlc_story(arc)

            self.assertEqual(res["campaign_counts"], {"teal_mask": 2, "indigo_disk": 2, "mochi_mayhem": 2, "dlc_side": 0})
            self.assertEqual(res["beats"]["sdc01_0050"]["tbl_label_count"], 2)
            self.assertEqual(res["trainers"]["brother_02_01"]["sv_battle_type"], "_2vs2")
            self.assertEqual(res["trainers"]["brother_02_01"]["za_battle_type"], "singles")
            self.assertEqual(res["trainers"]["brother_02_01"]["team"][0]["moves_singles"], ["WAZA_ICE_BEAM"])
            self.assertEqual(res["trainers"]["brother_02_01"]["team"][0]["stripped_doubles_moves"], ["WAZA_TEDASUKE"])
            self.assertEqual(len(res["doubles_moves_stripped"]), 1)
            self.assertEqual(res["event_battles"]["su2_dokutarou"]["level"], 88)


if __name__ == "__main__":
    unittest.main()
