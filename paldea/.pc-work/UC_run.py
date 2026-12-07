"""UC: hidden visual specs that show every Ogerpon mask form + its Tera (Embody Aspect) form and Terapagos
Normal/Terastal/Stellar in battle on mh-39 (sealed W12 -03b + QB + UC Ogerpon textures). Frames are for human review.

  UC_og-<mask>-a01.json  uc-og-<mask>-a01   mask = teal 832-0, wellspring 832-1, hearthflame 832-2, cornerstone 832-3
                                            (Tera on at QA frame 6500 -> 832-4..7 on the same mask model)
  UC_terapagos-a01.json  uc-terapagos-a01   796-0 -> 796-1 Tera Shift -> 796-2 Teraform Zero
usage: UC_run.py --check   static, no game      UC_run.py <plan.json>   lead slot only (mh-39 built + smoked, -03b sealed)
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import W22_run as R
import QA_w22_run as Q

MASKS = {'teal': 0, 'wellspring': 1, 'hearthflame': 2, 'cornerstone': 3}
PLANS = {f'uc-og-{m}-a01': f'UC_og-{m}-a01.json' for m in MASKS}
PLANS['uc-terapagos-a01'] = 'UC_terapagos-a01.json'
for _m, _f in MASKS.items():
    if _m != 'hearthflame':
        R.PARTIES[_m] = [(832, _f, 0, 104, (904, 851, 909, 916), 'Ogerpon')]     # ability is cosmetic (no Z-A handler)
    R.PARTIES['lead2-' + _m] = [None, *R.PARTIES[_m]]
R.PLANS = dict(R.PLANS, **PLANS)
Q.PLANS = dict(Q.PLANS, **PLANS)
SOURCE = {k: 'QD_ogerpon-a01.json' for k in PLANS if 'og-' in k}
SOURCE['uc-terapagos-a01'] = 'QD_terapagos-a01.json'
QUEUED = re.compile(r'\[w22\] model queued species=(\d+) fighter=[0-9a-f]+ form=(\d+) why=(\S+)')


def verdict(label, events, lines, model):
    queued = [m.groups() for ln in model if (m := QUEUED.fullmatch(ln))]
    bad = any(re.match(r'\[w9t\] refresh \d+ drop reason=(?:timeout|stuck) ', ln) for ln in lines)
    if label == 'uc-terapagos-a01':
        ok = ('796', '1', 'tera-shift') in queued and ('796', '2', 'teraform-zero') in queued
    else:
        mask = MASKS[label[6:-4]]
        ok = R.has(events, 'form', 'species=832', f'to={mask + 4} why=embody-aspect model=ready applied') and \
            ('832', str(mask + 4), 'embody-aspect') in queued
    return dict(passed=ok and not bad, model_queued=queued, refresh_failure=bad)


def plan_checks():
    out = {}
    skip = ('label', 'w22_ingredient')
    for label, name in PLANS.items():
        plan = json.loads((HERE / name).read_bytes())
        src = json.loads((HERE / SOURCE[label]).read_bytes())
        R.require({k: v for k, v in plan.items() if k not in skip} == {k: v for k, v in src.items() if k not in skip},
                  f'{name}: differs from {SOURCE[label]}')
        party, wz1 = R.ingredient(plan['w22_ingredient'])
        R.require(wz1 and party in R.PARTIES and plan['label'] == label, f'{name}: party or label')
        out[label] = dict(party=plan['w22_ingredient'], save_sha256=R.digest(R.battle_save(party)))
    return out


def check():
    q = ['[w22] model queued species=796 fighter=a1 form=1 why=tera-shift',
         '[w22] model queued species=796 fighter=a1 form=2 why=teraform-zero']
    R.require(verdict('uc-terapagos-a01', {}, [], q)['passed'], 'fixture: terapagos queue must pass')
    ev = {'form': [(80, 'species=832 to=5 why=embody-aspect model=ready applied')]}
    one = ['[w22] model queued species=832 fighter=a2 form=5 why=embody-aspect']
    R.require(verdict('uc-og-wellspring-a01', ev, [], one)['passed'], 'fixture: wellspring must pass')
    R.require(not verdict('uc-og-teal-a01', ev, [], one)['passed'], 'fixture: wrong form must fail')
    mods = Path('D:/Games/Paldea/pc-agent-20261114/private/w12/mods')
    for p in ('w12-sv-pokemon-uc-og-textures-01', 'w12-sv-pokemon-qb-textures-01'):
        R.require((mods / p / 'overlay-manifest.json').is_file(), p)
    print(json.dumps({'static_check': 'passed', 'plans': plan_checks()}, indent=1))
    return 0


def run_plan(path):
    import MH_module_run as run
    from AV_regression import check_release
    import QD_w22_layer as qd
    label, env = R.check_plan(path)
    plan = json.loads(Path(path).read_bytes())
    run.HOST_DIR, run.HOST_JOB = 'za-mh-39', 'mh-39'
    receipt = run.host_pin()
    R.require(receipt is not None, 'Build and smoke mh-39 first')
    for lab in ('mh-smk-play-40', 'mh-smk-cont-40', 'qd-moves-03b-01'):
        check_release(lab)
    qd.check_host(receipt)
    env.update(R.sidecar(label, R.battle_save(R.ingredient(plan['w22_ingredient'])[0])))
    runner = run.runner(env)
    runner['LAYERS']['w22_ingredient'] = 'UC_w22_layer'
    status = runner['main'](Path(path))
    if status:
        return status
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    events = {}
    for kind, frame, rest in R.LINE.findall(log):
        events.setdefault(kind, []).append((int(frame), rest))
    lines = re.findall(r'^\[w9t\] refresh \d+ .*$', log, re.M)
    model = re.findall(r'^\[w22\] model .*$', log, re.M)
    result = verdict(label, events, lines, model)
    summary = dict(label=label, **result, visual_review='pending')
    (run.QA / label / 'uc-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return int(not result['passed'])


if __name__ == '__main__':
    sys.modules['UC_run'] = sys.modules[__name__]
    a = sys.argv[1:]
    if a == ['--check']:
        raise SystemExit(check())
    if len(a) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run_plan(Path(a[0])))
