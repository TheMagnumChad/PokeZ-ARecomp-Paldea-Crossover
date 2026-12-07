"""IW: one W8 rider-seat capture plan on the closed, smoked za-mh-18 host (MH_module_run, w8-ride module only).

The plan carries a `w8_ride_host` block ({"module": "w8-ride", "env": {"LARECOMP_QA_RIDE": "1"}, "log_prefix":
"[qa-ride]"}) and the layer key "iw_rider_seat": 999 (IW_rider_seat.mount: the retargeted SV rider set).
Uses W8T_trace_run's launch-anchor fix; requires "[qa-ride] installed 1".
usage: IW_run.py <plan.json>            lead slot (iw-seat-999a-spec.json)
       IW_run.py --check <plan.json>    static: plan rules, label, host (if built). No game.
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W8T_trace_run as trace  # noqa: E402  (launch-anchor fix + MH_module_run)

run = trace.run
run.HOST_JOB = 'mh-18'
run.HOST_DIR = 'za-mh-18'
base_runner = run.runner


def runner(env):
    scope = base_runner(env)
    scope['LAYERS']['iw_rider_seat'] = 'IW_rider_seat'
    return scope


def main(argv):
    check = argv[:1] == ['--check']
    paths = [Path(a) for a in argv[1 if check else 0:]]
    run.require(len(paths) == 1, __doc__)
    if check:
        return run.check(paths)
    plan = json.loads(paths[0].read_text(encoding='utf-8-sig'))
    module, env, prefix = run.module_of(plan)
    run.require(module.key == 'w8-ride' and prefix == '[qa-ride]', 'not a W8 ride plan')
    run.require(plan.get('iw_rider_seat') == 999, 'no IW rider-seat layer')
    run.require(run.host_pin() is not None, 'Build and smoke za-mh-18 first')
    run.require(not (run.QA / plan['label']).exists(), f'{plan["label"]} already used')
    status = runner(env)['main'](paths[0])
    if status:
        return status
    summary = {'mh_module_run': module.key, 'label': plan['label'], 'host': run.HOST_DIR,
               **run.log_checks(module, env, prefix, plan['label'])}
    log = (run.QA / plan['label'] / 'game.log').read_text(encoding='utf-8', errors='replace')
    run.require(re.search(r'^\[qa-ride\] installed 1 ', log, re.M), 'qa-ride not installed')
    (run.QA / plan['label'] / 'mh-module-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
