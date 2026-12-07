"""W22 rev 2 lead run on the merged mh-09 host (mh-08 with W22_passives2.c; W22_passives.md section 9).

It reuses W22_run's stage, party edit and layer (W12 -02, moves-03b, the W19 item table, private seed copy), pointing
W22_run.PLANS and its host at the rev-2 label in memory, as W20H_run2 does for W20H.

  W22_booster-a02.json   w22-booster-a02   W22 on (rev 2). Great Tusk and Iron Bundle both hold Booster Energy.
    Great Tusk is boosted on entry, swapped out (R, ZR) and back (L, ZR), then fights on until the battle result.
    Pass: boosted on entry (Atk stat wrote), "used-up held" at the first switch-out, "spent-this-battle" and no new
    Booster boost on the switch-in, Attack unboosted after it, and an "end ... reason=battle-result item=2850" line:
    the item is still held when the battle ends. Iron Bundle's own Booster (Speed) runs independently.

  W22_trace/palafin/terapagos/ogerpon-a02.json: the unchanged a01 behaviour on mh-09 under fresh labels, run by
    W22_run.run_plan (W9T sidecar, W20H companion, EXPECT) with its install check widened to "exit=serial rev=2".
  All five use the "lead2-*+wz1" parties: subject in slot 2 (the seed's active partner), Wild Zone 1 fight route
    (W22_run.py docstring: why every mh-08 a01 run logged nothing past install).

usage: W22_run2.py --check         static: plan, label, save, stages; no game
       W22_run2.py <plan.json>     lead slot
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W22_run as R  # noqa: E402

HOST_DIR, HOST_JOB = 'za-mh-09', 'mh-09'
PLANS = {'w22-booster-a02': 'W22_booster-a02.json', 'w22-trace-a02': 'W22_trace-a02.json',
         'w22-palafin-a02': 'W22_palafin-a02.json', 'w22-terapagos-a02': 'W22_terapagos-a02.json',
         'w22-ogerpon-a02': 'W22_ogerpon-a02.json'}
BOOSTER = 'w22-booster-a02'     # rev-2 lifecycle verdict below; the other labels use W22_run's a01 checks (EXPECT)
R.PLANS = PLANS                         # in memory: W22_run's mount and plan checks accept only the rev-2 label
R.HOST_DIR, R.HOST_JOB = HOST_DIR, HOST_JOB
require = R.require
INSTALL = re.compile(r'^\[w22\] installed 1 mode=(\w+) hooks=6 passives=(\d+) forms_ready=(\d+) booster=(\d+) '
                     r'w9t=(\d) tera_lock=(\d) exit=(\w+) rev=2$', re.M)


def ordered(events):
    """[w22] lines in log order as (frame, kind, text)."""
    return sorted(((f, k, r) for k, rows in events.items() for f, r in rows), key=lambda row: row[0])


def booster_verdict(events, species=978):
    rows = [(f, k, r) for f, k, r in ordered(events) if f'species={species} ' in r + ' ']
    leave = next((f for f, k, r in rows if k == 'leave'), None)
    if leave is None:
        return {'passed': False, 'why': 'no switch-out of the Booster holder'}
    back = next((f for f, k, r in rows if k == 'bind' and f > leave), None)
    before = [(k, r) for f, k, r in rows if f <= leave]
    after = [(k, r) for f, k, r in rows if back is not None and f >= back]
    checks = {
        'boosted_on_entry': any(k == 'booster' and 'active held' in r for k, r in before) and
        any(k == 'boost' and 'source=booster applied' in r for k, r in before) and
        any(k == 'stat' and 'stat=atk' in r and 'boost=atk/booster' in r and r.endswith('wrote') for k, r in before),
        'used_up_on_first_switch_out': any(k == 'booster' and 'used-up held' in r for f, k, r in rows if f >= leave),
        'switched_back_in': back is not None,
        'not_back_on_switch_in': back is not None and any(k == 'booster' and 'spent-this-battle' in r
                                                          for k, r in after) and
        not any(k == 'boost' and 'source=booster' in r for k, r in after),
        'attack_unboosted_after': any(k == 'stat' and 'stat=atk' in r and 'boost=-/none' in r for k, r in after),
        'item_held_at_battle_end': any(k == 'end' and 'reason=battle-result' in r and 'item=2850' in r
                                       for f, k, r in rows),
    }
    return {'passed': all(checks.values()), **checks, 'leave_frame': leave, 'back_frame': back}


def check():
    out = {}
    for label, name in PLANS.items():
        plan = json.loads((HERE / name).read_bytes())
        _, env = R.check_plan(HERE / name)
        party, wz1 = R.ingredient(plan['w22_ingredient'])
        require(wz1 and party.startswith('lead2-'), f'{label}: mh-09 runs use a lead2-*+wz1 party')
        require(R.EXPECT.get(label) or label == BOOSTER, f'{label}: no verdict')
        out[label] = dict(env=sorted(env), party=plan['w22_ingredient'], save_sha256=R.digest(R.battle_save(party)))
    __import__('W20H_run').stage_files()                   # moves-03b pin
    table = R.item_table()
    import W22_build2
    W22_build2.static_rules(W22_build2.HOOK.read_text(encoding='utf-8'))
    demo = {'booster': [(10, 'active held species=978 x'), ], 'boost': [(10, 'species=978 stat=atk source=booster applied')],
            'stat': [(11, 'species=978 stat=atk boost=atk/booster wrote'), (40, 'species=978 stat=atk boost=-/none same')],
            'leave': [(20, 'fighter=1 species=978 hp=90')], 'bind': [(5, 'species=978 a'), (30, 'species=978 b')],
            'end': [(90, 'species=978 core=1 reason=battle-result item=2850 booster=spent-this-battle')]}
    demo['booster'] += [(20, 'species=978 core=1 used-up held'), (30, 'species=978 core=1 item=2850 spent-this-battle')]
    require(booster_verdict(demo)['passed'], 'verdict fixture: a correct log must pass')
    bad = dict(demo, boost=demo['boost'] + [(31, 'species=978 stat=atk source=booster applied')])
    require(not booster_verdict(bad)['passed'], 'verdict fixture: a reactivated Booster must fail')
    try:
        import MH_build as mh
        merged = any(m.key == 'w22' for m in mh.modules_for(HOST_JOB))
    except ValueError:
        merged = False
    print(json.dumps({'static_check': 'passed', 'item_table_sha256': R.digest(table),
                      'host': f'{HOST_DIR} ({"merged" if merged else "mh-09 not merged yet: W22_passives.md section 9"})',
                      'plans': out}, indent=1))
    return 0


def run_plan(path):
    import MH_module_run as run
    import MH_build as mh
    label, env = R.check_plan(path)
    if label != BOOSTER:
        return R.run_plan(path)         # HOST_JOB mh-09: W22_run.log_checks requires exit=serial rev=2
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    require('w22' in {m.key for m in mh.modules_for(HOST_JOB)}, 'mh-09 lacks the w22 module')
    require(run.host_pin() is not None, 'Build and smoke mh-09 first')
    runner = run.runner(env)
    runner['LAYERS']['w22_ingredient'] = 'W22_run'
    status = runner['main'](Path(path))
    if status:
        return status
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(rf'\[mh-gate\] {HOST_JOB} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == 1 for n in gate), f'MH gate reports other switches: {gate}')
    install = INSTALL.findall(log)
    require(install and install[0][0] == 'on' and install[0][4] == '1' and install[0][6] == 'serial',
            f'w22 rev-2 install line (w9t=1, exit=serial): {install}')
    events = {}
    for kind, frame, rest in R.LINE.findall(log):
        events.setdefault(kind, []).append((int(frame), rest))
    verdict = booster_verdict(events)
    summary = {'label': label, 'host': HOST_DIR, 'install': install[0], 'great_tusk': verdict,
               'iron_bundle_speed': R.has(events, 'boost', 'species=992', 'stat=spe', 'x3/2', 'applied'),
               'no_item_write': not R.has(events, 'booster', 'consumed'),
               'events': {k: [f'{f} {r}' for f, r in v[:12]] for k, v in events.items()}, 'visual_review': 'pending'}
    summary['log_passed'] = verdict['passed'] and summary['no_item_write']
    (run.QA / label / 'w22-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'events'}))
    return int(not summary['log_passed'])


if __name__ == '__main__':
    sys.modules['W22_run2'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if len(args) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run_plan(Path(args[0])))
