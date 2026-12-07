"""W20H stage-2 lead runs on the merged mh-08 host (W20H_moves.md, "Stage 2"). Same routes, party edit and moves-03b
stage as W20H_run.py (whose mh-07 plans keep their labels); fresh labels because the host and the module changed.

Plans (Wild Zone 1, private copy of stock-wild-target-01, stock encounters, the W20M3 input route):
  W20H_trace-a02.json         w20h-trace-a02            LARECOMP_W20H_MOVES=trace; Wellspring slot 1, Teal slot 2
  W20H_wellspring-a02.json    w20h-wellspring-tera-a02  W20H on + W9T stage 4 tera (Fire from frame 3400)
  W20H_teal-a02.json          w20h-teal-a02             W20H on, no Tera; Teal slot 1, Wellspring slot 2

W22 stays off in these runs (W22's own runs cover the passives). W20H's W22 links are compile-time, so the install
line must still read w22=1 field=1 on mh-08.

usage: W20H_run2.py --check            static: stage, plans, labels, save and sidecar inputs; no game
       W20H_run2.py <plan.json>        lead slot, one plan per job
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W20H_run as stage1  # noqa: E402  (stage_files, battle_save, mount, plan_env, sidecar)

HOST_DIR, HOST_JOB = 'za-mh-08', 'mh-08'
PLANS = {'w20h-trace-a02': 'W20H_trace-a02.json', 'w20h-wellspring-tera-a02': 'W20H_wellspring-a02.json',
         'w20h-teal-a02': 'W20H_teal-a02.json'}
require = stage1.require


def use_stage2_plans():
    """W20H_run.mount (the run_unified_za_qa layer 'w20h_ingredient') accepts only labels in W20H_run.PLANS."""
    stage1.PLANS = dict(PLANS)


def check_plan(path):
    import BO_check as base
    plan = json.loads(Path(path).read_bytes())
    label = plan['label']
    require(PLANS.get(label) == Path(path).name and not (base.QA / label).exists(), f'{label}: stale or used label')
    require(plan['qa_save_seed'] == 'stock-wild-target-01' and plan['w20h_ingredient'] in stage1.PARTIES, 'route')
    require(30 <= plan['stop_frame'] <= 17200 and len(plan['capture_frames']) <= 18 and
            all(30 <= n <= plan['stop_frame'] for n in plan['capture_frames']), 'frames')
    return label, stage1.plan_env(plan)


def check():
    report, rows = stage1.stage_files()
    require(report['co_rule']['dropped_timelines'] and 'avalon/data/personal_array.bin' in rows, 'moves-03b shape')
    import W20_moves03_check as C
    require(not C.co_rule(stage1.STAGE)['violations'], 'moves-03b violates the CO override rule')
    out = {}
    for label, name in PLANS.items():
        plan = json.loads((HERE / name).read_bytes())
        _, env = check_plan(HERE / name)
        save = stage1.battle_save(stage1.PARTIES[plan['w20h_ingredient']])
        out[label] = dict(env=sorted(env), party=plan['w20h_ingredient'], save_sha256=stage1.digest(save))
    import MH_build as mh
    keys = [m.key for m in mh.modules_for(HOST_JOB)]
    w20h = next(m for m in mh.modules_for(HOST_JOB) if m.key == 'w20h')
    require('W20H_moves2.c' in w20h.sources and keys.index('w9t') < keys.index('w22') < keys.index('w20h'),
            'mh-08 must merge W20H stage 2 after W9T and W22')
    print(json.dumps({'static_check': 'passed', 'stage_manifest': stage1.STAGE_MANIFEST, 'files': len(rows),
                      'host': f'{HOST_DIR} (w9t < w22 < w20h stage 2)', 'plans': out}, indent=1))
    return 0


PRELUDE = re.compile(r'^\[w20h\] prelude (\d+) move=(\d+) .*atk=(\d+)/(-?\d+) spa=(\d+)/(-?\d+) .*now=(\d+)/(\d+) '
                     r'why=([\w-]+) (\w[\w-]*)$', re.M)


def log_checks(label, env):
    import MH_module_run as run
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    switches = [k for k in (stage1.SWITCH, stage1.W9T_SWITCH) if k in env]
    gate = re.findall(rf'\[mh-gate\] {HOST_JOB} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == len(switches) for n in gate), f'MH gate reports other switches: {gate}')
    others = sorted({m.group(0) for key, pattern in run.INSTALL_LINES.items() if key not in ('w9t', 'w20h')
                     for m in re.finditer(pattern + r'(?![ \t]+0\b)', log)})
    require(not others, f'another merged module ran: {others}')
    w20h = re.findall(r'^\[w20h\] installed 1 mode=(\w+) hooks=3 aliases=(\d+) w9t=(\d) w22=(\d) field=(\d) '
                      r'stage=2$', log, re.M)
    require(w20h and w20h[0][0] == env[stage1.SWITCH] and w20h[0][2:] == ('1', '1', '1'),
            f'w20h stage-2 install line (w9t, w22 and field links): {w20h}')
    w9t = re.findall(r'^\[w9t\] installed 1 mode=(\w+) .* stage=4 hooks=(\d+)$', log, re.M)
    require(bool(w9t) == (stage1.W9T_SWITCH in env) and (not w9t or w9t[0] == ('tera', '13')),
            f'w9t stage-4 install: {w9t}')
    prelude = [dict(frame=int(f), move=int(m), atk=int(a), atk_stage=int(as_), spa=int(s), spa_stage=int(ss),
                    type=int(t), cls=int(c), why=w, act=act)
               for f, m, a, as_, s, ss, t, c, w, act in PRELUDE.findall(log)[:24]]
    return dict(w20h=w20h[0], w9t=w9t[:1], prelude=prelude,
                factory=re.findall(r'^\[w20h\] factory .*$', log, re.M)[:4],
                type_ui=re.findall(r'^\[w20h\] type .*$', log, re.M)[:6],
                tera=re.findall(r'^\[w9t\] tera \d+ on .*$', log, re.M)[:2])


def physical(p):
    """Ogerpon's Attack (base 120) beats its Sp. Atk (base 60): the stage-2 class must be physical (1)."""
    return p['atk'] > p['spa'] and p['cls'] == 1


