"""D1 Reader 6: Synchro Machine unlock event, flags, labels, and activation assets.

Reads directly from a local SV 4.0.0 RomFS image or synthetic fixture directory.
Never outputs dialogue text — only message label names, flag literals, and asset paths.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from blua_reader import parse_blua  # noqa: E402
from trpfs_reader import TrinityArchive, read_tbl_labels  # noqa: E402

MAIN_DYNAMIC_PACK = "arc/scriptluabinreleasemain_dynamicmain_dynamic.blua.trpak"
MAIN_DYNAMIC_LOOSE = "script/lua/bin/release/main_dynamic/main_dynamic.blua"
QUEST_TBL = "message/dat/English/script/s2_sub_041.tbl"
UI_TBL = "message/dat/English/script/synchromachine.tbl"
START_EFFECT = "effect/appli/synchro_machine/synchro_start/synchro_start.trtml"

EXPECTED_FLAGS = (
    "FEVT_S2_SUB_041_GUIDE_TALK",
    "FEVT_S2_SUB_041_TUTORIAL",
    "FSYS_SYNCHRO_POKEMON_ENABLE",
)


def read_synchro_machine(archive: TrinityArchive) -> dict:
    """Verify Synchro Machine unlock script flags, message label counts, and start effect."""
    blua_bytes = archive.read_file(MAIN_DYNAMIC_LOOSE)
    if blua_bytes is None and MAIN_DYNAMIC_PACK in archive.list_packs("main_dynamic"):
        blua_bytes = next(iter(archive.read_pack_members(MAIN_DYNAMIC_PACK).values()))

    found_flags: set[str] = set()
    if blua_bytes is not None:
        root = parse_blua(blua_bytes)

        def walk(proto) -> None:
            strs = proto.string_constants()
            if any("s2_sub_041" in s or "SYNCHRO_POKEMON" in s for s in strs):
                for s in strs:
                    if s.startswith(("FSYS_", "FEVT_", "WEVT_")) and (
                        "S2_SUB_041" in s or "SYNCHRO" in s
                    ):
                        found_flags.add(s)
            for ch in proto.children:
                walk(ch)

        walk(root)

    quest_tbl = archive.read_file(QUEST_TBL)
    ui_tbl = archive.read_file(UI_TBL)
    quest_labels = read_tbl_labels(quest_tbl) if quest_tbl else []
    ui_labels = read_tbl_labels(ui_tbl) if ui_tbl else []

    missing_flags = [f for f in EXPECTED_FLAGS if f not in found_flags]

    return {
        "quest_id": "s2_sub_041",
        "flags_found": sorted(found_flags),
        "missing_expected_flags": missing_flags,
        "quest_label_count": len(quest_labels),
        "ui_label_count": len(ui_labels),
        "ui_labels": ui_labels,
        "start_effect_present": archive.has_file(START_EFFECT),
        "za_integration": {
            "enable_flag": "FSYS_SYNCHRO_POKEMON_ENABLE",
            "host_predicate_module": "paldea/.pc-work/Synchro_attack_evidence.py",
            "shiny_ko_protection": True,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sv", required=True, help="Path to local SV 4.0.0 romfs.bin or fixture directory")
    parser.add_argument("--ooz", default=None, help="Optional path to ooz.dll / libooz.so")
    parser.add_argument("--json", dest="json_out", default=None, help="Optional output JSON path")
    args = parser.parse_args(argv)

    with TrinityArchive(args.sv, ooz_path=args.ooz) as sv:
        data = read_synchro_machine(sv)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
