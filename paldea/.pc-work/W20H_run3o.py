"""W20H stage-3 Ogerpon lead runs on the merged mh-09 host (mh-08 + W22 rev 2 + W20H stage 3; MH_merge.md "mh-09").

Fresh-label versions of the mh-08 W20H a02 runs (W20H_run2.py), on mh-09 with the moves-03c stage (W20_moves03c.py;
the mh-09 data stage). W22 stays off, as in a02: W20H's W22 and W9T links are compile-time, so the install line must
read hooks=6 w9t=1 w22=1 field=1 serial=1 stage=3.

Two route fixes from the mh-08 W22 a01 failures (W22_run.py docstring) apply here too:
  - the Ogerpon under test goes to party slot 2, the seed's active partner ("lead2-*" parties; a01/a02 wrote slot 1,
    which never takes the field);
  - the Wild Zone 1 fight route ("+wz1": W9's paldea-wz1-fight-qa overlay, W9T_trace-wz1-01 input), which waits out the
    f4000 dawn cutscene that ends the night Battle Zone on stock-wild-target-01 before any move lands.

Plans (private copy of stock-wild-target-01):
  W20H_trace-a03.json        w20h-trace-a03            LARECOMP_W20H_MOVES=trace; Wellspring slot 2, Teal slot 3
  W20H_wellspring-a03.json   w20h-wellspring-tera-a03  W20H on + W9T stage 4 tera (Fire from frame 6500); Wellspring
  W20H_teal-a03.json         w20h-teal-a03             W20H on, no Tera; Teal slot 2, Wellspring slot 3

usage: W20H_run3o.py --check            static: stage, plans, labels, save and sidecar inputs; no game
       W20H_run3o.py <plan.json>        lead slot, one plan per job
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W20H_run as stage1  # noqa: E402  (stage_files, battle_save, mount, plan_env, sidecar)
import W20H_run2 as stage2  # noqa: E402  (PRELUDE, physical, the a02 verdicts)

HOST_DIR, HOST_JOB = 'za-mh-09', 'mh-09'
STAGE = stage1.PRIVATE / 'w20/moves-03c'
STAGE_MANIFEST = '9b3f7975a9e4e874bbebc85c788f45decddeeed8d6778b6be4c2576e991e0a4f'
PLANS = {'w20h-trace-a03': 'W20H_trace-a03.json', 'w20h-wellspring-tera-a03': 'W20H_wellspring-a03.json',
         'w20h-teal-a03': 'W20H_teal-a03.json'}
EXPECT = {label: stage2.EXPECT[label.replace('-a03', '-a02')] for label in PLANS}
INSTALL = re.compile(r'^\[w20h\] installed 1 mode=(\w+) hooks=(\d+) aliases=(\d+) w9t=(\d) w22=(\d) field=(\d) '
                     r'serial=(\d) stage=3$', re.M)
require = stage1.require


def use_stage3():
    """In memory only: W20H_run's layer mounts moves-03c and accepts only these labels."""
    stage1.STAGE, stage1.STAGE_MANIFEST, stage1.MOD = STAGE, STAGE_MANIFEST, 'w20m3c'
    stage1.PLANS = dict(PLANS)


use_stage3()


def check_plan(path):
    import BO_check as base
    plan = json.loads(Path(path).read_bytes())
    label = plan['label']
    require(PLANS.get(label) == Path(path).name and not (base.QA / label).exists(), f'{label}: stale or used label')
    party, wz1 = stage1.ingredient(plan['w20h_ingredient'])
    require(plan['qa_save_seed'] == 'stock-wild-target-01' and wz1 and party.startswith('lead2-'),
            'route: a lead2-* party on the +wz1 route')
    require(30 <= plan['stop_frame'] <= 17200 and len(plan['capture_frames']) <= 18 and
            all(30 <= n <= plan['stop_frame'] for n in plan['capture_frames']), 'frames')
    return label, stage1.plan_env(plan)


