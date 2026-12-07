"""SF: sv-camera2 (mh-48) capture plans on the NS house route. Retargets SD's sd-ns-t01/a01 (qj-ek5-nemob input and
capture frames f4220..f9900, SV Mom + Nemona, NS_house layer) to za-mh-48 with LARECOMP_SV_CAMERA2 (+ W7 arrival).
Thin wrapper over KL_run (same runner, same layer mount), with the mh-48 host, switch, gate and log readout.
  SF_run.py <plan.json>          run (needs built + smoked za-mh-48; NS_VARIANT=qjnemo in the spec env)
  SF_run.py --check <plan.json>  static: plan rules, label, SF_camera_build check, merge/host state. No game.
  SF_run.py --specs              write sf-ns-t01 / sf-ns-a01 plans+specs (D:/Games/Paldea/temp/sf) + sf-new-specs.txt
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import KL_run as K  # noqa: E402

run = K.run
run.HOST_JOB = 'mh-48'
run.HOST_DIR = 'za-mh-48'
K.LAYERS = {'w6c_ingredient': 'NS_house'}
ENV, ARRIVAL_ENV = 'LARECOMP_SV_CAMERA2', K.ARRIVAL_ENV
LABELS = {'trace': 'sf-ns-t01', '1': 'sf-ns-a01'}
TEMP = Path('D:/Games/Paldea/temp')
SD = {'trace': TEMP / 'sd' / 'sd-ns-t01', '1': TEMP / 'sd' / 'sd-ns-a01'}
require = K.require


def plan_rules(plan):
    block = plan.get('svc_host')
    require(isinstance(block, dict) and block.get('module') == 'sv-camera2' and
            block.get('log_prefix') == '[sv-camera2]', 'no sv-camera2 host block')
    env = block.get('env')
    require(isinstance(env, dict) and set(env) == {ENV} and env[ENV] in ('1', 'trace'), f'{ENV}=1|trace only')
    require(block.get('layers') == K.LAYERS, 'host block must name the NS_house layer')
    require(plan.get('w7_arrival_env') == {ARRIVAL_ENV: '1'}, f'w7_arrival_env must be {{"{ARRIVAL_ENV}": "1"}}')
    require('fo_host' not in plan and all(not (k.endswith('_host') and k != 'svc_host') for k in plan),
            'one module host block only')
    require(re.fullmatch(r'[a-z0-9-]{1,32}', plan.get('label', '')) and not (run.QA / plan['label']).exists(),
            'label unused and QA-shaped')
    return dict(env, **plan['w7_arrival_env'])


def merged():
    import MH_build as mh
    return 'mh-48' in mh.BUILD_LABELS


def check(path):
    from contextlib import redirect_stdout
    import io
    import SF_camera_build as B

    plan = json.loads(path.read_text(encoding='utf-8-sig'))
    env = plan_rules(plan)
    is_merged = merged()
    with redirect_stdout(io.StringIO()):
        built = B.check() if not is_merged else {**B.fields(), 'rules': B.static_rules(
            B.HOOK.read_text(encoding='utf-8')), 'image': B.image_evidence()}
    host = run.host_pin() if is_merged else None
    print(json.dumps({'static_check': 'passed', 'plan': path.name, 'label': plan['label'], 'env': env,
                      'layers': plan['svc_host']['layers'],
                      'sf_build': {'install': built['install'], 'claims': built['hooked_entries']},
                      'mh_48': 'merged' if is_merged else 'not merged into MH_build yet',
                      'host': run.HOST_DIR if host else f'{run.HOST_DIR} not built yet'}, indent=1))
    return 0


def log_checks(label, env):
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(r'\[mh-gate\] mh-48 merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == 2 for n in gate), f'MH boot gate: {gate}')
    for key, value in env.items():
        require(f'[mh-gate] module switch {key}={value}' in log, f'gate did not log {key}')
    require(re.search(r'^\[w7-arrival\] installed 1', log, re.M), 'w7-arrival not installed')
    require(re.search(r'^\[sv-camera2\] installed 1 ', log, re.M), 'sv-camera2 not installed')
    kinds = {}
    for line in log.splitlines():
        if line.startswith('[sv-camera2] '):
            word = line[13:].split()[0] if line[13:].split() else ''
            kinds[word] = kinds.get(word, 0) + 1
    pick = lambda pattern, n=6: re.findall(pattern, log, re.M)[:n]   # noqa: E731
    trace = re.findall(r'^\[sv-camera2\] trace .*$', log, re.M)
    dots = [float(m) for m in re.findall(r'fwd_dot=(-?[\d.]+)', '\n'.join(trace))]
    return {'module_lines': kinds, 'installed': pick(r'^\[(?:sv-camera2|w7-arrival)\] installed .*$', 3),
            'ctrl': pick(r'^\[sv-camera2\] ctrl .*$', 4), 'areas': pick(r'^\[sv-camera2\] area .*$'),
            'profiles': pick(r'^\[sv-camera2\] profile .*$'), 'events': pick(r'^\[sv-camera2\] event .*$', 8),
            'stops': pick(r'^\[sv-camera2\] stop .*$', 14), 'poses': pick(r'^\[sv-camera2\] pose .*$', 6),
            'trace': trace[:12] + trace[-12:] if len(trace) > 24 else trace,
            'fwd_dot_min': min(dots) if dots else None,
            'lens_values': sorted(set(re.findall(r'lens=([\d.]+)', '\n'.join(trace))))[:8]}


def specs():
    folder = TEMP / 'sf'
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for mode, label in LABELS.items():
        require(not (run.QA / label).exists() and not (run.PRIVATE / 'runs' / label).exists(), f'{label} used')
        base = json.loads(SD[mode].with_suffix('.json').read_bytes())
        sbase = json.loads(Path(str(SD[mode]) + '-spec.json').read_bytes())
        plan = dict(base, label=label,
                    svc_host={'module': 'sv-camera2', 'env': {ENV: mode}, 'log_prefix': '[sv-camera2]',
                              'layers': dict(K.LAYERS)}, w7_arrival_env={ARRIVAL_ENV: '1'})
        pp = folder / f'{label}.json'
        pp.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        spec = dict(sbase, label=label,
                    command=[sbase['command'][0], '-B', (HERE / 'SF_run.py').as_posix(), pp.as_posix()],
                    purpose=f'SF: SV house camera revision 2 on the NS route ({SD[mode].name} retargeted). Same input '
                            f'and capture frames as qj-ek5-nemob (f4220..f9900); za-mh-48 sv-camera2 {ENV}={mode} + '
                            f'{ARRIVAL_ENV}=1. ' +
                            ('trace: no write; every 30 frames logs the field camera snapshot (eye/target/rotation, '
                             'lens +0xa40, angles +0x4a0, fwd_dot, publishers, ctrl age). Pins lens units and checks '
                             'the 0x4c554 sink/quaternion (fwd_dot ~1).' if mode == 'trace' else
                             'apply: SV pose (3.9 m, pitch -20, look-at y+1.1, scroll stops, stick nudge) written to '
                             'the published snapshot; frames should match SV framing; event cameras release.'))
        sp = folder / f'{label}-spec.json'
        sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        out.append(sp.as_posix())
    (TEMP / 'sf-new-specs.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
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
    require(merged(), 'mh-48 is not merged into MH_build yet')
    require(run.host_pin() is not None, 'Build and smoke za-mh-48 first')
    status = K.runner(env)['main'](paths[0])
    if status:
        return status
    summary = {'mh_module_run': 'sv-camera2+w7-arrival', 'label': plan['label'], 'host': run.HOST_DIR,
               **log_checks(plan['label'], env)}
    (run.QA / plan['label'] / 'mh-module-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
