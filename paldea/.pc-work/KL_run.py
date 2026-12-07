"""KL: SV camera capture plan on the closed, smoked za-mh-28 host (MH_module_run shape, two switches: sv-camera +
w7s's LARECOMP_W7_ARRIVAL, which supplies the settled area name the house profile is keyed on).

The plan is KA's ka-ek5-wb (SV bedroom shell + eventwall + curtain_0 on p1_ekhm; same boot/save/input, house jump
A f3010, right-stick quarter turns f6000/6600/7200/7800, tilt f8400, captures f4220..8900) with its fo_host block
replaced by an `svc_host` block ({"module": "sv-camera", "env": {"LARECOMP_SV_CAMERA": "1|trace"},
"log_prefix": "[sv-camera]", "layers": {"w6c_ingredient": "KA_bedroom"}}) and `"w7_arrival_env":
{"LARECOMP_W7_ARRIVAL": "1"}`. KA_bedroom.mount stages the house (KA_HOUSE=wb in the spec env).
Requires "[mh-gate] mh-28 merged host, 2 module switches set", "[sv-camera] installed 1" and
"[w7-arrival] installed 1". The summary records the sv-camera readout: area, profile on/off, stop enter/exit,
pose computed/written, trace candidates. SVC_POSE_PINNED is 0 in mh-28, so mode 1 computes and logs the SV pose
but does not move the camera; mode trace logs camera-position candidates to pin the pose sink.
usage: KL_run.py <plan.json>            lead slot (kl-cam-wb-t01-spec.json, kl-cam-wb-a01-spec.json)
       KL_run.py --check <plan.json>    static: plan rules, label, KL_camera_build check, merge/host state. No game.
       KL_run.py --specs                write the two camera plans/specs (D:/Games/Paldea/temp/kl) + kl-ready.txt
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W8T_trace_run as trace  # noqa: E402  (launch-anchor fix + MH_module_run)

run = trace.run
run.HOST_JOB = 'mh-28'
run.HOST_DIR = 'za-mh-28'
base_runner = run.runner
SVC_ENV, ARRIVAL_ENV = 'LARECOMP_SV_CAMERA', 'LARECOMP_W7_ARRIVAL'
LAYERS = {'w6c_ingredient': 'KA_bedroom'}
TEMP = Path('D:/Games/Paldea/temp')
KA_PLAN, KA_SPEC = TEMP / 'ka' / 'ka-ek5-wb.json', TEMP / 'ka' / 'ka-ek5-wb-spec.json'
LABELS = {'trace': 'kl-cam-wb-t01', '1': 'kl-cam-wb-a01'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def runner(env):
    scope = base_runner(env)
    scope['LAYERS'].update(LAYERS)
    return scope


def plan_rules(plan):
    block = plan.get('svc_host')
    require(isinstance(block, dict) and block.get('module') == 'sv-camera' and block.get('log_prefix') == '[sv-camera]',
            'no sv-camera host block')
    env = block.get('env')
    require(isinstance(env, dict) and set(env) == {SVC_ENV} and env[SVC_ENV] in ('1', 'trace'), f'{SVC_ENV}=1|trace only')
    layers = block.get('layers')
    if layers == {} and env[SVC_ENV] == 'trace':
        require('w6c_ingredient' not in plan, 'stock camera trace cannot include a w6c ingredient')
    else:
        require(layers == LAYERS, 'sv-camera host block must name the camera test layer')
        require(plan.get('w6c_ingredient', {}).get('trainers') == 'stand-in', 'KA covers the stand-in variant only')
    require(plan.get('w7_arrival_env') == {ARRIVAL_ENV: '1'}, f'w7_arrival_env must be {{"{ARRIVAL_ENV}": "1"}}')
    require('fo_host' not in plan and all(not (k.endswith('_host') and k != 'svc_host') for k in plan),
            'one module host block only')
    require(re.fullmatch(r'[a-z0-9-]{1,32}', plan.get('label', '')) and not (run.QA / plan['label']).exists(),
            'label unused and QA-shaped')
    return dict(env, **plan['w7_arrival_env'])


def merged():
    import MH_build as mh
    return 'mh-28' in mh.BUILD_LABELS


def host_manifest_owners(builder):
    base, host = builder.BASE, run.HOST_JOB
    base_entries, host_entries = (
        json.loads((HERE / f'MH_{label}-manifest.json').read_text(encoding='utf-8-sig'))['entries']
        for label in (base, host)
    )
    ctor = f'{builder.ENTRIES["SVC_CAMERA_CTOR"][0]:#x}'
    require(not base_entries.get(ctor), f'{base}: camera constructor already claimed at {ctor}')
    require(host_entries.get(ctor) == [builder.KEY], f'{host}: wrong camera constructor owner at {ctor}')
    for address in builder.CHAINED:
        entry = f'{address:#x}'
        owners = base_entries.get(entry)
        require(isinstance(owners, list) and owners and builder.KEY not in owners,
                f'{base}: incorrect owner chain at {entry}')
        require(host_entries.get(entry) == [*owners, builder.KEY], f'{host}: incorrect owner chain at {entry}')
    return {'manifests': 2, 'base': base, 'chains_checked': [base, host]}


def check(path):
    from contextlib import redirect_stdout
    import io
    from unittest.mock import patch

    import KL_camera_build

    plan = json.loads(path.read_text(encoding='utf-8-sig'))
    env = plan_rules(plan)
    is_merged = merged()
    with redirect_stdout(io.StringIO()):
        if is_merged:
            # The pre-merge census rejects descendants that inherit sv-camera.
            with patch.object(KL_camera_build, 'manifest_owners', lambda: host_manifest_owners(KL_camera_build)):
                built = KL_camera_build.check()
        else:
            built = KL_camera_build.check()
    host = run.host_pin() if is_merged else None
    print(json.dumps({'static_check': 'passed', 'plan': path.name, 'label': plan['label'], 'env': env,
                      'layers': plan['svc_host']['layers'],
                      'kl_build': {'install': built['install'], 'claims': built['hooked_entries']},
                      'mh_28': 'merged' if is_merged else 'not merged into MH_build yet',
                      'host': run.HOST_DIR if host else f'{run.HOST_DIR} not built yet'}, indent=1))
    return 0


def log_checks(label, env):
    log = (run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(r'\[mh-gate\] mh-28 merged host, (\d+) module switches set', log)
    require(gate and all(int(n) == 2 for n in gate), f'MH boot gate: {gate}')
    for key, value in env.items():
        require(f'[mh-gate] module switch {key}={value}' in log, f'gate did not log {key}')
    require(re.search(r'^\[w7-arrival\] installed 1', log, re.M), 'w7-arrival not installed')
    require(re.search(r'^\[sv-camera\] installed 1 ', log, re.M), 'sv-camera not installed')
    kinds = {}
    for line in log.splitlines():
        if line.startswith('[sv-camera] '):
            word = line[12:].split()[0] if line[12:].split() else ''
            kinds[word] = kinds.get(word, 0) + 1
    pick = lambda pattern, n=6: re.findall(pattern, log, re.M)[:n]   # noqa: E731
    return {'module_lines': kinds, 'installed': pick(r'^\[(?:sv-camera|w7-arrival)\] installed .*$', 3),
            'manager': pick(r'^\[sv-camera\] manager .*$', 2), 'areas': pick(r'^\[sv-camera\] area .*$'),
            'profiles': pick(r'^\[sv-camera\] profile .*$'), 'stops': pick(r'^\[sv-camera\] stop .*$', 14),
            'poses': pick(r'^\[sv-camera\] pose .*$', 4), 'trace': pick(r'^\[sv-camera\] trace .*$', 24)}


def specs():
    base, sbase = json.loads(KA_PLAN.read_bytes()), json.loads(KA_SPEC.read_bytes())
    folder = TEMP / 'kl'
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for mode, label in LABELS.items():
        require(not (run.QA / label).exists() and not (run.PRIVATE / 'runs' / label).exists(), f'{label} used')
        plan = {k: v for k, v in base.items() if k != 'fo_host'}
        plan.update(label=label, svc_host={'module': 'sv-camera', 'env': {SVC_ENV: mode}, 'log_prefix': '[sv-camera]',
                                           'layers': dict(LAYERS)},
                    w7_arrival_env={ARRIVAL_ENV: '1'})
        plan_path = folder / f'{label}.json'
        plan_path.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        what = ('trace: no pose write; logs the camera manager, area/profile/stop lines and camera-position '
                'candidates (float triples 1.5..12 m from the player in the manager objects, with the stick) to pin '
                'SVC_POSE_SLOT/POS/AT' if mode == 'trace' else
                'apply: SV house follow profile on p1_ekhm computes the SV pose every tick (yaw 0, pitch -20, 3.9 m, '
                'offset y 1.1, delay 0.4, nudge +/-25 / -10..+15, 7 scroll stops) and logs it; SVC_POSE_PINNED=0 so '
                'the Z-A camera still moves (no write) - pass = profile on + pose lines + stop enter/exit, no crash')
        spec = dict(sbase, label=label, timeout_seconds=sbase.get('timeout_seconds', 2400),
                    command=[sbase['command'][0], '-B', str(HERE / 'KL_run.py').replace('\\', '/'),
                             str(plan_path).replace('\\', '/')],
                    purpose=f'KL mh-28 sv-camera ({mode}) on KA ka-ek5-wb (SV bedroom wb on the jn-ek5-sh base, '
                            'same boot/save/input, house jump A f3010, right-stick quarter turns f6000/6600/7200/7800, '
                            'tilt f8400, captures f4220/5600/6300/6900/7500/8100/8900) on za-mh-28 with '
                            f'{SVC_ENV}={mode} + {ARRIVAL_ENV}=1 (area name for the profile). {what}. Needs za-mh-28 '
                            'built and smoked (MH_mh-28-build-spec.json, mh-smk-play/cont-29).')
        spec_path = folder / f'{label}-spec.json'
        spec_path.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        out.append(str(spec_path).replace('\\', '/'))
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
    require(merged(), 'mh-28 is not merged into MH_build yet')
    require(run.host_pin() is not None, 'Build and smoke za-mh-28 first')
    status = runner(env)['main'](paths[0])
    if status:
        return status
    summary = {'mh_module_run': 'sv-camera+w7-arrival', 'label': plan['label'], 'host': run.HOST_DIR,
               **log_checks(plan['label'], env)}
    (run.QA / plan['label'] / 'mh-module-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
