"""NB runner (2026-12-01): hidden picnic-input / recipe-picker / Meal Power plans on a merged host (static-written).

Two modes, both lead slot only (ordinary lock, hidden, muted, private save copy). Neither is run by NB.

  NB_run.py picnic <plan>      HJ host control on the Poco route or a pinned p1_wrlv field arrival, with custom
                               `input` / `capture_frames` / `stop_frame` / `label`. Spec env: HJ_MH_HOST (mh-23 or the label that carries the
                               picker), LARECOMP_HJ_PICNIC=1, and optionally LARECOMP_MP_MEAL / LARECOMP_IF_PICKER /
                               LARECOMP_IF_PICKER_TABLE/_HASH / LARECOMP_MP_QA_* / LARECOMP_MP_HUD (the allow-list below).
  NB_run.py mp <plan>          KR_run-style module run of `meal-power` (log prefix [mp]) on the host named by NB_HOST
                               (mh-21 default). Plan: {label, stop_frame, capture_frames, input, trace_reads,
                               supplied_save_seed | qa_save_seed, mp_host:{module, env, log_prefix}}.
  NB_run.py check-picnic <plan> | check-mp <plan>   static: plan rules only, no game.

It never edits MH_build.py, HJ_p1_scene.py or any runner; it reuses them through the same override pattern as KR_run.py.
"""
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PICNIC_ENV = {'LARECOMP_HJ_PICNIC': {'1'}, 'HJ_MH_HOST': None, 'LARECOMP_MP_MEAL': {'1', 'qa', 'trace'},
              'LARECOMP_IF_PICKER': {'1', 'qa', 'trace'}, 'LARECOMP_IF_PICKER_TABLE': None,
              'LARECOMP_IF_PICKER_HASH': None, 'LARECOMP_MP_QA_MEAL': None,
              'LARECOMP_MP_QA_SECONDS': None, 'LARECOMP_MP_HUD': {'write'}}
MP_DATA = ('LARECOMP_MP_QA_MEAL', 'LARECOMP_MP_QA_SECONDS', 'LARECOMP_MP_HUD')
PICNIC_ARRIVALS = {
    'nb-ou-grass-a01': (2545.0, 80.908, -925.0),       # en-w4v-grass-poco-b01.json
    'nb-ou-lake-a01': (1362.55, 53.381, -3776.45),     # unified-za-w4v-lake-b01.json
    'nb-ou-los-a01': (2250.0, 101.435, -1250.0),       # gr2-los-platos.json
}


def require(ok, message):
    if not ok:
        raise SystemExit(f'NB_run: {message}')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def frames_ok(plan):
    frames = plan.get('capture_frames')
    require(isinstance(frames, list) and frames == sorted(set(frames)) and len(frames) <= 18, 'capture_frames: sorted unique, <= 18')
    require(all(isinstance(f, int) and 0 < f < plan['stop_frame'] - 1 for f in frames), 'capture frame outside the run')
    for part in plan['input'].split(','):
        frame, key, hold = part.split(':')
        require(frame.isdigit() and hold.isdigit() and key.isupper(), f'bad input token {part}')
    times = [int(p.split(':')[0]) for p in plan['input'].split(',')]
    require(times == sorted(times), 'input tokens must be in frame order')


def check_env_of_spec():
    for key in os.environ:
        if key in PICNIC_ENV and PICNIC_ENV[key] is not None:
            require(os.environ[key] in PICNIC_ENV[key], f'{key}={os.environ[key]} not allowed')