EXPECT = {
    'w20h-trace-a02': lambda s: any(p['move'] == 904 and p['type'] == 10 and p['act'] == 'would-write'
                                    for p in s['prelude']),
    'w20h-wellspring-tera-a02': lambda s: any(p['move'] == 904 and p['type'] == 10 and p['act'] == 'wrote'
                                              for p in s['prelude']) and
    any(p['move'] == 851 and p['type'] == 9 and p['why'] == 'tera' and physical(p) for p in s['prelude']),
    'w20h-teal-a02': lambda s: any(p['move'] == 904 and p['type'] == 11 for p in s['prelude']) and
    any(p['move'] == 851 and p['why'] == 'no-tera' for p in s['prelude']),
}


def run_plan(path):
    import MH_module_run as run
    label, env = check_plan(path)
    plan = json.loads(Path(path).read_bytes())
    import MH_build as mh
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    require(any(m.key == 'w20h' and 'W20H_moves2.c' in m.sources for m in mh.modules_for(HOST_JOB)),
            'mh-08 lacks W20H stage 2')
    require(run.host_pin() is not None, 'Build and smoke mh-08 first')
    use_stage2_plans()
    if stage1.W9T_SWITCH in env:
        env.update(stage1.sidecar(label, stage1.battle_save(stage1.PARTIES[plan['w20h_ingredient']])))
    runner = run.runner(env)
    runner['LAYERS']['w20h_ingredient'] = 'W20H_run'
    status = runner['main'](Path(path))
    if status:
        return status
    summary = {'label': label, 'host': HOST_DIR, **log_checks(label, env), 'visual_review': 'pending'}
    summary['log_passed'] = bool(EXPECT[label](summary))
    (run.QA / label / 'w20h-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return int(not summary['log_passed'])


if __name__ == '__main__':
    sys.modules['W20H_run2'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if len(args) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run_plan(Path(args[0])))
