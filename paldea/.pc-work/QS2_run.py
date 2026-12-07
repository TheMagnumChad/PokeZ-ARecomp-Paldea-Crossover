"""QS2 runner (2026-12-02): hidden SV-picnic egg-basket plans on za-mh-24 or za-mh-44 (static-written; the lead runs them).

  QS2_run.py picnic <plan>          NB_run.picnic with the QS2 differences: qa_save_seed may be a QS2_seed.py party seed
                                    (qs2-seed-*-a01), and the env must carry the HJ3 egg switch (LARECOMP_HJ_EGG=1|qa|trace,
                                    LARECOMP_HJ3_QA_PAIR=0..2 for qa) and LARECOMP_HJ_PICNIC=1.
                                    Use HJ_MH_HOST=mh-44 with LARECOMP_RB_EGG_PARTY=1.
  QS2_run.py check-picnic <plan>    static: plan rules only, no game.

Lead slot only (ordinary lock, hidden, muted, private save copy). Same HJ control override pattern as NB_run.py; it edits
no other runner.
"""
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import NB_run as nb  # noqa: E402

LABEL = r'qs2-egg-[a-z0-9-]{1,20}'
SEED = r'qs2-seed-(free|full)-a01'
EGG_ENV = {'LARECOMP_HJ_EGG': {'1', 'qa', 'trace'}, 'LARECOMP_HJ3_QA_PAIR': {'0', '1', '2'}}


def require(ok, message):
    if not ok:
        raise SystemExit(f'QS2_run: {message}')


def env_ok(env, strict):
    """The spec env (checked statically) or the process env (before a run)."""
    for key, allowed in EGG_ENV.items():
        require(key not in env or env[key] in allowed, f'{key}={env.get(key)} not allowed')
    if strict:
        require(env.get('LARECOMP_HJ_EGG') in EGG_ENV['LARECOMP_HJ_EGG'], 'LARECOMP_HJ_EGG=1|qa|trace required')
        require(env.get('LARECOMP_HJ_EGG') != 'qa' or env.get('LARECOMP_HJ3_QA_PAIR') in EGG_ENV['LARECOMP_HJ3_QA_PAIR'],
                'LARECOMP_HJ_EGG=qa needs LARECOMP_HJ3_QA_PAIR=0..2')
        host = env.get('HJ_MH_HOST')
        rb = env.get('LARECOMP_RB_EGG_PARTY')
        require(env.get('LARECOMP_HJ_PICNIC') == '1' and host in ('mh-24', 'mh-44'),
                'LARECOMP_HJ_PICNIC=1 and HJ_MH_HOST=mh-24 or mh-44 required')
        if host == 'mh-44':
            require(rb == '1' and env['LARECOMP_HJ_EGG'] in ('1', 'qa'),
                    'mh-44 requires LARECOMP_RB_EGG_PARTY=1 and LARECOMP_HJ_EGG=1 or qa')
        else:
            require(not rb, 'LARECOMP_RB_EGG_PARTY requires mh-44')


def picnic(path, check):
    import HJ_p1_scene as hj
    plan = nb.load(path)
    base = hj.control('host', hj.sealed()[1])
    nb.frames_ok(plan)
    require(set(plan) == set(base), f'plan keys differ from HJ control: {sorted(set(plan) ^ set(base))}')
    require(re.fullmatch(LABEL, plan['label']), 'label must be qs2-egg-...')
    require(not (hj.QA / plan['label']).exists(), f'{plan["label"]} already used')
    base[hj.LAYER]['travel_position'] = list(hj.ARRIVAL)
    for key in ('trace_reads', hj.LAYER):
        require(plan[key] == base[key], f'{key} must equal the HJ host control')
    seed = plan['qa_save_seed']
    require(re.fullmatch(SEED, seed) and (hj.QA / seed / 'save/save_0/main').exists(), f'qa_save_seed {seed} not staged (QS2_seed.py stage)')
    env_ok(os.environ, strict=not check)
    if check:
        print(json.dumps({'qs2_run_check': 'picnic ok', 'label': plan['label'], 'frames': len(plan['capture_frames'])}))
        return 0
    original = hj.control

    def control(mode, stamp):
        return {**original(mode, stamp), 'label': plan['label'], 'stop_frame': plan['stop_frame'],
                'capture_frames': plan['capture_frames'], 'input': plan['input'], 'qa_save_seed': seed}
    hj.control = control
    hj.LABELS = {**hj.LABELS, 'host': plan['label']}
    switches = ('LARECOMP_HJ_PICNIC', *EGG_ENV, 'LARECOMP_RB_EGG_PARTY')
    hj.HOST_ENV = {**hj.HOST_ENV, **{key: os.environ[key] for key in switches if key in os.environ}}
    status = hj.run(Path(path))
    if status:
        return status
    log = hj.QA / plan['label'] / 'game.log'
    lines = log.read_text(encoding='utf-8', errors='replace').splitlines() if log.exists() else []
    hj3 = [ln for ln in lines if ln.startswith('[hj3]')]
    rb = [ln for ln in lines if ln.startswith('[rb]')]
    keep = [ln[:200] for ln in hj3 if any(k in ln for k in ('installed', 'party', 'pair', 'roll', 'egg', 'take', 'lost', 'basket'))]
    summary = {'qs2_egg': plan['label'], 'hj3_lines': len(hj3), 'key': keep[:40]}
    if os.environ.get('HJ_MH_HOST') == 'mh-44':
        summary['rb'] = [ln[:200] for ln in rb[:40]]
    (hj.QA / plan['label'] / 'qs2-run.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary)[:1500])
    return 0


def main(argv):
    require(len(argv) == 2 and argv[0] in ('picnic', 'check-picnic'), __doc__)
    return picnic(argv[1], argv[0].startswith('check-'))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
