"""W25M native run: one W25 gym-test control on the combined ET stage, on the closed za-mh-14 host, with ONE W25M
module switched on (w25t2 ESP judge or w25o2 Olive Roll). Lead slot only. See W25_gym_tests.md "W25M".

The control is an ordinary W25 course control (W25_run: DK -> W25 combined stage -> PG overlay, as ET/EY run it, with
EY's W16 behaviour after the W12 forms) plus one `w25t2_host` or `w25o2_host` block in MH_module_run's shape:
    "w25t2_host": {"module": "w25t2", "env": {"LARECOMP_W25T_ESP": "1"}, "log_prefix": "[w25t2]"}
MH_module_run supplies the host: run_unified_za_qa is compiled in memory with the za-mh-14 selection and the module
env (the shared runner file is not modified), the receipt must equal the current MH mh-14 plan, and afterwards the
log must show the boot gate with exactly that switch, the module's own "installed 1" line and no other module's.
W25_run checks the saved flags (w25_expect). Then the W25M evidence:
  esp-judge   the [w25t2] call/judge/verdict lines replay SV's rule (+1/-1, fail at the threshold, pass after the
              last call) and the saved flags agree with the logged verdict (fail: R1_FAIL and EX1_FAILED; pass:
              R1_PASS and EX1_DONE, R1_PERFECT exactly when perfect).
  olive-bind  [w25o2] named <olive>, then bound.
  olive-push  bound, at least one push line, and the olive moved by more than W25M_MOVED metres.
  seed        saved flags only (a talk leg that prepares the next leg's private save).
A summary goes to <qa run>/w25m-run.json.

usage: W25M_run.py <control.json>             lead slot (W25M_w25m-*-spec.json)
       W25M_run.py --check <control.json>...  static: plan rules, host (if built). No game.
"""
from argparse import ArgumentParser
import json
import math
import os
from pathlib import Path
import re
import sys
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import MH_module_run as run  # noqa: E402

run.HOST_JOB, run.HOST_DIR = 'mh-14', 'za-mh-14'
MODULES = ('w25t2', 'w25o2')
EVIDENCE = ('seed', 'esp-judge', 'olive-bind', 'olive-push')
W25M_MOVED = 3.0


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plan_rules(plan):
    module, env, prefix = run.module_of(plan)
    require(module.key in MODULES, f'{module.key} is not a W25M module')
    w = plan.get('w25m')
    require(isinstance(w, dict) and w.get('evidence') in EVIDENCE, 'missing w25m evidence block')
    require(w['evidence'] == 'seed' or (module.key == 'w25t2') == (w['evidence'] == 'esp-judge'),
            'evidence does not match the module')
    value = plan['w6t_ingredient']
    require(value.get('et_combined') is True and value.get('w25_layout') == 'field' and value.get('pg_sha256'),
            'W25M controls run on the combined ET stage with PG')
    if w['evidence'] == 'olive-push':
        require(env.get('LARECOMP_W25O_OLIVE') == 'push', 'olive-push needs LARECOMP_W25O_OLIVE=push')
    return module, env, prefix, w


def mount_like_ey():
    """EY_replay's W16-after-forms mount and ET_replay's PG root, then PG's mount for the W25 layer."""
    import DI_form_slots
    import W16_mount
    import PG_progression as pg

    forms = DI_form_slots.mount

    def mount_with_behavior(data, *args, **kwargs):
        report = forms(data, *args, **kwargs)
        W16_mount.mount(data)
        return report
    DI_form_slots.mount = mount_with_behavior
    os.environ['PG_ET_ROOT'] = str(pg.w.PRIVATE / ('chatgpt/ET/r1' + (pg.w.TALK_SUFFIX if pg.w.TF20 else '')))
    pg.W25_run.mount = pg.mount
    return pg


def own_lines(label, prefix):
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    return [line for line in log.splitlines() if line.startswith(prefix + ' ')]


def saved_flags(label, names):
    from BO_check import contract
    from AS_run_w18_mega import SAVE_MAIN
    import W25_run
    from DK_league import w
    raw = (run.QA / label / SAVE_MAIN).read_bytes()
    on = W25_run.flags_in(raw, contract())
    return {n: w.fnv1a64(n) in on for n in names}


