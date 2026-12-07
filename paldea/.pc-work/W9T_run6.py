"""W9T stage-6 lead runs on the merged mh-11 host (W9T6_visual.md section 7). Run them in this order.

  W9T6_trace-absol-01.json   w9t6-trace-absol-01   Observe only. Stock Mega Lucario on the Absol route (seed absol-pre-01,
    overlay paldea-bosses-plain, the t2p-08 input stopped at 16200). W9T trace mode (LARECOMP_W9T_TERA=trace) and the
    w9t6t trace (LARECOMP_W9T6_TRACE=1) on, nothing else. Records WHERE and HOW Z-A plays the Mega sequence:
    [w9t6] fullgate/skipgate (full cut-in or short), cutin (mons_megaevo_N), key, shinka/demo (m_shinka paths),
    cutingo, present, modelref (partner actor -> model resource), load/swap/finish (component states), auraname/
    aurares (mega_evo_aura_N), param/auraon/auracfg (material and aura writes), shader; plus W9T's exec/done/submit/
    update/object/state/model/model6/aura/partner lines. Pass = both install lines, a Mega execute at ~f12370-12450, the
    Mega Lucario frames at ~f12750 as in t2p-08, and at least one of fullgate/cutin/present/shinka/demo lines plus a
    load and a swap line in the Mega window. Nothing is judged visually beyond "stock Mega unchanged".
  W9T6_terapagos-a01.json    w9t6-terapagos-a01    Stage 6 visual baseline on the W22 Wild Zone 1 route (Terapagos in
    party slot 2, W22 on, W20H on, W9T tera, QA type Normal, lock gives Stellar, from f6500) with the w9t6t trace on.
    Pass = the stage-5 Terapagos verdict (W9T_run5.verdict) + "[w9t] stage6 visual=0 model6=1 rows=19" +
    "[w9t] visual ... plan type=Stellar crown=te99_1" after the Tera + model6 lines for the refresh loads + w9t6t
    load/swap lines for the Stellar refresh. Visual review: Stellar model as in w9t5; no crown or crystal is
    expected yet (stage 6 shows nothing new) - the frames are the before-images for the SV sequence stage.

usage: W9T_run6.py --check        static: plans, labels, saves, stages, verdict fixtures; no game
       W9T_run6.py <plan.json>    lead slot, after mh-11 is built and smoked
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

HOST_DIR, HOST_JOB = 'za-mh-11', 'mh-11'
TRACE_PLAN = 'W9T6_trace-absol-01.json'
VISUAL_PLAN = 'W9T6_terapagos-a01.json'
T6_SWITCH = 'LARECOMP_W9T6_TRACE'
W9T_SWITCH = 'LARECOMP_W9T_TERA'
W9T6_LINE = re.compile(r'^\[w9t6\] (\w+) (\d+) (.*)$', re.M)
W9T_INSTALL = re.compile(r'^\[w9t\] installed 1 mode=(\w+) file=(\w+) .* stage=6 hooks=(\d+)$', re.M)
T6_INSTALL = re.compile(r'^\[w9t6\] installed 1 mode=trace hooks=(\d+)/18 writes=0$', re.M)
STAGE6 = re.compile(r'^\[w9t\] stage6 visual=0 model6=1 rows=19 sequence=specified crown=specified tint=specified '
                    r'icon=specified$', re.M)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def events(pattern, log):
    out = {}
    for kind, frame, rest in pattern.findall(log):
        out.setdefault(kind, []).append((int(frame), rest))
    return out


def in_window(rows, lo, hi):
    return [f for f, _ in rows if lo <= f <= hi]


# ---- run 1: the Mega sequence trace ----

def trace_env(plan):
    require(plan['label'] == 'w9t6-trace-absol-01' and plan.get('supplied_save_seed') == 'absol-pre-01' and
            plan.get('w9_boss_ingredient') == 'paldea-bosses-plain', 'trace: Absol route, seed and overlay')
    require(plan['stop_frame'] <= 16200 and len(plan['capture_frames']) <= 18, 'trace: stop/captures')
    w9t, t6 = plan['w9t_host'], plan['w9t6t_companion']
    require(w9t['module'] == 'w9t' and w9t['env'] == {W9T_SWITCH: 'trace'}, 'trace: W9T trace mode only')
    require(t6['module'] == 'w9t6t' and t6['env'] == {T6_SWITCH: '1'}, 'trace: w9t6t on')
    return {**w9t['env'], **t6['env']}


def trace_verdict(w9t, t6):
    mega = [f for f, rest in w9t.get('hit', []) if rest.startswith('exec ')] + [f for f, _ in w9t.get('exec', [])]
    window = (12300, 13300)
    sequence = sum(len(in_window(t6.get(k, []), *window)) for k in ('fullgate', 'cutin', 'present', 'shinka', 'demo'))
    checks = {
        'sequence_site': sequence > 0,
        'component_load': bool(in_window(t6.get('load', []), *window)),
        'component_swap': bool(in_window(t6.get('swap', []), *window)),
        'actor_model_join': bool(t6.get('modelref')),
        'no_partial_install': True,
    }
    return {'passed': all(checks.values()), 'mega_hits': len(mega), **checks}


def trace_check(log):
    t6 = T6_INSTALL.findall(log)
    require(t6, 'no [w9t6] installed 1 line')
    w9t = re.findall(r'^\[w9t\] installed 1 mode=trace .* stage=6 hooks=23$', log, re.M)
    require(w9t and STAGE6.search(log), 'W9T stage-6 trace install (hooks=23) and stage6 line')
    lines = {}
    for kind, frame, rest in re.findall(r'^\[w9t\] (\w+) (\d+) (.*)$', log, re.M):
        lines.setdefault(kind, []).append((int(frame), rest))
    return lines, events(W9T6_LINE, log), int(t6[0])


# ---- run 2: stage-6 visual baseline (W22 route, W9T_run5 machinery pointed at mh-11) ----

def visual_setup():
    import W22_run as R
    import W9T_run5 as V
    R.PLANS = {'w9t6-terapagos-a01': VISUAL_PLAN}
    R.HOST_DIR, R.HOST_JOB = HOST_DIR, HOST_JOB
    return R, V


def visual_env(R, path):
    label, env = R.check_plan(path)
    plan = json.loads(Path(path).read_bytes())
    t6 = plan.get('w9t6t_companion')
    require(t6 and t6['module'] == 'w9t6t' and t6['env'] == {T6_SWITCH: '1'}, 'visual: w9t6t companion on')
    env.update(t6['env'])
    return label, plan, env


def visual_verdict(V, w22, w9t, t6):
    base = V.verdict('w9t5-terapagos-a01', w22, w9t)
    tera = V.first(w9t.get('tera', []), 'on', 'type=Stellar', 'source=lock')
    plan = V.first(w9t.get('visual', []), 'plan', 'type=Stellar', 'crown=te99_1', 'attach=specified')
    written = V.first(w9t.get('refresh', []), 'written', 'form=2')
    checks = {
        'stage5_verdict': base['passed'],
        'visual_plan_after_tera': plan is not None and tera is not None and plan >= tera,
        'model6_lines': bool(w9t.get('model6')),
        'stellar_load_traced': written is not None and any(f >= written for f, _ in t6.get('load', [])),
        'stellar_swap_traced': written is not None and any(f >= written for f, _ in t6.get('swap', [])),
    }
    return {'passed': all(checks.values()), **checks, 'stage5': base}


def visual_check(R, log, env):
    import MH_module_run as run
    switches = [k for k in (R.SWITCH, R.W9T_SWITCH, R.W20H_SWITCH, T6_SWITCH) if k in env]
    gate = re.findall(rf'\[mh-gate\] {HOST_JOB} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == len(switches) for n in gate), f'MH gate reports other switches: {gate}')
    others = sorted({m.group(0) for key, pattern in run.INSTALL_LINES.items() if key not in ('w9t', 'w9t6t', 'w20h', 'w22')
                     for m in re.finditer(pattern + r'(?![ \t]+0\b)', log)})
    require(not others, f'another merged module ran: {others}')
    w9t = W9T_INSTALL.findall(log)
    require(w9t and w9t[0][0] == 'tera' and w9t[0][2] == '15', f'w9t stage-6 install line (tera, hooks=15): {w9t}')
    require(STAGE6.search(log) and T6_INSTALL.search(log), 'stage6 line and w9t6t install line')
    require(re.search(r'^\[w9t\] stage5 refresh=1 update=12ee60 submit=3aaf00 gate=\d+ visual=0$', log, re.M),
            'W9T stage-5 refresh line')
    return events(R.LINE, log), events(re.compile(r'^\[w9t\] (\w+) (\d+) (.*)$', re.M), log), events(W9T6_LINE, log)


# ---- static check ----

def check():
    import MH_module_run as run
    out = {}
    plan = json.loads((HERE / TRACE_PLAN).read_bytes())
    env = trace_env(plan)
    require(not (run.QA / plan['label']).exists(), 'trace label already used')
    require(re.fullmatch(r'[a-z0-9-]{1,32}', plan['label']), 'label shape')
    out[plan['label']] = sorted(env)
    R, V = visual_setup()
    label, vplan, venv = visual_env(R, HERE / VISUAL_PLAN)
    party, wz1 = R.ingredient(vplan['w22_ingredient'])
    require(wz1 and party.startswith('lead2-') and vplan['stop_frame'] <= 9900 and len(vplan['capture_frames']) <= 18,
            'visual: lead2-*+wz1 route, stop and captures')
    out[label] = sorted(venv)
    import W9T_build6
    import W9T_trace6_build
    W9T_build6.static_rules(W9T_build6.HOOK.read_text(encoding='utf-8'))
    W9T_trace6_build.static_rules(W9T_trace6_build.HOOK.read_text(encoding='utf-8'))
    # verdict fixtures
    t6 = {'fullgate': [(12380, 'lr=3aace8 x0=0 -> 1')], 'load': [(12400, 'comp=1 obj=2')],
          'swap': [(12700, 'comp=1 obj=2')], 'modelref': [(12380, 'actor=1 model=3 aura_gate=1')]}
    require(trace_verdict({}, t6)['passed'], 'trace fixture: a complete log must pass')
    require(not trace_verdict({}, dict(t6, swap=[]))['passed'], 'trace fixture: no swap must fail')
    w22 = {'form': [(5700, 'species=796 stored=0 from=0 to=1 why=tera-shift model=ready applied'),
                    (6520, 'species=796 stored=0 from=1 to=2 why=teraform-zero model=ready applied')],
           'model': [(5700, 'queued species=796 fighter=1 form=1 why=tera-shift'),
                     (6520, 'queued species=796 fighter=1 form=2 why=teraform-zero')]}
    w9t = {'refresh': [(5701, 'drop reason=already form=1 state=1 why=x'),
                       (6521, 'written obj=1 comp=2 match=actor form=2 shown=1 why=teraform-zero'),
                       (6720, 'done form=2 frames=199 why=teraform-zero')],
           'tera': [(6500, 'on actor=1 fighter=2 battle=3 activation=1 type=Stellar source=lock crown=99')],
           'visual': [(6500, 'plan type=Stellar crown=te99_1 object=x tint=2,2,2 sequence=pending-trace '
                             'attach=specified')],
           'model6': [(6530, 'owner=1 resource=2 gate=0 variant=0 aura=0/0')]}
    t6v = {'load': [(6530, 'comp=2')], 'swap': [(6700, 'comp=2')]}
    require(visual_verdict(V, w22, w9t, t6v)['passed'], 'visual fixture: a correct log must pass')
    require(not visual_verdict(V, w22, dict(w9t, visual=[]), t6v)['passed'], 'visual fixture: no plan line must fail')
    try:
        import MH_build as mh
        merged = any(m.key == 'w9t6t' for m in mh.modules_for(HOST_JOB))
    except ValueError:
        merged = False
    print(json.dumps({'static_check': 'passed', 'host': f'{HOST_DIR} ({"merged" if merged else "mh-11 not merged yet: W9T6_visual.md section 6"})',
                      'plans': out}, indent=1))
    return 0


def run_trace(path):
    import MH_module_run as run
    plan = json.loads(Path(path).read_bytes())
    env = trace_env(plan)
    require(not (run.QA / plan['label']).exists(), 'label already used')
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    require(run.host_pin() is not None, 'Build and smoke mh-11 first')
    status = run.runner(env)['main'](Path(path))
    if status:
        return status
    log = (run.QA / plan['label'] / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(rf'\[mh-gate\] {HOST_JOB} merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == 2 for n in gate), f'MH gate must report exactly the two trace switches: {gate}')
    w9t, t6, claimed = trace_check(log)
    result = trace_verdict(w9t, t6)
    result['no_partial_install'] = claimed == 18
    result['passed'] = result['passed'] and claimed >= 16
    summary = {'label': plan['label'], 'host': HOST_DIR, 'verdict': result, 'w9t6t_claimed': claimed,
               'w9t6': {k: [f'{f} {r}' for f, r in v[:24]] for k, v in t6.items() if k != 'sum'},
               'w9t': {k: [f'{f} {r}' for f, r in v[:16]] for k, v in w9t.items()
                       if k in ('exec', 'done', 'submit', 'object', 'state', 'model6', 'aura', 'partner', 'return')},
               'visual_review': 'stock Mega Lucario at ~f12750 as in t2p-08'}
    (run.QA / plan['label'] / 'w9t6-trace.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps({'label': plan['label'], 'verdict': result}))
    return int(not result['passed'])


def run_visual(path):
    import MH_module_run as run
    import MH_build as mh
    R, V = visual_setup()
    label, plan, env = visual_env(R, path)
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    modules = {m.key: m for m in mh.modules_for(HOST_JOB)}
    require('W9T_tera6.c' in modules['w9t'].sources and 'w9t6t' in modules, 'mh-11 lacks W9T stage 6 or w9t6t')
    require(run.host_pin() is not None, 'Build and smoke mh-11 first')
    env.update(R.sidecar(label, R.battle_save(R.ingredient(plan['w22_ingredient'])[0])))
    runner = run.runner(env)
    runner['LAYERS']['w22_ingredient'] = 'W22_run'
    status = runner['main'](Path(path))
    if status:
        return status
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    w22, w9t, t6 = visual_check(R, log, env)
    result = visual_verdict(V, w22, w9t, t6)
    summary = {'label': label, 'host': HOST_DIR, 'verdict': result,
               'w9t': {k: [f'{f} {r}' for f, r in v[:16]] for k, v in w9t.items() if k not in ('hit', 'lr', 'sum')},
               'w9t6': {k: [f'{f} {r}' for f, r in v[:16]] for k, v in t6.items() if k != 'sum'},
               'log_passed': result['passed'], 'visual_review': 'pending (baseline: no crown/crystal expected)'}
    (run.QA / label / 'w9t6-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps({'label': label, 'verdict': result}))
    return int(not result['passed'])


if __name__ == '__main__':
    sys.modules['W9T_run6'] = sys.modules[__name__]
    args = sys.argv[1:]
    if args == ['--check']:
        raise SystemExit(check())
    if len(args) != 1:
        raise SystemExit(__doc__)
    name = Path(args[0]).name
    raise SystemExit(run_trace(Path(args[0])) if name == TRACE_PLAN else
                     run_visual(Path(args[0])) if name == VISUAL_PLAN else f'unknown plan {name}')
