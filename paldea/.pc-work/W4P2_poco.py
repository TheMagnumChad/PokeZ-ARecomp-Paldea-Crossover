"""W4P2 Poco cliff runs (er-poco-cliffs-a04 route) on a W4P2 fixture (W4P2_fixes.py --stage cxp|cxl).

usage: W4P2_poco.py [--check] <plan.json>     (--check validates plan + fixture, no mount, no launch)
"""
import json
import re
import sys
from pathlib import Path

import W4P2_fixes as P               # captures the original W4T2_cliffs.plan before it is patched below
import W4T2_cliffs as cliffs
import W4T2_run as runner

LABELS = {'w4p2-poco': 'cxp', 'w4p2-poco2': 'cxp', 'w4p2-poco3': 'cxp', 'w4p2-poco4': 'cxp', 'w4p2-pocol': 'cxl'}


def plan(albedo, variant, label):
    return P.poco_plan(variant, label)


if __name__ == '__main__':
    label = json.loads(Path(sys.argv[-1]).read_bytes())['label']
    if label not in LABELS:
        raise SystemExit(f'unexpected W4P2 Poco label {label}')
    cliffs.plan = plan               # W4T2_run.prepare compares the plan with cliffs.plan(albedo, variant, label)
    runner.LABEL = re.compile(re.escape(label))
    raise SystemExit(runner.main())
