"""Build the authored EQ handoff. --check validates private Violet evidence only."""
import argparse
import json
from itertools import permutations
from pathlib import Path

from W8_luac import load, walk

PRIVATE = Path("D:/Games/Paldea/pc-agent-20261114/private")
SOURCE = PRIVATE / "w25/violet_main.blua"
OUTPUT = PRIVATE / "chatgpt/EQ/titan-plan.json"
TITANS = (
    ("IWA", "Klawf", "Sweet", "DASH", "08"),
    ("HIKOU", "Bombirdier", "Bitter", "SWIM", "09"),
    ("HAGANE", "Orthworm", "Salty", "HIJUMP", "14"),
    ("JIMEN", "Iron Treads (Violet) / Great Tusk (Scarlet)", "Sour", "GLIDE", "10"),
    ("DRAGON", "Dondozo then Tatsugiri", "Spicy", "CLIMB", "18"),
)


def build():
    functions = {f["path"]: f["k"] for f in walk(load(SOURCE.read_bytes()))}
    rows = []
    for kind, boss, herb, ability, zone in TITANS:
        phase = "3RD" if kind == "DRAGON" else "2ND"
        victory = f"VS_NUSHI_{kind}_{phase}_FINISH_WIN"
        clear = f"WEVT_NUSHI_{kind}_CLEAR"
        food = f"FEVT_NUSHI_{kind}_FOOD_GET"
        end = f"FEVT_NUSHI_{kind}_EVENT_END"
        ride = f"FSYS_RIDE_{ability}_ENABLE"
        cave = f"mp_a_w{zone}_nushi_cave_entrance"
        scene = f"nushi_{kind.lower()}_030"
        for proto, names in (("0.1867", (food, end, ride)), ("0.1868", (food, end, cave)),
                             ("0.30822", (scene, clear)), ("0.15751", (scene,))):
            if not all(name in functions[proto] for name in names):
                raise ValueError(f"{kind}: evidence changed in {proto}")
        if not any(victory in constants for constants in functions.values()):
            raise ValueError(victory)
        rows.append(dict(titan=boss, herb=herb, terminal_win= victory, clear_work=clear,
                         cave=cave, scene_candidate=scene, herb_received=food,
                         feeding_unlock=ride, recovery_complete=end))
    ends = [row["recovery_complete"] for row in rows]
    for order in permutations(ends):
        completed = set()
        for ordinal, flag in enumerate(order, 1):
            completed.add(flag)
            completed.add(flag)
            if len(completed) != ordinal or (completed == set(ends)) != (ordinal == 5):
                raise ValueError("Recovery order invariant failed")
    return dict(status="static design", rows=rows, recovery_order="one plus prior unique EVENT_END flags",
                fifth_scene="Mabosstiff rises and returns Arven’s ball", fifth_requires_all=ends,
                protocol=["PG signals terminal win and persists clear work using its native clear value",
                          "Resume unfinished cave scene on clear work while EVENT_END is false",
                          "Arven finds herb and makes sandwiches; persist FOOD_GET",
                          "Feed edition mount and persist feeding_unlock",
                          "Play recovery beat for current ordinal; commit EVENT_END on scene completion"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    plan = build()
    if not args.check:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        temp = OUTPUT.with_suffix(".tmp")
        temp.write_text(json.dumps(plan, indent=2), encoding="utf-8")
        temp.replace(OUTPUT)
    print("Validated five Titan rows" if args.check else OUTPUT)
