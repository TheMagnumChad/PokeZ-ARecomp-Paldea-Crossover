"""LV: ride-unlock gate checks on the mh-25 host (JA_run shape: ja-ride + w8-ride), through JA_run's runner.

JA_run.plan_rules pins w8_ride_env to {LARECOMP_QA_RIDE: 1}. LV plans may add the two QA ride keys the gates need,
both read only by the ride modules (no new MH module env, no manifest change):
  LARECOMP_QA_RIDE_DASH_BUTTON  zr   hold ZR for the dash (the default, a stick click, has no input token)
  LARECOMP_QA_RIDE_UNLOCK       dash | all | a comma list of dash,swim,hijump,glide,climb: forces those abilities open
                                (QA stand-in for a Titan flag in a save: ja-ride ORs it into its W7 snapshot)
The ja-ride switch stays {LARECOMP_JA_RIDE: a|b} and the host log checks only see the two real module switches.
usage: LV_run.py <plan.json>          lead slot (lv-ride-a01.json locked, lv-ride-a02.json dash forced open)
       LV_run.py --check <plan.json>  static: plan rules, label, stages, JA_build check, merge/host state. No game.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import JA_run as ja  # noqa: E402

RIDE_QA = {'LARECOMP_QA_RIDE_DASH_BUTTON': ('zr',),
           'LARECOMP_QA_RIDE_UNLOCK': ('dash', 'swim', 'hijump', 'glide', 'climb', 'all')}
_base_rules, _base_checks = ja.plan_rules, ja.log_checks


def rules(plan):
    plan = json.loads(json.dumps(plan))                       # never mutate the caller's plan
    ride = plan.get('w8_ride_env')
    ja.require(isinstance(ride, dict) and ride.get(ja.RIDE_ENV) == '1', 'w8_ride_env must carry LARECOMP_QA_RIDE=1')
    extra = {k: ride.pop(k) for k in list(ride) if k != ja.RIDE_ENV}
    for key, value in extra.items():
        ja.require(key in RIDE_QA, f'{key} is not an LV ride QA key {sorted(RIDE_QA)}')
        parts = value.split(',') if isinstance(value, str) else []
        ja.require(parts and all(p in RIDE_QA[key] for p in parts), f'{key}={value!r} is not an accepted value')
    ja.require('lv_expect' in plan and plan['lv_expect'].get('gate') in ('locked', 'open'), 'lv_expect.gate locked|open')
    ja.require(('LARECOMP_QA_RIDE_UNLOCK' in extra) == (plan['lv_expect']['gate'] == 'open'),
               'gate=open needs LARECOMP_QA_RIDE_UNLOCK, gate=locked must not set it')
    ja.require(extra.get('LARECOMP_QA_RIDE_DASH_BUTTON') == 'zr' and ':ZR:' in plan.get('input', ''),
               'the dash test holds ZR (DASH_BUTTON=zr)')
    return dict(_base_rules(plan), **extra)


def checks(label, env):
    real = {k: v for k, v in env.items() if k not in RIDE_QA}   # the boot gate logs module switches only
    out = _base_checks(label, real)
    log = (ja.run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    plan = json.loads((HERE / f'{label}.json').read_text(encoding='utf-8-sig')) if (HERE / f'{label}.json').is_file() else {}
    gate = plan.get('lv_expect', {}).get('gate')
    dash_on = ja.re.findall(r'^\[qa-ride\] dash 1 ', log, ja.re.M)
    unlock = ja.re.findall(r'^\[ja\] unlock (\w\w) -> (\w\w) ', log, ja.re.M)
    ja.require(unlock, 'no [ja] unlock line: the gate snapshot never ran')
    if gate == 'locked':
        ja.require(all(int(new, 16) == 0 for _, new in unlock) and not dash_on,
                   f'locked run: dash must stay blocked (unlock {unlock}, dash lines {len(dash_on)})')
    elif gate == 'open':
        ja.require(any(int(new, 16) & 1 for _, new in unlock) and dash_on, f'open run: dash must engage ({unlock}, {len(dash_on)})')
    return dict(out, lv_gate=gate, lv_unlock=unlock[:4], lv_dash_lines=len(dash_on))


ja.plan_rules, ja.log_checks = rules, checks

if __name__ == '__main__':
    sys.exit(ja.main(sys.argv[1:]))
