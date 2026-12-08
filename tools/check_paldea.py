"""Run the shared Paldea checks using only this checkout and temporary fixtures."""
import argparse
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "paldea" / ".pc-work"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--missing-sources", action="store_true", help="list unavailable declared inputs by install step")
    args = parser.parse_args()
    sys.path.insert(0, str(WORK))
    import W21_install
    import W21_layers

    _, steps = W21_install.load_steps()
    order = W21_install.topo_order(steps)
    W21_layers.check(steps)
    missing = set()
    affected = 0
    for step_id in order:
        paths = [name for name in W21_install.source_files(steps[step_id]) if not (WORK / name).is_file()]
        if paths:
            missing.update(paths)
            affected += 1
            if args.missing_sources:
                print(f"{step_id}: {', '.join(paths)}")
    print(f"Graph and layer checks passed for {len(order)} steps.", flush=True)
    print(f"Production coverage: {len(missing)} distinct declared sources absent across {affected} steps.", flush=True)
    for directory, command in (
        (WORK, ["W9_flat.py", "--self-test"]),
        (WORK, ["W9_flat_write.py", "--self-test"]),
        (WORK, ["FO_refcheck.py", "--self-test"]),
        (WORK, ["-m", "unittest", "test_synchro_attack_evidence", "test_installer_sources", "W13_compass_delta_test"]),
        (ROOT / "tools", ["-m", "unittest", "test_crossover", "BH_test_stack"]),
    ):
        result = subprocess.run([sys.executable, "-E", "-s", "-B", *command], cwd=directory)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
