"""Run the KR bench replay with the PF and HJ3 traces on za-mh-37."""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path

import KR_run as kr
from PF_build import ENV

run = kr.run
HOST = 'mh-37'


def module_of(plan):
    egg_plan = deepcopy(plan)
    env = egg_plan['hj3_host']['env']
    run.require(env.pop(ENV, None) == '1', f'{ENV}=1 is required for the bench trace')
    module, egg_env, prefix = kr.module_of(egg_plan)
    return module, {**egg_env, ENV: '1'}, prefix


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('plan', type=Path)
    args = parser.parse_args()
    run.HOST_JOB, run.HOST_DIR = HOST, 'za-' + HOST
    run.module_of = module_of
    if args.check:
        run.check([args.plan])
        return 0

    plan = json.loads(args.plan.read_text(encoding='utf-8-sig'))
    module, env, prefix = module_of(plan)
    label = plan['label']
    out = run.QA / label
    run.require(run.host_pin() is not None, f'Build and smoke za-{HOST} first')
    run.require(not out.exists(), f'{label} already used')
    status = run.runner(env)['main'](args.plan)
    if status:
        return status

    log = (out / 'game.log').read_text(encoding='utf-8', errors='replace')
    trace = [line for line in log.splitlines() if line.startswith('[pf] ')]
    summary = {'label': label, 'host': run.HOST_DIR, **kr.log_checks(module, env, prefix, label),
               'readout': kr.readout(label), 'bench_menu_trace': trace}
    (out / 'mh-module-run.json').write_text(json.dumps(summary, indent=1) + '\n', encoding='utf-8')
    run.require('[pf] installed hooks=4/4' in trace, 'The four PF trace hooks did not all install')
    print(json.dumps({'label': label, 'host': run.HOST_DIR, 'pf_lines': len(trace)}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
