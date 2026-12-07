"""LP: Glaseado slide capture on the closed, smoked za-mh-31 host (W25M_run shape: IL's sealed tf7 ice3 course control
run through W25_run, on MH_module_run's in-memory host selection with ONE merged module switched on, sv-slide).

The plan is IL's il-ice3-a01 control (start, pass the first three gates, two timer captures) with a new label and one
`slide_host` block: {"module": "sv-slide", "env": {"LARECOMP_SV_SLIDE": "1|trace"}, "log_prefix": "[sv-slide]"}.
  trace  lp-ice3-t01   scan + drive lines (speed, course segment, distance off the polyline), NO write: the control
                       with the module on, and the signature scan's readout (copies found per table)
  1      lp-ice3-a01   the same with SlideDropThreshold lowered to 10 degrees while the race flag is on and the
                       player is within 100 m of the course: Z-A's own slide-drop state runs down the 14.6..20.2 degree
                       course. The sealed replay's stick input was recorded for walking: the three-gate flags are
                       EXPECTED to differ; they are reported, not required.
Pass = module lines, not the W25 flags: boot gate with exactly this switch, "[sv-slide] installed 1 ... hooks=2/2", a
"found Ground" line with at least one copy, drive lines, and in mode 1 an "apply Ground" line before the first drive
line with raced>0 and (after the race ends or the player leaves the course) a "restore Ground" line. The speed series
in the drive lines against the trace run is the first read of whether the slide state engaged (walking speed 4.5 m/s
vs. slide-drop speed up to SpeedMax 7 and Accel 9.8).
usage: LP_run.py <plan.json>            lead slot (lp-ice3-t01-spec.json, lp-ice3-a01-spec.json)
       LP_run.py --check <plan.json>    static: plan rules, label, LP_slide_build check, merge/host state. No game.
       LP_run.py --specs                write the two plans/specs (D:/Games/Paldea/temp/lp) + lp-ready.txt
"""
import json
from pathlib import Path
import re
import sys
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import MH_module_run as run  # noqa: E402

run.HOST_JOB, run.HOST_DIR = 'mh-31', 'za-mh-31'
run.INSTALL_LINES.update({'sv-slide': r'\[sv-slide\] installed'})
ENV = 'LARECOMP_SV_SLIDE'
KEY, PREFIX = 'sv-slide', '[sv-slide]'
TEMP = Path('D:/Games/Paldea/temp')
BASE_PLAN = TEMP / 'il-ice3-a01.json'
LABELS = {'trace': 'lp-ice3-t01', '1': 'lp-ice3-a01'}
FOLDER = TEMP / 'lp'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plan_rules(plan):
    block = plan.get('slide_host')
    require(isinstance(block, dict) and block.get('module') == KEY and block.get('log_prefix') == PREFIX,
            'no sv-slide host block')
    env = block.get('env')
    require(isinstance(env, dict) and set(env) == {ENV} and env[ENV] in ('1', 'trace'), f'{ENV}=1|trace only')
    require(all(not (k.endswith('_host') and k != 'slide_host') for k in plan), 'one module host block only')
    value = plan.get('w6t_ingredient', {})
    require(value.get('w25_layout') == 'dz-glaseado-v3' and value.get('w6t') == 'paldea-w6t-trainers-03-t1-f3-tf7' and
            value.get('qa_label') == plan.get('label'), 'IL ice3 control shape (sealed tf7 dz-glaseado-v3)')
    require(re.fullmatch(r'[a-z0-9-]{1,32}', plan.get('label', '')) and not (run.QA / plan['label']).exists() and
            not (run.PRIVATE / 'runs' / plan['label']).exists(), 'label unused and QA-shaped')
    return env


def merged():
    import MH_build as mh
    return 'mh-31' in mh.BUILD_LABELS


def check(path):
    import LP_slide_build
    plan = json.loads(path.read_text(encoding='utf-8-sig'))
    env = plan_rules(plan)
    from contextlib import redirect_stdout
    import io
    with redirect_stdout(io.StringIO()):
        built = LP_slide_build.check()
    is_merged = merged()
    host = run.host_pin() if is_merged else None
    print(json.dumps({'static_check': 'passed', 'plan': path.name, 'label': plan['label'], 'env': env,
                      'lp_build': {'install': built['install'], 'claims': built['hooked_entries']},
                      'mh_31': 'merged' if is_merged else 'not merged into MH_build yet (MH31_merge.md)',
                      'host': run.HOST_DIR if host else f'{run.HOST_DIR} not built yet'}, indent=1))
    return 0


