"""W20H stage-3 lead run on the merged mh-09 host (mh-08 + W22 rev 2 + W20H stage 3; MH_merge.md "mh-09").

It reuses W22_run's layer (W12 -02 + a moves stage + the private seed copy + party edit), pointed in memory at the
moves-03c stage (W20_moves03c.py: Sunny Day and the other field moves enabled) and at this plan, as W22_run2 does.

  W20H_sun-a01.json   w20h-sun-a01   W20H on + W22 on (rev 2). Great Tusk (Protosynthesis, no held item; party slot
    2, the seed's active partner) uses Sunny Day (X, move 1), then Fire Fang (A, move 2) inside the 20 s sun, then again
    after it, in the Wild Zone 1 fight (ingredient sun-tusk+wz1: W9's paldea-wz1-fight-qa overlay, after the f4000 dawn).
    Pass (log): w20h install stage=3 hooks=6 field=1 serial=1; "field ... set weather=sun move=241"; a Fire Fang
    "damage ... move=424 type=9 ... weather=sun ... rules=0x1 rate=1.5 ... wrote"; W22 "boost ... species=978 ...
    source=sun applied" (Protosynthesis from the sun, not a Booster); "sky ... drive ... queue=9 ... wrote" (the Z-A
    weather owner is asked for ClearSunny); and an "end weather=sun" line. Captures: the sky (visual review).

usage: W20H_run3.py --check          static: plan, label, save, moves-03c pin; no game
       W20H_run3.py <plan.json>      lead slot
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W20H_run as moves_layer  # noqa: E402
import W22_run as R  # noqa: E402

HOST_DIR, HOST_JOB = 'za-mh-09', 'mh-09'
STAGE = R.PRIVATE / 'w20/moves-03c'
STAGE_MANIFEST = '9b3f7975a9e4e874bbebc85c788f45decddeeed8d6778b6be4c2576e991e0a4f'
PLANS = {'w20h-sun-a01': 'W20H_sun-a01.json'}
PARTY = 'sun-tusk'
SUNNY_DAY, FIRE_FANG, TUSK = 241, 424, 978
require = R.require


def use_stage3():
    """In memory only: W22_run's layer mounts moves-03c and accepts this plan's label and party."""
    moves_layer.STAGE, moves_layer.STAGE_MANIFEST, moves_layer.MOD = STAGE, STAGE_MANIFEST, 'w20m3c'
    R.PLANS = dict(PLANS)
    R.HOST_DIR, R.HOST_JOB = HOST_DIR, HOST_JOB
    # Slot 2 (index 1) is the seed's active partner (W22_run.py, mh-08 a01 result); slot 1 keeps its stock Pokemon.
    R.PARTIES[PARTY] = [None, (TUSK, 0, 0, 281, (SUNNY_DAY, FIRE_FANG, 89, 370), 'Great Tusk')]   # no Booster Energy


use_stage3()
INSTALL = re.compile(r'^\[w20h\] installed 1 mode=(\w+) hooks=(\d+) aliases=(\d+) w9t=(\d) w22=(\d) field=(\d) '
                     r'serial=(\d) stage=3$', re.M)
LINE = re.compile(r'^\[(w20h|w22)\] (\w[\w-]*) (\d+) (.*)$', re.M)


def verdict(lines):
    """lines: [(module, kind, frame, rest)] in log order."""
    w20h = [(k, f, r) for m, k, f, r in lines if m == 'w20h']
    sun = next((f for k, f, r in w20h if k == 'field' and r.startswith(f'set weather=sun move={SUNNY_DAY} ')), None)
    hits = [(f, r) for k, f, r in w20h if k == 'damage' and f'move={FIRE_FANG} type=9 ' in r]
    checks = {
        'sun_set_by_sunny_day': sun is not None,
        'fire_x1_5_in_sun': any(sun is not None and f >= sun and 'weather=sun' in r and 'rules=0x1 ' in r and
                                'rate=1.5 ' in r and r.endswith('wrote') for f, r in hits),
        'protosynthesis_from_sun': any(m == 'w22' and k == 'boost' and f'species={TUSK} ' in r and 'source=sun' in r
                                       and r.endswith('applied') for m, k, f, r in lines),
        'sky_driven': any(k == 'sky' and r.startswith('drive ') and 'queue=9 ' in r and r.endswith('wrote')
                          for k, f, r in w20h),
        'sun_ended': any(k == 'field' and r.startswith('end weather=sun') for k, f, r in w20h),
    }
    return {'passed': all(checks.values()), **checks, 'sun_frame': sun, 'fire_hits': [f'{f} {r}' for f, r in hits[:4]]}


def check():
    out = {}
    for label, name in PLANS.items():
        plan = json.loads((HERE / name).read_bytes())
        _, env = R.check_plan(HERE / name)
        require(R.ingredient(plan['w22_ingredient']) == (PARTY, True) and env.get(R.W20H_SWITCH) == 'on'
                and env[R.SWITCH] == 'on', 'plan: W22 on with the W20H companion on, party sun-tusk on the wz1 route')
        out[label] = dict(env=sorted(env), party=PARTY, save_sha256=R.digest(R.battle_save(PARTY)))
    report, rows = moves_layer.stage_files()
    decisions = json.loads((STAGE / 'W20_ledger.json').read_bytes())['decisions']
    require(decisions[str(SUNNY_DAY)]['status'] == 'adapted' and report['kind'] == 'w20-moves-03c', 'moves-03c')
    import W20_moves03_check as C
    require(not C.co_rule(STAGE)['violations'], 'moves-03c violates the CO override rule')
    import W20H_build3
    W20H_build3.static_rules(W20H_build3.HOOK.read_text(encoding='utf-8'))
    good = [('w20h', 'field', 3500, 'set weather=sun move=241 lr=8574e8 user=1 target=1 until=4700 serial=0 was=-'),
            ('w20h', 'sky', 3501, 'drive id=0 pending=-1 queue=9 base=0 wrote'),
            ('w22', 'boost', 3760, 'species=978 fighter=1 stat=atk x13/10 source=sun applied'),
            ('w20h', 'damage', 3770, 'move=424 type=9 class=1 weather=sun terrain=- atk=4/1/18 def=0/0/18 rules=0x1 '
                                     'rate=1.5 phase94=1->1.5 wrote'),
            ('w20h', 'field', 4700, 'end weather=sun reason=timeout')]
    require(verdict(good)['passed'], 'verdict fixture: a correct log must pass')
    require(not verdict([x for x in good if x[1] != 'boost'])['passed'], 'verdict fixture: no sun boost must fail')
    require(not verdict([x if x[1] != 'damage' else (*x[:3], x[3].replace('wrote', 'would-write')) for x in good])[
        'passed'], 'verdict fixture: trace-only damage must fail')
    try:
        import MH_build as mh
        merged = any(m.key == 'w20h' and 'W20H_moves3.c' in m.sources for m in mh.modules_for(HOST_JOB))
    except (ValueError, KeyError):
        merged = False
    print(json.dumps({'static_check': 'passed', 'stage_manifest': STAGE_MANIFEST, 'files': len(rows),
                      'host': f'{HOST_DIR} ({"merged" if merged else "mh-09 not merged yet: MH_merge.md mh-09"})',
                      'plans': out}, indent=1))
    return 0


def run_plan(path):
    import MH_module_run as run
    import MH_build as mh
    label, env = R.check_plan(path)
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    require(any(m.key == 'w20h' and 'W20H_moves3.c' in m.sources for m in mh.modules_for(HOST_JOB)) and
            any(m.key == 'w22' and 'W22_passives2.c' in m.sources for m in mh.modules_for(HOST_JOB)),
            'mh-09 lacks W20H stage 3 or W22 rev 2')
    require(run.host_pin() is not None, 'Build and smoke mh-09 first')
    runner = run.runner(env)
    runner['LAYERS']['w22_ingredient'] = 'W22_run'
    status = runner['main'](Path(path))
    if status:
        return status
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(rf'\[mh-gate\] {HOST_JOB} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == 2 for n in gate), f'MH gate reports other switches: {gate}')
    install = INSTALL.findall(log)
    require(install and install[0][0] == 'on' and install[0][1] == '6' and install[0][4:7] == ('1', '1', '1'),
            f'w20h stage-3 install line (hooks=6 w22=1 field=1 serial=1): {install}')
    lines = [(m, k, int(f), r) for m, k, f, r in LINE.findall(log)]
    result = verdict(lines)
    summary = {'label': label, 'host': HOST_DIR, 'install': install[0], 'sun': result,
               'w20h_lines': [f'{k} {f} {r}' for m, k, f, r in lines if m == 'w20h'][:40],
               'w22_boost': [f'{f} {r}' for m, k, f, r in lines if m == 'w22' and k == 'boost'][:8],
               'visual_review': 'pending: sky at the captures after Sunny Day (ClearSunny) and after the end'}
    summary['log_passed'] = result['passed']
    (run.QA / label / 'w20h-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'w20h_lines'}))
    return int(not summary['log_passed'])


if __name__ == '__main__':
    sys.modules['W20H_run3'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if len(args) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run_plan(Path(args[0])))
