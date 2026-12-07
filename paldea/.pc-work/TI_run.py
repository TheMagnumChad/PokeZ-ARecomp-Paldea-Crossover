"""TI (W22): fresh-label native specs for the user-listed passives on the newest merged host carrying W22 rev 3.

  ti-booster-a01   Great Tusk + Iron Bundle hold Booster Energy: active, used-up on switch-out, spent-this-battle on
                   switch-in, item still held at the battle result (JQ_run verdict)
  ti-palafin-a01   Palafin swapped out and back: Zero to Hero form 1, logical stat writes (JQ_run verdict)
  ti-terapagos-a01 Tera Shift, Tera Shell x0.5, Tera -> Stellar form 2 (QA_w22_run verdict; W22 on + W9T tera + W20H on)
  ti-ogerpon-a01   Embody Aspect: Tera form 6, mask stat x3/2, Tera type from lock (QA_w22_run verdict)
Dispatches to JQ_run / QA_w22_run after rebasing their host. Lead slot only for a plan run (host built + smoked first).

usage: TI_run.py --check        static, no game
       TI_run.py <plan.json>    lead slot only
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import JQ_run as J  # noqa: E402
import QA_w22_run as Q  # noqa: E402
import W22_run as R  # noqa: E402
import W22_run2 as R2  # noqa: E402

HOST_DIR, HOST_JOB = 'za-mh-45', 'mh-45'      # rebase: change both (any host with w22 rev 3 + w9t + w20h)
JP = {'ti-booster-a01': ('TI_booster-a01.json', 'W22_booster-a02.json', 'lead2-tusk-bundle'),
      'ti-palafin-a01': ('TI_palafin-a01.json', 'W22_palafin-a02.json', 'lead2-palafin-tusk')}
QP = {'ti-terapagos-a01': ('TI_terapagos-a01.json', 'QA_terapagos-a01.json', 'qa-terapagos-a01'),
      'ti-ogerpon-a01': ('TI_ogerpon-a01.json', 'QA_ogerpon-a01.json', 'qa-ogerpon-a01')}
PLANS = {**{k: v[0] for k, v in JP.items()}, **{k: v[0] for k, v in QP.items()}}

J.HOST_DIR, J.HOST_JOB = HOST_DIR, HOST_JOB
J.PLANS = {k: v[0] for k, v in JP.items()}
J.SOURCE = {k: v[1] for k, v in JP.items()}
J.PARTY = {k: v[2] for k, v in JP.items()}
Q.HOST_DIR, Q.HOST_JOB = HOST_DIR, HOST_JOB
Q.PLANS = {k: v[0] for k, v in QP.items()}
Q.SOURCE = {k: v[1] for k, v in QP.items()}
Q.OLD.update({k: Q.OLD[v[2]] for k, v in QP.items()})
R.PLANS = dict(PLANS)
R.HOST_DIR, R.HOST_JOB = HOST_DIR, HOST_JOB
R2.PLANS, R2.HOST_DIR, R2.HOST_JOB = dict(PLANS), HOST_DIR, HOST_JOB


def check():
    import subprocess
    t = subprocess.run([sys.executable, '-B', str(HERE / 'MH_chain_selftest.py'), 'W22_build3'], cwd=HERE,
                       capture_output=True, text=True)
    R.require(t.returncode == 0, f'W22_build3 chain self-test failed: {t.stderr.strip()[-400:]}')
    import MH_build as mh
    mods = {m.key: m for m in mh.modules_for(HOST_JOB)}
    R.require('W22_passives3.c' in mods['w22'].sources and 'w9t' in mods and 'w20h' in mods, f'{HOST_JOB} chain')
    out = {'static_check': 'passed', 'host': HOST_DIR, 'scope': J.scope(), 'jq_fixtures': J.fixtures(),
           'qa_fixtures': Q.fixtures(), 'plans': {**J.plan_checks(), **Q.plan_checks()}}
    print(json.dumps(out, indent=1)[:3000])
    return 0


if __name__ == '__main__':
    sys.modules['TI_run'] = sys.modules[__name__]
    # Lead 2026-12-02 (TK finding): JQ_run.verdict only knows 'jq-booster-a01'; route any booster label to it.
    _verdict = J.verdict
    J.verdict = lambda label, events: _verdict('jq-booster-a01' if 'booster' in label else label, events)
    a = sys.argv[1:]
    if a == ['--check']:
        raise SystemExit(check())
    if len(a) != 1:
        raise SystemExit(__doc__)
    label = json.loads(Path(a[0]).read_bytes())['label']
    raise SystemExit((J if label in J.PLANS else Q).run_plan(Path(a[0])))
