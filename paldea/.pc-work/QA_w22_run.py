"""QA: native specs for the user-scoped Tera passives (Terapagos, Ogerpon) on the current merged host.

W22 rev 3 (W22_passives3.c, already in every merged host mh-10..) implements both: Terapagos Tera Shift (form 0->1 on
entry, HP rescale), Tera Shell (x0.5 at full HP) and Teraform Zero (Stellar form 2 + field clear on Tera); Ogerpon
Embody Aspect (Tera form mask+4, mask stat x3/2 when it Terastallizes, Tera type = mask type). So QA adds no module and
takes no MH label (QA_w22_tera.md). This runner re-points W22's a02 plans at the host below under fresh labels
(plan, party, route and input unchanged; --check enforces equality except the label).

  QA_terapagos-a01.json  qa-terapagos-a01  W22 on + W9T tera (QA frame 6500) + W20H on; Terapagos in slot 2.
  QA_ogerpon-a01.json    qa-ogerpon-a01    same with Hearthflame Ogerpon; W9T Tera type Water is overridden to Fire.
  QD_terapagos-a01.json  qd-terapagos-a01  W22 queues forms 1 and 2; W9T completes both.
  QD_ogerpon-c01.json    qd-ogerpon-c01    W12 -02 control: form 6 stays held, with no model refresh request for it.
Booster Energy is never consumed (JQ specs cover it); Sand Force (Mega Flygon) stays data-only.

usage: QA_w22_run.py --check        static, no game
       QA_w22_run.py <plan.json>    lead slot only (host built and smoked first)
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W22_run as R  # noqa: E402
import W22_run2 as R2  # noqa: E402   (imported for its install regex)

HOST_DIR, HOST_JOB = 'za-mh-35', 'mh-35'      # rebase: change both (any host with W22_passives3.c, w9t and w20h)
PLANS = {'qa-terapagos-a01': 'QA_terapagos-a01.json', 'qa-ogerpon-a01': 'QA_ogerpon-a01.json',
         'qd-terapagos-a01': 'QD_terapagos-a01.json', 'qd-ogerpon-c01': 'QD_ogerpon-c01.json',
         'qd-ogerpon-a01': 'QD_ogerpon-a01.json'}
OLD = {'qa-terapagos-a01': 'w22-terapagos-a02', 'qa-ogerpon-a01': 'w22-ogerpon-a02',
       'qd-terapagos-a01': 'w22-terapagos-a02', 'qd-ogerpon-c01': 'w22-ogerpon-a02',
       'qd-ogerpon-a01': 'w22-ogerpon-a02'}
SOURCE = {label: f'W22_{old[4:]}.json' for label, old in OLD.items()}
R.PLANS = dict(PLANS)
R.HOST_DIR, R.HOST_JOB = HOST_DIR, HOST_JOB
R2.PLANS, R2.HOST_DIR, R2.HOST_JOB = dict(PLANS), HOST_DIR, HOST_JOB
require = R.require
REV3 = re.compile(r'^\[w22\] rev3 model_refresh=(\d)$', re.M)
MODEL_QUEUED = re.compile(r'\[w22\] model queued species=(\d+) fighter=[0-9a-f]+ form=(\d+) why=(\S+)')
REFRESH_OK = re.compile(r'\[w9t\] refresh \d+ (?:done|drop reason=already) form=(\d+) (?:frames|state)=\d+ why=(\S+)')
REFRESH_FAILURE = re.compile(r'\[w9t\] refresh \d+ drop reason=(?:timeout|stuck) ')
has = R.has


def model_verdict(label, events, w9t_lines, model_lines):
    queued = [match.groups() for line in model_lines if (match := MODEL_QUEUED.fullmatch(line))]
    if label == 'qd-ogerpon-c01':
        held = has(events, 'form', 'species=832', 'to=6 why=embody-aspect model=held-no-model applied')
        requested = any(line.startswith('[w9t] refresh ') and 'form=6' in line.split()
                        and line.endswith(' why=embody-aspect') for line in w9t_lines)
        return held and not requested and all(row[:2] != ('832', '6') for row in queued)

    completed = [match.groups() for line in w9t_lines if (match := REFRESH_OK.fullmatch(line))]
    if any(REFRESH_FAILURE.match(line) for line in w9t_lines):
        return False
    if label == 'qd-ogerpon-a01':
        return (has(events, 'form', 'species=832', 'to=6 why=embody-aspect model=ready applied')
                and has(events, 'stat', 'species=832', 'stat=atk', 'boost=atk/embody wrote')
                and ('832', '6', 'embody-aspect') in queued and ('6', 'embody-aspect') in completed)

    shift, zero = ('1', 'tera-shift'), ('2', 'teraform-zero')
    first, second = ('796', *shift), ('796', *zero)
    return (first in queued and second in queued and queued.index(first) < queued.index(second)
            and shift in completed and zero in completed and completed.index(shift) < completed.index(zero))


def verdict(label, events, w9t_lines, model_lines=()):
    """Check the passives and, for the QD plans, the W22/W9T model refresh."""
    ok = bool(R.EXPECT[OLD[label]](events))
    w9t_ok = any(line.startswith('[w9t] tera ') and all(n in line for n in R.W9T_EXPECT[OLD[label]])
                 for line in w9t_lines)
    if OLD[label] == 'w22-terapagos-a02':  # Tera Shift on entry precedes Teraform Zero; HP rescaled
        shift = [f for f, r in events.get('form', ()) if 'tera-shift' in r]
        zero = [f for f, r in events.get('form', ()) if 'teraform-zero' in r]
        extra = has(events, 'hp', 'species=796', 'wrote') and bool(shift) and bool(zero) and min(shift) < min(zero)
    else:                                 # the mask stat boost is Embody Aspect's, never a Booster source
        extra = not has(events, 'boost', 'species=832', 'source=booster')
    result = dict(passed=ok and w9t_ok and extra, w22=ok, w9t_lock=w9t_ok, extra=extra)
    if label.startswith('qd-'):
        result['model_refresh'] = model_verdict(label, events, w9t_lines, model_lines)
        result['passed'] &= result['model_refresh']
    return result


def fixtures():
    tera = {'form': [(10, 'species=796 to=1 why=tera-shift model=ready applied'),
                     (90, 'species=796 to=2 why=teraform-zero model=ready applied')],
            'hp': [(11, 'species=796 wrote')], 'shell': [(50, 'species=796 wrote x1/2')],
            'tera': [(88, 'species=796 fighter=1 on type=99')]}
    tera_lock = ['[w9t] tera 88 on type=Stellar source=lock']
    require(verdict('qa-terapagos-a01', tera, tera_lock)['passed'], 'fixture: a correct Terapagos log must pass')
    require(not verdict('qa-terapagos-a01', dict(tera, form=tera['form'][1:]), tera_lock)['passed'],
            'fixture: no Tera Shift must fail')
    require(not verdict('qa-terapagos-a01', tera, ['[w9t] tera 88 on type=Normal source=qa'])['passed'],
            'fixture: a Tera type that is not the lock must fail')
    oger = {'tera': [(80, 'species=832 fighter=1 on type=9')],
            'form': [(80, 'species=832 to=6 why=embody-aspect model=held-no-model applied')],
            'boost': [(80, 'species=832 stat=atk x3/2 source=embody applied')],
            'stat': [(81, 'species=832 stat=atk boost=atk/embody wrote')]}
    w9t = ['[w9t] tera 80 on type=Honoo source=lock']
    require(verdict('qa-ogerpon-a01', oger, w9t)['passed'], 'fixture: a correct Ogerpon log must pass')
    require(not verdict('qa-ogerpon-a01', dict(oger, boost=[]), w9t)['passed'], 'fixture: no Embody boost must fail')
    bad = oger['boost'] + [(70, 'species=832 stat=atk source=booster applied')]
    require(not verdict('qa-ogerpon-a01', dict(oger, boost=bad), w9t)['passed'],
            'fixture: a Booster boost on Ogerpon must fail')
    queued = ['[w22] model queued species=796 fighter=a1 form=1 why=tera-shift',
              '[w22] model queued species=796 fighter=a1 form=2 why=teraform-zero']
    refresh = tera_lock + ['[w9t] refresh 12 drop reason=already form=1 state=1 why=tera-shift',
                           '[w9t] refresh 94 done form=2 frames=4 why=teraform-zero']
    qd_tera, qd_oger = 'qd-terapagos-a01', 'qd-ogerpon-c01'
    require(verdict(qd_tera, tera, refresh, queued)['passed'], 'fixture: both ordered refreshes must pass')
    require(not verdict(qd_tera, tera, refresh, queued[::-1])['passed'], 'fixture: reversed requests must fail')
    require(not verdict(qd_tera, tera, refresh[:-1], queued)['passed'], 'fixture: missing completion must fail')
    for reason in ('timeout', 'stuck'):
        failed = refresh + [f'[w9t] refresh 93 drop reason={reason} form=2 state=1 why=teraform-zero']
        require(not verdict(qd_tera, tera, failed, queued)['passed'], f'fixture: {reason} must fail')
    require(verdict(qd_oger, oger, w9t)['passed'], 'fixture: the held Ogerpon form must pass the control')
    oger_queue = ['[w22] model queued species=832 fighter=a2 form=6 why=embody-aspect']
    require(not verdict(qd_oger, oger, w9t, oger_queue)['passed'], 'fixture: an Ogerpon model queue must fail')
    ready = dict(oger, form=[(80, oger['form'][0][1].replace('held-no-model', 'ready'))])
    require(not verdict(qd_oger, ready, w9t)['passed'], 'fixture: a ready Ogerpon model must fail the control')
    positive = 'qd-ogerpon-a01'
    for finish in ('done form=6 frames=4', 'drop reason=already form=6 state=1'):
        shown = w9t + [f'[w9t] refresh 94 {finish} why=embody-aspect']
        require(verdict(positive, ready, shown, oger_queue)['passed'], f'fixture: Ogerpon {finish} must pass')
    require(not verdict(positive, oger, shown, oger_queue)['passed'], 'fixture: held Ogerpon must fail')
    require(not verdict(positive, ready, w9t, oger_queue)['passed'], 'fixture: missing refresh must fail')
    require(not verdict(positive, ready, shown, [])['passed'], 'fixture: missing model queue must fail')
    stuck = shown + ['[w9t] refresh 96 drop reason=stuck form=6 state=1 why=embody-aspect']
    require(not verdict(positive, ready, stuck, oger_queue)['passed'], 'fixture: a stuck Ogerpon refresh must fail')
    require(not verdict(positive, dict(ready, stat=[]), shown, oger_queue)['passed'],
            'fixture: missing Embody Attack write must fail')
    return 21


def plan_checks():
    out = {}
    for label, name in PLANS.items():
        plan, source = json.loads((HERE / name).read_bytes()), json.loads((HERE / SOURCE[label]).read_bytes())
        require(dict(source, label=label) == plan, f'{name} must equal {SOURCE[label]} with only the label changed')
        _, env = R.check_plan(HERE / name)
        party, wz1 = R.ingredient(plan['w22_ingredient'])
        require(wz1 and env.get(R.SWITCH) == 'on' and env.get(R.W9T_SWITCH) == 'tera' and
                env.get(R.W20H_SWITCH) == 'on', f'{label}: W22 on + W9T tera + W20H on')
        out[label] = dict(env=sorted(env), party=plan['w22_ingredient'], save_sha256=R.digest(R.battle_save(party)))
    return out


def check():
    import subprocess
    test = subprocess.run([sys.executable, '-B', str(HERE / 'MH_chain_selftest.py'), 'W22_build3'], cwd=HERE,
                          capture_output=True, text=True)
    require(test.returncode == 0, f'W22_build3 chain self-test failed: {test.stderr.strip()[-400:]}')
    __import__('W20H_run').stage_files()
    try:
        import MH_build as mh
        mods = {m.key: m for m in mh.modules_for(HOST_JOB)}
        host = 'ok' if 'W22_passives3.c' in mods['w22'].sources and 'w9t' in mods and 'w20h' in mods else 'missing'
    except (ValueError, KeyError) as e:
        host = f'modules_for failed: {e}'
    require(host == 'ok', f'{HOST_JOB}: w22 rev 3 + w9t + w20h {host}')
    print(json.dumps({'static_check': 'passed', 'fixtures': fixtures(), 'host': f'{HOST_DIR} ({host})',
                      'plans': plan_checks()}, indent=1))
    return 0


def run_plan(path):
    import MH_module_run as run
    import MH_build as mh
    label, env = R.check_plan(path)
    plan = json.loads(Path(path).read_bytes())
    positive = label == 'qd-ogerpon-a01'
    host_job = 'mh-39' if positive else HOST_JOB
    host_dir = f'za-{host_job}' if positive else HOST_DIR
    run.HOST_DIR, run.HOST_JOB = host_dir, host_job
    mods = {m.key: m for m in mh.modules_for(host_job)}
    require('W22_passives3.c' in mods['w22'].sources and 'w9t' in mods and 'w20h' in mods,
            f'{host_job} lacks W22 rev 3 / w9t / w20h')
    receipt = run.host_pin()
    require(receipt is not None, f'Build and smoke {host_job} first')
    if positive:
        from AV_regression import check_release
        import QD_w22_layer as layer
        check_release('mh-smk-play-40')
        check_release('mh-smk-cont-40')
        check_release('qd-moves-03b-01')
        layer.check_host(receipt)
    env.update(R.sidecar(label, R.battle_save(R.ingredient(plan['w22_ingredient'])[0])))
    runner = run.runner(env)
    runner['LAYERS']['w22_ingredient'] = 'QD_w22_layer' if positive else 'W22_run'
    status = runner['main'](Path(path))
    if status:
        return status
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    switches = [k for k in (R.SWITCH, R.W9T_SWITCH, R.W20H_SWITCH) if k in env]
    gate = re.findall(rf'\[mh-gate\] {host_job} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == len(switches) for n in gate), f'MH gate reports other switches: {gate}')
    others = sorted({m.group(0) for key, pattern in run.INSTALL_LINES.items() if key not in ('w9t', 'w20h', 'w22')
                     for m in re.finditer(pattern + r'(?![ \t]+0\b)', log)})
    require(not others, f'another merged module ran: {others}')
    install, rev3 = R2.INSTALL.findall(log), REV3.findall(log)
    require(install and install[0][0] == 'on' and install[0][4] == '1' and install[0][6] == 'serial' and rev3,
            f'w22 rev-3 install lines (w9t=1, exit=serial, rev3): {install} {rev3}')
    if label.startswith('qd-'):
        require(rev3[0] == '1', f'{label}: W22 installed without W9T model refresh')
    events = {}
    for kind, frame, rest in R.LINE.findall(log):
        events.setdefault(kind, []).append((int(frame), rest))
    w9t = re.findall(r'^\[w9t\] tera \d+ on .*$', log, re.M)[:2]
    refresh = re.findall(r'^\[w9t\] refresh \d+ .*$', log, re.M)
    model = re.findall(r'^\[w22\] model .*$', log, re.M)
    result = verdict(label, events, w9t + refresh, model)
    summary = {'label': label, 'host': host_dir, 'install': install[0], 'rev3_model_refresh': rev3[0], **result,
               'w9t': w9t, 'refresh': refresh, 'model': model,
               'events': {k: [f'{f} {r}' for f, r in v[:12]] for k, v in events.items()},
               'visual_review': 'pending', 'log_passed': result['passed']}
    (run.QA / label / 'qa-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'events'}))
    return int(not summary['log_passed'])


if __name__ == '__main__':
    sys.modules['QA_w22_run'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if len(args) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run_plan(Path(args[0])))
