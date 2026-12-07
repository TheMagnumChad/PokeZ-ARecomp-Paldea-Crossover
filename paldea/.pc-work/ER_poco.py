"""Static Poco fixture and plan using W4T2's verified material and hard-link paths."""
import json
import re
import sys
from pathlib import Path

import W4T2_cliffs as base
import W4T2_run as runner

LABEL = 'er-poco-cliffs-a01'
HERE = Path(__file__).resolve().parent
PLAN = HERE / (LABEL + '.json')
SPEC = HERE / (LABEL + '-spec.json')
base.OUT = base.PRIVATE / 'claude2' / 'er-poco-a01'
base.CLIFF_TILES = ('05_01', '04_01', '05_02', '04_02')
base.REVISION = LABEL
original_plan = base.plan


def plan(albedo='violet', variant='c', label=LABEL):
    value = original_plan(albedo, variant, label)
    value['input'] = base.INPUT.split('9800:')[0] + '9800:STICK_UP:5400'
    value['capture_frames'] = sorted([10400, *range(9800, 15401, 400)])
    value['stop_frame'] = 15600
    return value


base.plan = plan
runner.LABEL = re.compile(re.escape(LABEL))

if __name__ == '__main__':
    if sys.argv[1:] == ['--fixture']:
        if (base.OUT / base.fixture_id('violet', 'c')).exists():
            raise SystemExit('Fixture destination already exists')
        report = base.stage('violet', 'c')
        PLAN.write_text(json.dumps(plan(), indent=2) + '\n')
        SPEC.write_text(json.dumps({'label': LABEL, 'purpose': 'Continuous Poco cliff traversal with SV rock models',
                                    'cwd': str(HERE), 'timeout_seconds': 1500,
                                    'command': [base.PY, '-B', str(Path(__file__).resolve()), str(PLAN)]}, indent=2) + '\n')
        print(report['cliffs']['per_tile'])
    else:
        raise SystemExit(runner.main())

