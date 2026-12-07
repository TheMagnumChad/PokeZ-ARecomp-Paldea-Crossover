"""Check declared output witnesses in W21 dependency order without running steps."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import W21_install as w


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--plan", type=Path, default=w.STEPS)
    cli.add_argument("--report", type=Path, required=True)
    cli.add_argument("--strict", action="store_true")
    args = cli.parse_args()
    _, steps = w.load_steps(args.plan)
    order = w.topo_order(steps)
    missing = 0
    with args.report.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(("profile", "step", "declared_output", "witness", "result"))
        for edition, compass in (("violet", False), ("violet", True), ("scarlet", False)):
            inp = w.Inputs(edition=edition, fixture=True, compass=compass, partial=False)
            for sid in order:
                step = steps[sid]
                profile = f"{edition}-{inp.profile}"
                skip = w.active(step, inp)
                resolved = w.outputs(step, inp)
                if not resolved or skip:
                    writer.writerow((profile, sid, "", "", f"skipped: {skip}" if skip else "no declared output"))
                    continue
                for spec in resolved:
                    path = spec["path"]
                    receipt = spec.get("manifest") or spec.get("receipt")
                    witness = path / receipt if receipt else path
                    present = witness.is_file() if receipt else witness.exists()
                    missing += not present
                    writer.writerow((profile, sid, path, witness,
                                     "present" if present else "absent in retained workspace"))
    print(f"{len(order)} steps x 3 profiles; {missing} absent output witnesses")
    return int(args.strict and missing > 0)


if __name__ == "__main__":
    raise SystemExit(main())
