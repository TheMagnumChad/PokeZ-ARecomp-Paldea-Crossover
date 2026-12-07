"""Run the Terapagos and Hearthflame Ogerpon passive tests on mh-26."""

import re
import sys
from pathlib import Path

import W9T_run5 as runner


TERAPAGOS = 'pz-terapagos-a01'
OGERPON = 'pz-ogerpon-a01'
SOURCE_LABELS = {TERAPAGOS: 'w9t5-terapagos-a01', OGERPON: 'w9t5-ogerpon-a01'}
PLANS = {TERAPAGOS: 'PZ_terapagos-a01.json', OGERPON: 'PZ_ogerpon-a01.json'}
base_verdict = runner.verdict
base_log_checks = runner.log_checks


def verdict(label, w22, w9t):
    checks = base_verdict(SOURCE_LABELS[label], w22, w9t)
    if label == TERAPAGOS:
        checks['tera_shell'] = runner.R.has(w22, 'shell', 'eff=1', 'wrote')
        checks['field_clear'] = bool(w22.get('field_clear'))
    else:
        checks['embody_stat_write'] = runner.R.has(w22, 'stat', 'species=832', 'stat=atk', 'boost=atk/embody', 'wrote')
    checks['passed'] = all(value for key, value in checks.items() if key != 'passed')
    return checks


def log_checks(label, env):
    log, w22, w9t = base_log_checks(label, env)
    runner.require(re.search(r'^\[w20h\] installed 1 mode=on .* w9t=1 w22=1 field=1 .* stage=3$', log, re.M),
                   'W20H stage 3 must install with the W9T, W22 and field links')
    clear = re.findall(r'^\[w20h\] field (\d+) (clear fighter=.*)$', log, re.M)
    w22['field_clear'] = [(int(frame), row) for frame, row in clear]
    return log, w22, w9t


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: PZ_run.py <plan.json>')
    runner.HOST_DIR, runner.HOST_JOB = 'za-mh-26', 'mh-26'
    runner.R.HOST_DIR, runner.R.HOST_JOB = runner.HOST_DIR, runner.HOST_JOB
    runner.R.PLANS = PLANS
    runner.verdict = verdict
    runner.log_checks = log_checks
    raise SystemExit(runner.run_plan(Path(sys.argv[1])))