def modules():
    import MH_build as mh
    mods = mh.modules_for(HOST_JOB)
    keys = [m.key for m in mods]
    w20h = next(m for m in mods if m.key == 'w20h')
    require('W20H_moves3.c' in w20h.sources and keys.index('w9t') < keys.index('w22') < keys.index('w20h'),
            'mh-09 must merge W20H stage 3 after W9T and W22')
    return keys


def check():
    report, rows = stage1.stage_files()
    require(report['kind'] == 'w20-moves-03c' and 'avalon/data/personal_array.bin' in rows, 'moves-03c shape')
    import W20_moves03_check as C
    require(not C.co_rule(STAGE)['violations'], 'moves-03c violates the CO override rule')
    out = {}
    for label, name in PLANS.items():
        plan = json.loads((HERE / name).read_bytes())
        _, env = check_plan(HERE / name)
        save = stage1.battle_save(stage1.PARTIES[stage1.ingredient(plan['w20h_ingredient'])[0]])
        out[label] = dict(env=sorted(env), party=plan['w20h_ingredient'], save_sha256=stage1.digest(save))
    modules()
    print(json.dumps({'static_check': 'passed', 'stage_manifest': STAGE_MANIFEST, 'files': len(rows),
                      'host': f'{HOST_DIR} (w9t < w22 < w20h stage 3)', 'plans': out}, indent=1))
    return 0


def log_checks(label, env):
    import MH_module_run as run
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    switches = [k for k in (stage1.SWITCH, stage1.W9T_SWITCH) if k in env]
    gate = re.findall(rf'\[mh-gate\] {HOST_JOB} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == len(switches) for n in gate), f'MH gate reports other switches: {gate}')
    others = sorted({m.group(0) for key, pattern in run.INSTALL_LINES.items() if key not in ('w9t', 'w20h')
                     for m in re.finditer(pattern + r'(?![ \t]+0\b)', log)})
    require(not others, f'another merged module ran: {others}')
    w20h = INSTALL.findall(log)
    require(w20h and w20h[0][0] == env[stage1.SWITCH] and w20h[0][1] == '6' and w20h[0][3:7] == ('1', '1', '1', '1'),
            f'w20h stage-3 install line (hooks=6, w9t, w22, field and serial links): {w20h}')
    w9t = re.findall(r'^\[w9t\] installed 1 mode=(\w+) .* stage=4 hooks=(\d+)$', log, re.M)
    require(bool(w9t) == (stage1.W9T_SWITCH in env) and (not w9t or w9t[0] == ('tera', '13')),
            f'w9t stage-4 install: {w9t}')
    prelude = [dict(frame=int(f), move=int(m), atk=int(a), atk_stage=int(as_), spa=int(s), spa_stage=int(ss),
                    type=int(t), cls=int(c), why=w, act=act)
               for f, m, a, as_, s, ss, t, c, w, act in stage2.PRELUDE.findall(log)[:24]]
    return dict(w20h=w20h[0], w9t=w9t[:1], prelude=prelude,
                factory=re.findall(r'^\[w20h\] factory .*$', log, re.M)[:4],
                type_ui=re.findall(r'^\[w20h\] type .*$', log, re.M)[:6],
                damage=re.findall(r'^\[w20h\] damage .*$', log, re.M)[:6],
                tera=re.findall(r'^\[w9t\] tera \d+ on .*$', log, re.M)[:2])


def run_plan(path):
    import MH_module_run as run
    label, env = check_plan(path)
    plan = json.loads(Path(path).read_bytes())
    modules()
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    require(run.host_pin() is not None, 'Build and smoke mh-09 first')
    if stage1.W9T_SWITCH in env:
        party = stage1.ingredient(plan['w20h_ingredient'])[0]
        env.update(stage1.sidecar(label, stage1.battle_save(stage1.PARTIES[party])))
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
    sys.modules['W20H_run3o'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if len(args) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run_plan(Path(args[0])))
