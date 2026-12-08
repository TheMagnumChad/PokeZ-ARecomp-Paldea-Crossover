"""D0 Story Reader: read-only verifier for DLC story beats, flags, trainers & event battles.

Reads directly from a player's local Scarlet/Violet 4.0.0 RomFS image (or loose fixture dir
for synthetic tests) and emits a sanitized structural summary (NO dialogue text).

Usage:
    python paldea/dlc/readers/d0_story_reader.py --sv /path/to/romfs.bin [--ooz /path/to/ooz.dll]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from blua_reader import parse_blua  # noqa: E402
from trpfs_reader import TrinityArchive, read_tbl_labels  # noqa: E402

TRDATA_PATH = "world/data/trainer/trdata/trdata_array.bin"
EVENT_BATTLE_PATH = "world/data/battle/eventBattlePokemon/eventBattlePokemon_array.bin"
MAIN_DYNAMIC_PACK = "arc/scriptluabinreleasemain_dynamicmain_dynamic.blua.trpak"
MAIN_DYNAMIC_LOOSE = "script/lua/bin/release/main_dynamic/main_dynamic.blua"

# SV moves that only function in 2v2 doubles (must be stripped in Z-A real-time singles).
DOUBLES_ONLY_MOVES = frozenset({
    "WAZA_TEDASUKE",       # Helping Hand
    "WAZA_KONOYUBITOMARE", # Follow Me
    "WAZA_IKARINOKONA",    # Rage Powder
    "WAZA_WAIDOGAADO",     # Wide Guard
    "WAZA_KOOTINGU",       # Coaching
    "WAZA_SAIDOCHENZI",    # Ally Switch
    "WAZA_SAIHAI",         # Instruct
    "WAZA_OSAKINIDOUZO",   # After You
    "WAZA_DEKOREESYON",    # Decorate
    "WAZA_IYASINOHADOU",   # Heal Pulse
    "WAZA_DORAGONEERU",    # Dragon Cheer
    "WAZA_SAKIOKURI",      # Quash
    "WAZA_AROMAMISUTO",    # Aromatic Mist
})

CAMPAIGN_PREFIXES = {
    "teal_mask": ("sdc01_",),
    "indigo_disk": ("sdc02_",),
    "mochi_mayhem": ("s2_side01_",),
    "dlc_side": ("s1_side02_", "s2_side02_"),
}

BEAT_RE = re.compile(
    r"^(sdc01_\d{4}|sdc01_3gods_[a-c]|sdc01_side01_\d{3}|"
    r"sdc02_\d{4}|sdc02_4kings_[a-d]_\d{2}|"
    r"s2_side01_\d{4}|s1_side02_\d{4}|s2_side02_\d{4})"
)


def convert_pokemon_to_singles(poke: dict) -> dict | None:
    """Project one SV trainer/event Pokémon slot to Z-A singles metadata, flagging doubles-only moves."""
    if not poke or poke.get("devId") in (0, "DEV_NULL", None):
        return None
    raw_moves: list[str] = []
    for i in range(1, 5):
        w = poke.get(f"waza{i}")
        if isinstance(w, dict):
            wid = w.get("wazaId")
            if wid not in (0, "WAZA_NULL", None):
                raw_moves.append(str(wid))
    stripped = [m for m in raw_moves if m in DOUBLES_ONLY_MOVES]
    kept = [m for m in raw_moves if m not in DOUBLES_ONLY_MOVES]
    return {
        "species": str(poke.get("devId")),
        "form": int(poke.get("formId", 0)),
        "level": int(poke.get("level", 0)),
        "item": str(poke.get("item", "ITEMID_NONE")),
        "gem_type": str(poke.get("gemType", "DEFAULT")),
        "moves_singles": kept,
        "stripped_doubles_moves": stripped,
    }


def extract_trainer_summary(row: dict) -> dict:
    """Summarize an SV TrdataMain row with Z-A singles conversion applied."""
    team = []
    for i in range(1, 7):
        slot = convert_pokemon_to_singles(row.get(f"poke{i}"))
        if slot is not None:
            team.append(slot)
    return {
        "trid": str(row["trid"]),
        "sv_battle_type": str(row.get("battleType", "_1vs1")),
        "za_battle_type": "singles",
        "change_gem": bool(row.get("changeGem", False)),
        "team": team,
    }


def read_dlc_story(archive: TrinityArchive) -> dict:
    """Read D0 story beats, trainer rosters, and event battles from an SV archive or fixture."""
    tr_rows = archive.read_table(TRDATA_PATH)["values"]
    tr_by_id = {str(r["trid"]): extract_trainer_summary(r) for r in tr_rows}

    ev_rows = archive.read_table(EVENT_BATTLE_PATH)["values"]
    ev_by_lbl = {
        str(r["label"]): convert_pokemon_to_singles(r["pokeData"])
        for r in ev_rows
    }

    # Load main_dynamic.blua (loose fixture or packed TRPFS)
    blua_bytes = archive.read_file(MAIN_DYNAMIC_LOOSE)
    if blua_bytes is None and MAIN_DYNAMIC_PACK in archive.list_packs("main_dynamic"):
        blua_bytes = next(iter(archive.read_pack_members(MAIN_DYNAMIC_PACK).values()))

    beats: dict[str, dict] = {}
    if blua_bytes is not None:
        root = parse_blua(blua_bytes)

        def walk(proto) -> None:
            strs = proto.string_constants()
            matched = {m.group(1) for s in strs if (m := BEAT_RE.match(s))}
            if 1 <= len(matched) <= 4:
                for beat_id in matched:
                    rec = beats.setdefault(
                        beat_id,
                        {"flags": set(), "trainers": set(), "event_battles": set(), "demos": set(), "actors": set()},
                    )
                    for s in strs:
                        if s.startswith(("FSYS_", "FEVT_", "WEVT_", "WSYS_")):
                            rec["flags"].add(s)
                        elif s in tr_by_id:
                            rec["trainers"].add(s)
                        elif s in ev_by_lbl:
                            rec["event_battles"].add(s)
                        elif s.startswith("EV_"):
                            rec["demos"].add(s)
                        elif any(tok in s for tok in ("_tr0", "_tr1", "_poke_", "event_npc_")):
                            rec["actors"].add(s)
            for ch in proto.children:
                walk(ch)

        walk(root)

    # Attach optional English .tbl label counts (label names only, never dialogue text)
    final_beats = {}
    for beat_id in sorted(beats):
        rec = beats[beat_id]
        tbl = archive.read_file(f"message/dat/English/script/{beat_id}.tbl")
        label_count = len(read_tbl_labels(tbl)) if tbl else 0
        final_beats[beat_id] = {
            "flags": sorted(rec["flags"]),
            "trainers": sorted(rec["trainers"]),
            "event_battles": sorted(rec["event_battles"]),
            "demos": sorted(rec["demos"]),
            "actor_count": len(rec["actors"]),
            "tbl_label_count": label_count,
        }

    referenced_tr = sorted({t for b in final_beats.values() for t in b["trainers"]})
    referenced_ev = sorted({e for b in final_beats.values() for e in b["event_battles"]})
    doubles_stripped = [
        {"trid": tid, "species": p["species"], "stripped": p["stripped_doubles_moves"]}
        for tid in referenced_tr
        for p in tr_by_id[tid]["team"]
        if p["stripped_doubles_moves"]
    ]

    by_campaign = {
        camp: [bid for bid in final_beats if bid.startswith(prefixes)]
        for camp, prefixes in CAMPAIGN_PREFIXES.items()
    }

    return {
        "campaign_counts": {k: len(v) for k, v in by_campaign.items()},
        "beats": final_beats,
        "trainers": {tid: tr_by_id[tid] for tid in referenced_tr},
        "event_battles": {lbl: ev_by_lbl[lbl] for lbl in referenced_ev},
        "doubles_moves_stripped": doubles_stripped,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sv", required=True, help="Path to local SV 4.0.0 romfs.bin or fixture directory")
    parser.add_argument("--ooz", default=None, help="Optional path to ooz.dll / libooz.so")
    parser.add_argument("--json", dest="json_out", default=None, help="Optional path to write JSON summary")
    args = parser.parse_args(argv)

    with TrinityArchive(args.sv, ooz_path=args.ooz) as sv:
        summary = read_dlc_story(sv)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "campaign_counts": summary["campaign_counts"],
                "referenced_trainers": len(summary["trainers"]),
                "referenced_event_battles": len(summary["event_battles"]),
                "doubles_moves_stripped": len(summary["doubles_moves_stripped"]),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
