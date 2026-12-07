"""Validate authored beat anchors and emit four private planning documents."""
import argparse
import json
from pathlib import Path

from W8_luac import load, walk

ROOT = Path("D:/Games/Paldea/pc-agent-20261114/private")
BUDGET = {"Ending": 4, "Ace": 2, "Teal": 4, "Indigo": 5}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", required=True, action="store_true")
    parser.parse_args()
    source = ROOT / "w25/violet_main.blua"
    plans = {arc: [] for arc in BUDGET}
    anchors = {}
    for line in Path(__file__).with_suffix(".md").read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("| ") or line.startswith("| Arc "):
            continue
        arc, beat, ids, glue = (field.strip() for field in line.strip("|").split("|"))
        evidence = {} if ids == "-" else {key: anchors.setdefault(key, []) for key in ids.split()}
        plans[arc].append(dict(beat=beat, evidence=evidence, integration=glue))
    for proto in walk(load(source.read_bytes())):
        for key in anchors.keys() & set(proto["k"]):
            anchors[key].append(proto["path"])
    missing = [key for key, paths in anchors.items() if not paths]
    if missing or not all(plans.values()) or 1995 + sum(BUDGET.values()) > 2048:
        raise ValueError(f"Invalid plan or missing source anchors {missing}")
    out = ROOT / "chatgpt/GA"
    out.mkdir(parents=True, exist_ok=True)
    for arc, beats in plans.items():
        plan = dict(arc=arc, new_row_ceiling=BUDGET[arc], beats=beats)
        (out / f"{arc}.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    print(f"Verified {len(anchors)} Violet anchors across {sum(map(len, plans.values()))} beats.")


if __name__ == "__main__":
    main()
