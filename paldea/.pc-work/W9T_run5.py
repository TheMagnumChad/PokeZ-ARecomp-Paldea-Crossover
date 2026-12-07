"""W9T stage 5 + W22 rev 3 lead runs on the merged mh-10 host (W9T_tera.md, "Stage 5").

It reuses W22_run's stage, party edit, layer (W12 -02, moves-03b, the W19 item table, private seed copy), W9T sidecar
and the "lead2-*+wz1" Wild Zone 1 fight route (subject in party slot 2, the seed's active partner), pointing W22_run's
plans and host at the mh-10 labels in memory, as W22_run2 does for mh-09. No W22_run/MH file is edited.

  W9T_w9t5-terapagos-a01.json  w9t5-terapagos-a01  Terapagos (796) in slot 2. W22 on, W20H on, W9T tera (QA type
    Normal; W22's lock gives Stellar) from f6500. Pass: W22 "form ... to=1 tera-shift model=ready applied" and
    "model queued ... form=1"; W9T "refresh ... done form=1" or "refresh ... drop reason=already" (the send-out
    already loaded the Terastal model through W22's form getter); then "tera ... on ... type=Stellar source=lock",
    W22 "form ... to=2 teraform-zero" and "model queued ... form=2", W9T "refresh ... written ... form=2" and
    "refresh ... done form=2". Visual: Normal/Terastal model at entry, Stellar model a few frames after the Tera
    (the stock 3.0 countdown), no Mega cut-in.
  W9T_w9t5-ogerpon-a01.json    w9t5-ogerpon-a01    Hearthflame Ogerpon, Tera (lock: Fire) from f6500. Ogerpon's Tera
    forms 832-4..7 have no mounted rows yet (W22_forms.json), so W22 logs "to=6 embody-aspect model=held-no-model"
    and must queue nothing: pass = Tera on (type=Honoo source=lock), Embody Attack boost wrote, no "[w9t] refresh
    ... written", no "[w22] model" line. This is the control that stage 5 never asks for an unmounted form. The
    crown/crystal visual is not implemented (install line visual=0).
  W9T_w9t5-palafin-a01.json    w9t5-palafin-a01    Palafin, out at f6720 (R, ZR) and back (L, ZR). Zero to Hero
    sets logical form 1; 934-1 has no model (W22_forms.json), so the effective form stays 0: pass = "form ... to=1
    zero-to-hero ... held-no-model", the Hero stat line, no refresh written. With the Hero model ported (W12 -03)
    the same plan expects "model queued ... form=1 why=entry" on the resend and "refresh ... done|already".

usage: W9T_run5.py --check         static: plans, labels, saves, stages, verdict fixtures; no game
       W9T_run5.py <plan.json>     lead slot, after mh-10 is built and smoked
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W22_run as R  # noqa: E402

HOST_DIR, HOST_JOB = 'za-mh-10', 'mh-10'
PLANS = {'w9t5-terapagos-a01': 'W9T_w9t5-terapagos-a01.json', 'w9t5-ogerpon-a01': 'W9T_w9t5-ogerpon-a01.json',
         'w9t5-palafin-a01': 'W9T_w9t5-palafin-a01.json'}
R.PLANS = PLANS
R.HOST_DIR, R.HOST_JOB = HOST_DIR, HOST_JOB
require = R.require
W22_INSTALL = re.compile(r'^\[w22\] installed 1 mode=(\w+) hooks=6 passives=(\d+) forms_ready=(\d+) booster=(\d+) '
                         r'w9t=(\d) tera_lock=(\d) exit=(\w+) rev=2$', re.M)
W9T_INSTALL = re.compile(r'^\[w9t\] installed 1 mode=(\w+) file=(\w+) .* stage=5 hooks=(\d+)$', re.M)
W9T_LINE = re.compile(r'^\[w9t\] (\w+) (\d+) (.*)$', re.M)


def has(rows, *needles):
    return any(all(n in rest for n in needles) for _, rest in rows)


def first(rows, *needles):
    return next((f for f, rest in rows if all(n in rest for n in needles)), None)


def verdict(label, w22, w9t):
    """w22/w9t: kind -> [(frame, rest)]. Returns the per-check dict with 'passed'."""
    refresh = w9t.get('refresh', [])
    model = w22.get('model', [])
    if label == 'w9t5-terapagos-a01':
        tera = first(w9t.get('tera', []), 'on', 'type=Stellar', 'source=lock')
        entry_ok = has(refresh, 'done form=1') or has(refresh, 'drop reason=already form=1')
        stellar_written = first(refresh, 'written', 'form=2')
        checks = {
            'tera_shift': R.has(w22, 'form', 'species=796', 'to=1', 'tera-shift', 'model=ready', 'applied'),
            'entry_queued': has(model, 'queued', 'species=796', 'form=1'),
            'entry_model': entry_ok,
            'tera_stellar_lock': tera is not None,
            'teraform_zero': R.has(w22, 'form', 'species=796', 'to=2', 'teraform-zero', 'model=ready'),
            'stellar_queued': has(model, 'queued', 'species=796', 'form=2'),
            'stellar_written_after_tera': stellar_written is not None and tera is not None and stellar_written >= tera,
            'stellar_done': has(refresh, 'done form=2'),
            'no_stuck': not has(refresh, 'reason=stuck') and not has(refresh, 'reason=timeout'),
        }
    elif label == 'w9t5-ogerpon-a01':
        checks = {
            'tera_fire_lock': has(w9t.get('tera', []), 'on', 'type=Honoo', 'source=lock'),
            'embody_held': R.has(w22, 'form', 'species=832', 'to=6', 'embody-aspect', 'held-no-model'),
            'embody_attack': R.has(w22, 'boost', 'stat=atk', 'x3/2', 'source=embody', 'applied'),
            'nothing_queued': not model and not has(refresh, 'written'),
        }
    else:
        checks = {
            'left_field': R.has(w22, 'leave', 'species=934'),
            'hero_logical': R.has(w22, 'form', 'species=934', 'to=1', 'zero-to-hero'),
            'hero_stats': R.has(w22, 'stat', 'species=934', 'logical=1', 'stat=atk', 'wrote'),
            'no_unmounted_request': not has(refresh, 'written') or R.has(w22, 'form', 'species=934', 'model=ready'),
        }
    return {'passed': all(checks.values()), **checks}


def events_of(pattern, log):
    out = {}
    for kind, frame, rest in pattern.findall(log):
        out.setdefault(kind, []).append((int(frame), rest))
    return out


def log_checks(label, env):
    import MH_module_run as run
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    switches = [k for k in (R.SWITCH, R.W9T_SWITCH, R.W20H_SWITCH) if k in env]
    gate = re.findall(rf'\[mh-gate\] {HOST_JOB} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == len(switches) for n in gate), f'MH gate reports other switches: {gate}')
    others = sorted({m.group(0) for key, pattern in run.INSTALL_LINES.items() if key not in ('w9t', 'w20h', 'w22')
                     for m in re.finditer(pattern + r'(?![ \t]+0\b)', log)})
    require(not others, f'another merged module ran: {others}')
    w22 = W22_INSTALL.findall(log)
    require(w22 and w22[0][0] == 'on' and w22[0][4] == '1' and w22[0][5] == '1' and w22[0][6] == 'serial',
            f'w22 rev-2 install line (on, w9t=1, tera_lock=1, exit=serial): {w22}')
    require(re.search(r'^\[w22\] rev3 model_refresh=1$', log, re.M), 'W22 rev 3 compiled its stub (refresh order)')
    w9t = W9T_INSTALL.findall(log)
    require(w9t and w9t[0][0] == 'tera' and w9t[0][2] == '15', f'w9t stage-5 install line (tera, hooks=15): {w9t}')
    require(re.search(r'^\[w9t\] stage5 refresh=1 update=12ee60 submit=3aaf00 gate=\d+ visual=0$', log, re.M),
            'W9T stage-5 refresh line')
    return log, events_of(R.LINE, log), events_of(W9T_LINE, log)


def check():
    out = {}
    for label, name in PLANS.items():
        plan = json.loads((HERE / name).read_bytes())
        _, env = R.check_plan(HERE / name)
        party, wz1 = R.ingredient(plan['w22_ingredient'])
        require(wz1 and party.startswith('lead2-'), f'{label}: mh-10 runs use a lead2-*+wz1 party')
        require(plan['stop_frame'] <= 16200 and len(plan['capture_frames']) <= 18, f'{label}: stop/captures')
        out[label] = dict(env=sorted(env), party=plan['w22_ingredient'], save_sha256=R.digest(R.battle_save(party)))
    __import__('W20H_run').stage_files()                   # moves-03b pin
    R.item_table()
    import W9T_build5
    import W22_build3
    W9T_build5.static_rules(W9T_build5.HOOK.read_text(encoding='utf-8'))
    W22_build3.static_rules(W22_build3.HOOK.read_text(encoding='utf-8'))
    # verdict fixtures: a correct Terapagos log passes; a refresh that never finishes fails; Ogerpon must queue nothing
    w22 = {'form': [(5700, 'species=796 stored=0 from=0 to=1 why=tera-shift model=ready applied'),
                    (6520, 'species=796 stored=0 from=1 to=2 why=teraform-zero model=ready applied')],
           'model': [(5700, 'queued species=796 fighter=1 form=1 why=tera-shift'),
                     (6520, 'queued species=796 fighter=1 form=2 why=teraform-zero')]}
    w9t = {'refresh': [(5700, 'queued fighter=1 form=1 why=tera-shift'), (5701, 'drop reason=already form=1 state=1 why=x'),
                       (6521, 'written obj=1 comp=2 match=actor form=2 shown=1 why=teraform-zero'),
                       (6720, 'done form=2 frames=199 why=teraform-zero')],
           'tera': [(6500, 'on actor=1 fighter=2 battle=3 activation=1 type=Stellar source=lock crown=99')]}
    require(verdict('w9t5-terapagos-a01', w22, w9t)['passed'], 'verdict fixture: a correct log must pass')
    stuck = dict(w9t, refresh=w9t['refresh'][:3] + [(9000, 'drop reason=stuck form=2 state=2 why=x')])
    require(not verdict('w9t5-terapagos-a01', w22, stuck)['passed'], 'verdict fixture: a stuck refresh must fail')
    oger = {'form': [(6520, 'species=832 stored=2 from=2 to=6 why=embody-aspect model=held-no-model applied')],
            'boost': [(6520, 'species=832 fighter=1 stat=atk x3/2 source=embody applied')],
            'model': [(6520, 'queued species=832 fighter=1 form=6 why=embody-aspect')]}
    require(not verdict('w9t5-ogerpon-a01', oger, {'tera': [(6500, 'on type=Honoo source=lock')]})['passed'],
            'verdict fixture: an Ogerpon request for an unmounted form must fail')
    try:
        import MH_build as mh
        merged = any(m.key == 'w9t' and 'W9T_tera5.c' in m.sources for m in mh.modules_for(HOST_JOB))
    except ValueError:
        merged = False
    print(json.dumps({'static_check': 'passed', 'host': f'{HOST_DIR} ({"merged" if merged else "mh-10 not merged yet: W9T_tera.md stage 5 merge entry"})',
                      'plans': out}, indent=1))
    return 0


def run_plan(path):
    import MH_module_run as run
    import MH_build as mh
    label, env = R.check_plan(path)
    plan = json.loads(Path(path).read_bytes())
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    modules = {m.key: m for m in mh.modules_for(HOST_JOB)}
    require('W9T_tera5.c' in modules['w9t'].sources and 'W22_passives3.c' in modules['w22'].sources,
            'mh-10 lacks W9T stage 5 or W22 rev 3')
    require(run.host_pin() is not None, 'Build and smoke mh-10 first')
    env.update(R.sidecar(label, R.battle_save(R.ingredient(plan['w22_ingredient'])[0])))
    runner = run.runner(env)
    runner['LAYERS']['w22_ingredient'] = 'W22_run'
    status = runner['main'](Path(path))
    if status:
        return status
    log, w22, w9t = log_checks(label, env)
    result = verdict(label, w22, w9t)
    summary = {'label': label, 'host': HOST_DIR, 'verdict': result,
               'w9t': {k: [f'{f} {r}' for f, r in v[:16]] for k, v in w9t.items() if k not in ('hit', 'lr', 'sum')},
               'w22': {k: [f'{f} {r}' for f, r in v[:12]] for k, v in w22.items()},
               'log_passed': result['passed'], 'visual_review': 'pending'}
    (run.QA / label / 'w9t5-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps({'label': label, 'verdict': result}))
    return int(not result['passed'])


if __name__ == '__main__':
    sys.modules['W9T_run5'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if len(args) != 1:
        raise SystemExit(__doc__)
    raise SystemExit(run_plan(Path(args[0])))