def log_checks(label, env):
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(r'\[mh-gate\] mh-31 merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == 1 for n in gate), f'MH boot gate: {gate}')
    require(f'[mh-gate] module switch {ENV}={env[ENV]}' in log, 'gate did not log the sv-slide switch')
    others = sorted({m.group(0) for key, pattern in run.INSTALL_LINES.items() if key != KEY
                     for m in re.finditer(pattern + r'(?![ \t]+0\b)', log)})
    require(not others, f'another merged module ran: {others}')
    own = [line[len(PREFIX) + 1:] for line in log.splitlines() if line.startswith(PREFIX + ' ')]
    require(any(s.startswith('installed 1 ') and 'hooks=2/2' in s for s in own), 'no "[sv-slide] installed 1 ... hooks=2/2"')
    kinds = {}
    for s in own:
        kinds[s.split()[0]] = kinds.get(s.split()[0], 0) + 1
    found = [int(m.group(1)) for s in own for m in [re.match(r'found Ground slot=\w+ copies=(\d+)', s)] if m]
    drives = [s for s in own if s.startswith('drive ')]
    speeds = [float(m.group(1)) for s in drives for m in [re.search(r' speed=([\d.]+) ', s)] if m]
    raced = [tuple(map(int, m.groups())) for s in drives for m in [re.search(r' raced=(\d+)/(\d+)', s)] if m]
    applies = [s for s in own if s.startswith('apply Ground ')]
    restores = [s for s in own if s.startswith('restore Ground ')]
    require(found and max(found) >= 1, 'the signature scan found no Ground copy (stock values differ, or the race never began)')
    require(drives, 'no drive line: the race flag never came on or the player never resolved')
    if env[ENV] == '1':
        require(applies, 'no "apply Ground" line (flag on and on the course, objects found)')
        require(any(r[0] > 0 for r in raced), 'no drive line shows applied copies')
        require(restores, 'no "restore Ground" line (the stock threshold must come back)')
    else:
        require(not applies and not restores and all(r[0] == 0 for r in raced), 'trace mode wrote')
    return {'gate_switches': [ENV], 'module_lines': kinds, 'installed': [s for s in own if s.startswith('installed')][:2],
            'found_copies': found, 'applies': len(applies), 'restores': len(restores), 'drive_lines': len(drives),
            'speed_max': max(speeds) if speeds else None, 'speed_last': speeds[-1] if speeds else None,
            'first_drive': drives[:1], 'last_drive': drives[-1:], 'refusals': [s for s in own if s.startswith(('refuse', 'drop'))][:6]}


def specs():
    base = json.loads(BASE_PLAN.read_bytes())
    python = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    FOLDER.mkdir(parents=True, exist_ok=True)
    out = []
    for mode, label in LABELS.items():
        require(not (run.QA / label).exists() and not (run.PRIVATE / 'runs' / label).exists(), f'{label} used')
        plan = json.loads(json.dumps(base))
        plan['label'] = label
        plan['w6t_ingredient']['qa_label'] = label
        plan['slide_host'] = {'module': KEY, 'env': {ENV: mode}, 'log_prefix': PREFIX}
        plan_path = FOLDER / f'{label}.json'
        plan_path.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        what = ('trace: scans for the live Ground/SlideDropKinesis objects and logs drive lines (speed, segment, '
                'distance off the course); writes nothing; control for the apply run' if mode == 'trace' else
                'apply: lowers Ground.SlideDropThreshold 45 -> 10 degrees while the race flag is on and the player is '
                'within 100 m of the course, restores it afterwards; compare drive speeds with the trace run; the '
                'three-gate flags may differ (the sealed replay was recorded for walking)')
        spec = {'label': label, 'purpose': f'LP mh-31 sv-slide ({mode}) on IL ice3-a01 (sealed tf7 course, start, three '
                f'gates, captures f9380..9896) on za-mh-31 with {ENV}={mode}. {what}. Needs za-mh-31 built and smoked '
                '(MH31_merge.md).',
                'cwd': str(HERE).replace('\\', '/'), 'timeout_seconds': 3600,
                'command': [python, '-B', str(HERE / 'LP_run.py').replace('\\', '/'), str(plan_path).replace('\\', '/')],
                'env': {'PYTHONIOENCODING': 'utf-8', 'BX_SV_FIXTURE': '1'}}
        spec_path = FOLDER / f'{label}-spec.json'
        spec_path.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        out.append(str(spec_path))
    (TEMP / 'lp-ready.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
    return out


def main(argv):
    if argv == ['--specs']:
        print('\n'.join(specs()))
        return 0
    is_check = argv[:1] == ['--check']
    paths = [Path(a) for a in argv[1 if is_check else 0:]]
    require(len(paths) == 1, __doc__)
    if is_check:
        return check(paths[0])
    plan = json.loads(paths[0].read_text(encoding='utf-8-sig'))
    env = plan_rules(plan)
    require(merged(), 'mh-31 is not merged into MH_build yet (MH31_merge.md)')
    require(run.host_pin() is not None, 'Build and smoke za-mh-31 first')
    import W25_glaseado as glaseado
    import W25_run
    glaseado.require_town()
    scope = run.runner(env)                       # za-mh-31 + the module env, in memory
    shim = types.ModuleType('run_unified_za_qa')
    shim.__dict__.update(scope)
    sys.modules['run_unified_za_qa'] = shim       # W25_run.run imports it by name
    status = W25_run.run(paths[0])
    summary = {'lp_run': KEY, 'label': plan['label'], 'host': run.HOST_DIR, 'w25_run_status': status,
               'note': 'status 1 = the three-gate flags differ from the walking baseline; not a failure of the module'}
    summary.update(log_checks(plan['label'], env))
    (run.QA / plan['label'] / 'lp-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
