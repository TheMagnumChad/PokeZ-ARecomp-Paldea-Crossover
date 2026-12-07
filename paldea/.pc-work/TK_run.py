"""TK: fresh-label runner for tk-booster-a01 (W22 rev 3 Booster Energy: not consumed, active until first switch-out,
spent for that battle only, no re-activation on switch-in, item held at battle end). Wraps TI_run (host rebase there).
JQ_run.verdict only recognises the label jq-booster-a01, so booster labels are mapped to it here.
usage: TK_run.py --check | TK_run.py <plan.json> (lead slot only)"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import TI_run as T  # noqa: E402

J = T.J
J.PLANS['tk-booster-a01'] = 'TK_booster-a01.json'
J.SOURCE['tk-booster-a01'] = 'W22_booster-a02.json'
J.PARTY['tk-booster-a01'] = 'lead2-tusk-bundle'
T.R.PLANS['tk-booster-a01'] = 'TK_booster-a01.json'
T.R2.PLANS['tk-booster-a01'] = 'TK_booster-a01.json'
_verdict = J.verdict
J.verdict = lambda label, events: _verdict('jq-booster-a01' if 'booster' in label else label, events)

if __name__ == '__main__':
    sys.modules['TI_run'] = T
    a = sys.argv[1:]
    if a == ['--check']:
        raise SystemExit(T.check())
    if len(a) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(J.run_plan(Path(a[0])))
