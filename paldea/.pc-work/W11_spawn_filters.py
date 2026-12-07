"""Write the selected SV edition's effective W5 row eligibility into private staging."""
import argparse
import json
from tempfile import NamedTemporaryFile

from AO_build_spawns import PHASES, SOURCE, masks
from W5D_build_spawns import PRIVATE, compass_layer, read_regions
from W12_spawn_conditions import VERSION_KEY
from sv_source import selected

OUTPUT_ROOT = PRIVATE / "chatgpt" / "W11"


def eligibility(rows, edition):
    return [{"ordinal": ordinal, "phase_mask": masks(row), "weather": None}
            for ordinal, row in enumerate(rows) if row["versiontable"][VERSION_KEY[edition]]]


def check(edition):
    for mask in range(16):
        row = {"timetable": {phase: bool(mask & (1 << i)) for i, phase in enumerate(PHASES)},
               "versiontable": {VERSION_KEY[edition]: True}}
        excluded = dict(row, versiontable={VERSION_KEY[edition]: False})
        assert eligibility([excluded, row], edition) == [{"ordinal": 1, "phase_mask": mask, "weather": None}]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--edition", choices=("scarlet", "violet"))
    parser.add_argument("--compass", action="store_true")
    parser.add_argument("--compass-partial", action="store_true")
    args = parser.parse_args()
    if args.check:
        for edition in ([args.edition] if args.edition else VERSION_KEY):
            check(edition)
        print("Passed all 16 phase masks and edition ordinal checks.")
        return
    donor = selected(expected=args.edition)
    variant = "compass" if args.compass or args.compass_partial else "stock"
    layer = compass_layer(donor, donor.edition, variant, allow_partial=args.compass_partial)
    regions, provenance = read_regions(donor, SOURCE, layer)
    table = {"compass_revision": layer.manifest["delta_revision"] if layer else None, "sources": provenance,
             "regions": {region: eligibility(roster, donor.edition) for region, (_, roster) in regions.items()}}
    output = donor.workspace(OUTPUT_ROOT) / variant / "spawn-filters.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=output.parent, delete=False) as tmp:
        json.dump(table, tmp)
    from pathlib import Path
    Path(tmp.name).replace(output)
    print(output)


if __name__ == "__main__":
    main()