def picnic(path, check):
    import HJ_p1_scene as hj
    plan = load(path)
    base = hj.control('host', hj.sealed()[1])
    frames_ok(plan)
    require(set(plan) == set(base), f'plan keys differ from HJ control: {sorted(set(plan) ^ set(base))}')
    require(re.fullmatch(r'nb-[a-z0-9-]{1,28}', plan['label']), 'label must be nb-...')
    arrival = PICNIC_ARRIVALS.get(plan['label'], hj.ARRIVAL)
    base[hj.LAYER]['travel_position'] = list(arrival)
    for key in ('trace_reads', hj.LAYER):
        require(plan[key] == base[key], f'{key} must equal the HJ host control')
    seed = plan['qa_save_seed']                       # the HJ seed, or the Continue leg of an NB save leg
    require(seed == base['qa_save_seed'] or re.fullmatch(r'nb-[a-z0-9-]{1,24}-save-a01|ne-pk-bag-[a-z]{2,3}-01', seed),
            'qa_save_seed not allowed')   # ne-pk-bag-*: NE_seed.py bag-edited copies of the HJ seed
    check_env_of_spec()
    if check:
        print(json.dumps({'nb_run_check': 'picnic ok', 'label': plan['label'], 'frames': len(plan['capture_frames'])}))
        return 0
    require(os.environ.get('LARECOMP_HJ_PICNIC') == '1' and re.fullmatch(r'mh-\d\d[a-z]?', os.environ.get('HJ_MH_HOST', '')),
            'LARECOMP_HJ_PICNIC=1 and HJ_MH_HOST=<built host label> required (picker specs name the provisional if-picker label mh-34, MH34_merge.md)')
    original = hj.control

    def control(mode, stamp):                                   # HJ_p1_scene.run compares the plan to this
        return {**original(mode, stamp), 'label': plan['label'], 'stop_frame': plan['stop_frame'],
                'capture_frames': plan['capture_frames'], 'input': plan['input'], 'qa_save_seed': seed}
    hj.control = control
    hj.LABELS = {**hj.LABELS, 'host': plan['label']}   # lead 2026-12-02: HJ.mount checks QA/LABELS[mode]/data
    hj.ARRIVAL = arrival                              # HJ.mount verifies and uses the same pinned position
    return hj.run(Path(path))


def mp(path, check):
    import MH19_run as m19
    m17, run = m19.m17, m19.run
    host = os.environ.get('NB_HOST', 'mh-21')
    require(re.fullmatch(r'mh-\d\d[a-z]?', host), 'NB_HOST must look like mh-21')
    run.HOST_JOB, run.HOST_DIR = host, 'za-' + host
    run.INSTALL_LINES.update({'meal-power': r'\[mp\] installed'})
    run.VALUES.update({'LARECOMP_MP_MEAL': {'qa', '1'}})
    m17.MODULES = {**m17.MODULES, 'meal-power': '[mp]'}
    plan = load(path)
    frames_ok(plan)
    require(re.fullmatch(r'nb-[a-z0-9-]{1,28}', plan['label']), 'label must be nb-...')
    block = plan.get('mp_host')
    require(isinstance(block, dict) and block.get('module') == 'meal-power' and block.get('log_prefix') == '[mp]', 'mp_host block')
    env = block['env']
    require(env.get('LARECOMP_MP_MEAL') in ('qa', '1') and set(env) <= {'LARECOMP_MP_MEAL', *MP_DATA}, 'mp env keys')
    original = run.module_of

    def module_of(p):                                           # the three QA data vars ride beside the one switch
        p = json.loads(json.dumps(p))
        extra = {k: p['mp_host']['env'].pop(k) for k in MP_DATA if k in p['mp_host']['env']}
        module, own, prefix = original(p)
        return module, {**own, **extra}, prefix
    run.module_of = module_of
    module, envs, prefix = run.module_of(plan)
    if check:
        run.check([Path(path)])
        print(json.dumps({'nb_run_check': 'mp ok', 'host': host, 'env': sorted(envs)}))
        return 0
    require(run.host_pin() is not None, f'Build and smoke za-{host} first')
    require(not (run.QA / plan['label']).exists(), f'{plan["label"]} already used')
    switch_only = {'LARECOMP_MP_MEAL': envs['LARECOMP_MP_MEAL']}
    scope = run.runner(envs)
    status = scope['main'](Path(path))
    if status:
        return status
    log = (run.QA / plan['label'] / 'game.log').read_text(encoding='utf-8', errors='replace')
    gate = re.findall(rf'\[mh-gate\] {host} merged host, (\d+) module switches set', log)
    lines = [ln for ln in log.splitlines() if ln.startswith('[mp]')]
    summary = {'nb_mp': plan['label'], 'host': host, 'gate': gate, 'switch': switch_only,
               'installed': [ln for ln in lines if ' installed ' in ln][:2], 'qa': [ln for ln in lines if 'qa-activate' in ln][:2],
               'hud': [ln for ln in lines if ln.startswith('[mp] hud')][:40],
               'load': [ln for ln in lines if ' load ' in ln][:4], 'lines': len(lines)}
    (run.QA / plan['label'] / 'nb-mp-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary)[:1500])
    return 0


def main(argv):
    require(len(argv) == 2 and argv[0] in ('picnic', 'mp', 'check-picnic', 'check-mp'), __doc__)
    mode = argv[0].removeprefix('check-')
    return (picnic if mode == 'picnic' else mp)(argv[1], argv[0].startswith('check-'))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