def esp_judge(label, w):
    lines = own_lines(label, '[w25t2]')
    calls = [tuple(map(int, m.groups())) for m in (re.match(r'\[w25t2\] call r=(\d+) n=(\d+) ', s) for s in lines) if m]
    judged = [tuple(int(x) for x in m.groups()) for m in
              (re.match(r'\[w25t2\] judge r=(\d+) n=(\d+) hit=(\d) score=(-?\d+) ', s) for s in lines) if m]
    verdicts = [m.groups() for m in (re.match(r'\[w25t2\] verdict r=(\d+) (\w+) score=(-?\d+) right=(\d+)/(\d+)', s)
                                     for s in lines) if m]
    writes = [m.groups() for m in (re.match(r'\[w25t2\] write r=(\d+) ok=(\d)', s) for s in lines) if m]
    require(calls and judged, 'no [w25t2] call/judge lines: the round never started or the judge never ran')
    r1 = [j for j in judged if j[0] == 1]
    score = right = 0
    expect = None
    for n, (_, number, hit, logged) in enumerate(r1, 1):
        require(number == n, f'round 1 judged call {number} as #{n}')
        score += 1 if hit else -1
        right += hit
        require(logged == score, f'call {n}: logged score {logged}, SV rule gives {score}')
        if expect is None and score <= w['fail_score']:
            expect = 'fail'
        if expect is None and n == w['calls'][0]:
            expect = 'perfect' if right == n else 'pass'
    v1 = [v for v in verdicts if v[0] == '1']
    require(len(v1) == 1 and v1[0][1] == expect, f'round 1 verdict {v1} differs from the SV rule ({expect})')
    require(('1', '1') in writes, 'the round 1 verdict was never written through the setter')
    k = 'CROSSOVER_SV_GYMTEST_ESPER_R1_'
    names = [k + 'PASS', k + 'PERFECT', k + 'FAIL', 'CROSSOVER_W25_ESPER_EX1_DONE', 'CROSSOVER_W25_ESPER_EX1_FAILED']
    got = saved_flags(label, names)
    want = {k + 'FAIL': expect == 'fail', k + 'PASS': expect != 'fail', k + 'PERFECT': expect == 'perfect',
            'CROSSOVER_W25_ESPER_EX1_FAILED': expect == 'fail', 'CROSSOVER_W25_ESPER_EX1_DONE': expect != 'fail'}
    require(got == want, f'saved flags {got} disagree with the verdict {expect}')
    return {'round1': expect, 'calls_seen': len([c for c in calls if c[0] == 1]), 'judged': len(r1), 'flags': got}


def olive(label, w, push):
    lines = own_lines(label, '[w25o2]')
    require(any(s.startswith(f'[w25o2] named {w["olive"]} ') and 'olive=1' in s for s in lines),
            'the olive was never bound by name at the named factory')
    bound = [s for s in lines if s.startswith('[w25o2] bound olive ')]
    require(bound, 'no [w25o2] bound line (Player or olive actor not resolved)')
    out = {'named': True, 'bound': bound[0]}
    if push:
        pushes = [s for s in lines if s.startswith('[w25o2] push olive ')]
        require(pushes, 'no [w25o2] push line: the player never pushed the olive')
        b = [float(x) for x in bound[0].split()[3:6]]
        p = [float(x) for x in pushes[-1].split()[3:6]]
        moved = math.dist((b[0], b[2]), (p[0], p[2]))
        require(moved > W25M_MOVED, f'the olive moved {moved:.2f} m (need > {W25M_MOVED})')
        out.update(pushes=len(pushes), moved=round(moved, 2),
                   blocks=sum(s.startswith('[w25o2] block ') for s in lines),
                   respawns=sum(s.startswith('[w25o2] respawn ') for s in lines))
    return out


def check(paths):
    receipt = run.host_pin()
    out = []
    for path in paths:
        plan = json.loads(Path(path).read_text(encoding='utf-8-sig'))
        module, env, prefix, w = plan_rules(plan)
        require(not (run.QA / plan['label']).exists(), f'{plan["label"]} already used')
        out.append({'plan': Path(path).name, 'label': plan['label'], 'module': module.key, 'env': env,
                    'evidence': w['evidence'], 'seed': plan.get('qa_save_seed') or plan.get('supplied_save_seed')})
    print(json.dumps({'static_check': 'passed', 'host': run.HOST_DIR if receipt else f'{run.HOST_DIR} not built yet',
                      'plans': out}, indent=1))
    return 0


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('plans', nargs='+', type=Path)
    args = cli.parse_args()
    if args.check:
        return check(args.plans)
    require(len(args.plans) == 1, 'one control per slot job')
    path = args.plans[0]
    plan = json.loads(path.read_text(encoding='utf-8-sig'))
    module, env, prefix, w = plan_rules(plan)
    require(run.host_pin() is not None, 'Build mh-14 first (MH_mh-14-build-spec.json)')
    pg = mount_like_ey()
    scope = run.runner(env)                       # za-mh-14 + this module's env, in memory
    shim = types.ModuleType('run_unified_za_qa')
    shim.__dict__.update(scope)
    sys.modules['run_unified_za_qa'] = shim       # W25_run.run imports it by name
    status = pg.W25_run.run(path)
    summary = {'w25m_run': module.key, 'label': plan['label'], 'host': run.HOST_DIR, 'w25_run_status': status}
    summary.update(run.log_checks(module, env, prefix, plan['label']))
    if w['evidence'] == 'esp-judge':
        summary['esp'] = esp_judge(plan['label'], w)
    elif w['evidence'] != 'seed':
        summary['olive'] = olive(plan['label'], w, w['evidence'] == 'olive-push')
    (run.QA / plan['label'] / 'w25m-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return status


if __name__ == '__main__':
    raise SystemExit(main())
