"""Generate or run the mh-55 ground-ride camera replays on the TH routes."""
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
import JA_run as ja

HERE = Path(__file__).resolve().parent
TEMP = Path('D:/Games/Paldea/temp')
HOST = 'mh-55'
CAMERA, ARRIVAL = 'LARECOMP_SV_CAMERA2', 'LARECOMP_W7_ARRIVAL'
CASES = (('tn-bt', 'th-b1', 'trace'), ('tn-b1', 'th-b1', '1'),
         ('tn-b0', 'th-b0', '1'), ('tn-a1', 'th-a1', '1'))
FRAMES = [11480, 11512, 11600, 11790, 11812, 11875, 11912, 11965, 12012, 12075,
          12282, 12296, 12344, 12390, 12472, 12642, 12662, 12740]
TURN = '12255:STICK_UP:30,12285:STICK_RIGHT:42,12360:RSTICK_RIGHT:36,12430:RSTICK_UP:42'
base_rules = ja.plan_rules


def rules(plan):
    base = dict(plan)
    ride = base['w8_ride_env'] = dict(plan['w8_ride_env'])
    unlock = ride.pop('LARECOMP_QA_RIDE_UNLOCK', None)
    gate = plan['lv_expect']['gate']
    ja.require((gate, unlock) in (('open', 'dash'), ('locked', None)), 'TH dash gate changed')
    mode = plan['tn_camera_mode']
    ja.require(mode in ('1', 'trace') and plan['input'].count(':LSTICK:') == 2, 'TN requires 1|trace and two dash edges')
    env = {**base_rules(base), CAMERA: mode, ARRIVAL: '1', 'LARECOMP_QA_RIDE_CONTROLS': 'sv'}
    if unlock:
        env['LARECOMP_QA_RIDE_UNLOCK'] = unlock
    return env


def checks(plan, env):
    label = plan['label']
    log = (ja.run.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace')
    configured = (ja.JA_ENV, ja.RIDE_ENV, CAMERA, ARRIVAL)
    gate = re.findall(r'\[mh-gate\] mh-55 merged host, (\d+) module switches set', log)
    ja.require(gate and all(int(n) == len(configured) for n in gate), f'MH boot gate: {gate}')
    for key in configured:
        ja.require(f'[mh-gate] module switch {key}={env[key]}' in log, f'gate did not log {key}')
    for prefix in ('qa-ride', 'ja', 'sv-camera2'):
        ja.require(f'[{prefix}] installed 1 ' in log, f'{prefix} did not install')
    opened = plan['lv_expect']['gate'] == 'open'
    dash_on = '[qa-ride] dash 1 ' in log
    ja.require(dash_on == opened and (not opened or '[qa-ride] dash 0 ' in log), 'TH dash edges differ from the gate')
    camera = re.findall(r'^\[sv-ride-camera\] (on|off|written|computed|write-failed) f=(\d+)', log, re.M)
    mode = 'written' if env[CAMERA] == '1' else 'computed'
    ja.require(all(kind not in ('write-failed', 'computed' if mode == 'written' else 'written') for kind, _ in camera),
               'camera published in an unexpected mode')
    for kind, lo, hi in (('on', 11500, 11790), (mode, 11512, 11790), (mode, 11800, 11900),
                         (mode, 11900, 11990), (mode, 12255, 12327), (mode, 12360, 12472), ('off', 12650, 12740)):
        ja.require(any(k == kind and lo <= int(f) < hi for k, f in camera), f'camera missing {kind} at f{lo}–{hi}')
    return {'mode': mode, 'samples': len(camera), 'dash_open': opened}


def write_new(path, data):
    if path.exists():
        ja.require(path.read_bytes() == data, f'Refusing to replace existing {path.name}')
    else:
        path.write_bytes(data)


def specs():
    root = TEMP / 'tn'
    root.mkdir(exist_ok=True)
    paths = []
    for label, original, mode in CASES:
        run_label = f'paldea-{label}'
        ja.require(not (ja.run.QA / label).exists() and not (ja.run.PRIVATE / 'runs' / run_label).exists(),
                   f'{run_label} was already used')
        plan = json.loads((HERE / f'{original}.json').read_bytes())
        plan['label'] = label
        plan['capture_frames'] = FRAMES
        plan['tn_camera_mode'] = mode
        plan['w8_ride_env'].pop('LARECOMP_QA_RIDE_DASH_BUTTON')
        plan['input'] = plan['input'].replace('11900:ZR:90', '11900:LSTICK:5,11990:LSTICK:5')
        plan['input'] = plan['input'].replace('12650:R:10', TURN + ',12650:R:10')
        plan['ja_ride_host']['expect'] = (
            'Follow TH through mount at f11500, move at f11800, and dismount at f12650. '
            'LSTICK toggles dash at f11900 and f11990 while the forward stick stays held. '
            'At f12285 change left-stick direction, then orbit right at f12360 and pitch up at f12430. '
            'Compare the rider and the ground camera against the stock trace and check on-foot restoration.'
        )
        rules(plan)
        path = root / f'{label}.json'
        write_new(path, (json.dumps(plan, indent=2) + '\n').encode())
        spec = json.loads((HERE / f'{original}-spec.json').read_bytes())
        spec['label'] = run_label
        spec['purpose'] = f'TN {HOST} {mode} ground-ride camera, steering, dash and dismount on the {original} route.'
        spec['command'][-2:] = [str(Path(__file__).resolve()), str(path)]
        spec['env']['JA_MH_HOST'] = HOST
        spec_path = root / f'{label}-spec.json'
        ja.require(max(map(len, (str(path), str(spec_path), *spec['command']))) < 260, 'TN spec path exceeds MAX_PATH')
        write_new(spec_path, (json.dumps(spec, indent=2) + '\n').encode())
        paths.append(spec_path)
    print('\n'.join(path.as_posix() for path in paths))


def main(argv):
    if argv == ['--specs']:
        specs()
        return 0
    check = argv[:1] == ['--check']
    args = argv[1:] if check else argv
    ja.require(len(args) == 1, 'usage: TN_run.py --specs | [--check] plan.json')
    path = Path(args[0])
    plan = json.loads(path.read_bytes())
    ja.plan_rules = rules
    if check:
        ja.run.HOST_JOB, ja.run.HOST_DIR = HOST, f'za-{HOST}'
        return ja.check(path)
    ja.require(os.environ.get('JA_MH_HOST') == HOST, f'TN requires JA_MH_HOST={HOST}')
    ja.log_checks = lambda label, env: checks(plan, env)
    return ja.main([str(path)])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
