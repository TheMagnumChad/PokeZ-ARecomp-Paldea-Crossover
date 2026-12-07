"""KD lead run on the merged mh-29 host (mh-28 + kd-moves; MH29_merge.md) with the W20 moves-07 stage.
Route and save edit are W20H's a03 ones (W20H_run3o.py): a private copy of stock-wild-target-01, Ogerpon in party slot 2
(the seed's active partner), Wild Zone 1 fight overlay ("+wz1"). The Ogerpon knows the KD moves under test.

  KD_soak-a01.json   kd-soak-a01   LARECOMP_KD_MOVES=on, LARECOMP_W20H_MOVES=trace (its prelude lines log the attack
                                   type). Teal Ogerpon (Grass) with Soak, Ivy Cudgel (Grass), Baneful Bunker, Reflect Type.
Pass (log): "[kd] installed 1 mode=on hooks=6/6"; a Soak alias line (case 571, aliased); a "pending ... move=487"
line with state=5 and a "redirect move=487 ... change=10 ok=1" line (the foe became pure Water); a Baneful Bunker
"guard ... as-protect" line. Recorded, not required: Ivy Cudgel prelude lines after the Soak (Grass into Water is the
weakness check; the capture frames carry the "super effective" text for the visual review), contact/rider lines and the
Reflect Type lines. No crash.
usage: KD_run.py --check            static: stage, plan, label, save and module inputs; no game
       KD_run.py <plan.json>        lead slot, one plan per job
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import W20H_run as stage1  # noqa: E402  (stage_files, battle_save, mount, ingredient)

HOST_DIR, HOST_JOB = 'za-mh-29', 'mh-29'
STAGE = stage1.PRIVATE / 'w20/moves-07'
STAGE_MANIFEST = 'd4be2ef1dfa019973d0e0de65b5ce552806c76fb1c1350920975699684cd1272'
MOD = 'w20m7'
MOVES = (487, 904, 661, 513)     # Soak, Ivy Cudgel, Baneful Bunker, Reflect Type (button order of the a03 input)
PLANS = {'kd-soak-a01': 'KD_soak-a01.json'}
SWITCH = 'LARECOMP_KD_MOVES'
INSTALL = re.compile(r'^\[kd\] installed 1 mode=(\w+) hooks=(\d+)/6 ', re.M)
require = stage1.require


def use_stage():
    """In memory only: W20H_run's layer mounts moves-07 with the KD party and accepts only the KD labels."""
    stage1.STAGE, stage1.STAGE_MANIFEST, stage1.MOD = STAGE, STAGE_MANIFEST, MOD
    stage1.MOVES = MOVES
    stage1.PLANS = dict(PLANS)


use_stage()


def plan_env(plan):
    block = plan['kd_host']
    require(block['module'] == 'kd-moves' and block.get('log_prefix') == '[kd]', 'expected the kd-moves block')
    env = dict(block['env'])
    require(set(env) == {SWITCH, stage1.SWITCH} and env[SWITCH] in ('on', 'trace') and
            env[stage1.SWITCH] == 'trace', 'KD takes its switch plus W20H trace (the inner owner of both shared entries)')
    return env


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
    return label, plan_env(plan)


def check():
    report, rows = stage1.stage_files()
    require(report['kind'] == 'w20-moves-07' and 'avalon/data/personal_array.bin' in rows, 'moves-07 shape')
    require(set(MOVES) - {904} <= set(report['moves06']['new']), 'party moves are the KD moves')
    import W20_moves03_check as C
    require(not C.co_rule(STAGE)['violations'], 'moves-07 violates the CO override rule')
    import KD_build
    KD_build.static_rules(KD_build.HOOK.read_text(encoding='utf-8'))
    out = {}
    for label, name in PLANS.items():
        plan = json.loads((HERE / name).read_bytes())
        _, env = check_plan(HERE / name)
        save = stage1.battle_save(stage1.PARTIES[stage1.ingredient(plan['w20h_ingredient'])[0]])
        out[label] = dict(env=sorted(env), party=plan['w20h_ingredient'], moves=MOVES, save_sha256=stage1.digest(save))
    print(json.dumps({'static_check': 'passed', 'stage_manifest': STAGE_MANIFEST, 'files': len(rows),
                      'host': f'{HOST_DIR} (not merged yet: MH29_merge.md)', 'plans': out}, indent=1))
    return 0


def log_checks(label, env):
    import MH_module_run as run
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    kd = INSTALL.findall(log)
    lines = lambda pattern, n=6: re.findall(pattern, log, re.M)[:n]  # noqa: E731
    return dict(kd=kd[:1], alias=lines(r'^\[kd\] alias .*$'), pending=lines(r'^\[kd\] pending .*$'),
                redirect=lines(r'^\[kd\] redirect .*$'), guard=lines(r'^\[kd\] guard .*$'),
                contact=lines(r'^\[kd\] contact .*$'), reflect=lines(r'^\[kd\] reflect .*$'),
                claims=lines(r'^\[kd\] claim-missing .*$'), prelude=lines(r'^\[w20h\] prelude .*move=904.*$'))


def passed(s):
    return bool(s['kd'] and s['kd'][0] == ('on', '6') and not s['claims'] and
                any('move=487' in x and 'case=571 aliased' in x for x in s['alias']) and
                any('move=487' in x and 'state=5' in x for x in s['pending']) and
                any('move=487' in x and 'change=10 ok=1' in x for x in s['redirect']) and
                any('move=661' in x and 'as-protect' in x for x in s['guard']))


def run_plan(path):
    import MH_module_run as run
    label, env = check_plan(path)
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    require(run.host_pin() is not None, 'Build and smoke mh-29 first')
    runner = run.runner(env)
    runner['LAYERS']['w20h_ingredient'] = 'W20H_run'
    status = runner['main'](Path(path))
    if status:
        return status
    summary = {'label': label, 'host': HOST_DIR, **log_checks(label, env), 'visual_review': 'pending'}
    summary['log_passed'] = passed(summary)
    (run.QA / label / 'kd-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return int(not summary['log_passed'])


if __name__ == '__main__':
    sys.modules['KD_run'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if len(args) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run_plan(Path(args[0])))
