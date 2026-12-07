"""TB: Lumiose regression gate for a promoted MH host label (W15).

TB_lumiose_regress.py mh-45            emit specs for za-mh-45: mh-lum-play-45 / mh-lum-cont-45 (+ MH_TB_SUFFIX letters)
TB_lumiose_regress.py mh-45 --mode check|play|continue   static check / native legs (lead slot only)

Route: the verified AV Lumiose route (fresh Continue on the post-game private seed lumiose-open-01, Hotel Z exit,
street walk, menu/Boxes/Pokedex/map, Wild Zone stock encounter + catch, manual Save; then re-Continue, Boxes, cafe travel),
plus a PROVISIONAL tail per leg (bag, stock NPC talk; mount only with --with-ride, since stock Z-A Lumiose may have none).
Provisional inputs are observation steps: they are captured and reviewed, never assumed to land on the target UI.
Assertions: MH boot-gate line, no forbidden module-install lines (MH_smoke.log_checks), technical AV checks; the run
writes runs/<label>/TB_result.json on success, which W21_host.regress_ok requires for promotion.
Capture windows are <= 1400 frames apart in both legs; the AV runner caps at 18 captures and stop_frame 17200.
"""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

WINDOW = 1400
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
KEYED = {'play': [4810, 9190, 12730, 14460], 'continue': [850, 3070, 4390, 8660]}
# Provisional tails, appended after the verified AV route (button names follow AV conventions).
BAG = ('PLUS:10', 'A:10', 'B:10', 'B:10')
NPC = ('STICK_UP:48', 'A:10', 'A:10', 'B:10')
RIDE = ('ZR:10', 'STICK_UP:120', 'ZR:10')
STEP = 200


def job_number(job):
    m = re.fullmatch(r'mh-(\d+)', job)
    if not m:
        raise ValueError(f'{job} is not an mh-NN host label')
    return m[1]


def labels(job, suffix=''):
    n = job_number(job) + suffix
    if job in ('mh-68', 'mh-69'):
        return {'play': f'mh-lp-{n}', 'continue': f'mh-lc-{n}'}
    return {'play': f'mh-lum-play-{n}', 'continue': f'mh-lum-cont-{n}'}


def extend(leg, base, with_ride):
    """Return a leg with the provisional tail appended and capture windows <= WINDOW."""
    out = deepcopy(base)
    events = out['input'].split(',')
    t = base['stop_frame'] + 100
    marks = []
    steps = list(BAG)
    if leg == 'play':
        steps += NPC
        if with_ride:
            steps += RIDE
    for step in steps:
        events.append(f'{t}:{step}')
        marks.append(t + 60)
        t += STEP + (int(step.split(':')[1]) if step.startswith('STICK') else 0)
    stop = t + 300
    want = set(KEYED[leg]) | set(marks[-4:]) | {stop - 40}
    caps = {f for f in want if 0 < f < stop - 1}
    ordered = sorted(caps | {0})
    fill = set()
    for a, b in zip(ordered, ordered[1:] + [stop]):
        while b - a > WINDOW:
            a += WINDOW - 100
            fill.add(a)
    out['input'], out['stop_frame'] = ','.join(events), stop
    out['capture_frames'] = sorted(caps | fill)
    return out


def build_cases(base_cases, job, lab, with_ride=False):
    """base_cases is MH_smoke.cases(pin, job, lab); only the two legs change."""
    out = deepcopy(base_cases)
    for leg in ('play', 'continue'):
        out[leg] = extend(leg, base_cases[leg], with_ride)
        out[leg]['label'] = lab[leg]
    out['continue']['qa_save_seed'] = lab['play']
    check_shape(out)
    return out


def check_shape(c):
    for leg in ('play', 'continue'):
        caps, stop = c[leg]['capture_frames'], c[leg]['stop_frame']
        assert len(caps) <= 18 and stop <= 17200, (leg, len(caps), stop)
        pts = [0] + caps + [stop]
        assert all(b - a <= WINDOW for a, b in zip(pts, pts[1:])), f'{leg} capture window over {WINDOW}'


def route_sha(c):
    return sha256(json.dumps([c['play'], c['continue']], sort_keys=True).encode()).hexdigest()


def specs(job, suffix='', with_ride=False, build_run=None):
    lab = labels(job, suffix)
    env = {'PYTHONIOENCODING': 'utf-8'}
    if suffix:
        env['MH_TB_SUFFIX'] = suffix
    if with_ride:
        env['MH_TB_RIDE'] = '1'
    here = str(HERE).replace('\\', '/')
    out = {}
    for leg, text in (('play', 'fresh Continue on lumiose-open-01 (post-game private copy), Hotel Z exit, street walk, '
                       'menu/Boxes/Pokedex/map, stock Wild Zone encounter + catch, manual Save, then provisional bag + stock NPC talk'),
                      ('continue', 'fresh Continue on the play Save, Boxes show the catch, cafe travel, then provisional bag')):
        label = lab[leg]
        out[label] = {
            'label': label,
            'purpose': (f'TB Lumiose regression gate ({leg} leg) for host za-{job}: {text}. Modules OFF like the MH smoke; '
                        f'boot gate must report 0 switches. Captures <= {WINDOW} frames apart; success writes '
                        f'runs/{label}/TB_result.json, which W21 promotion requires. Hidden, muted, private save copy.'),
            'cwd': here,
            'timeout_seconds': 1050,
            'command': [PY, '-B', f'{here}/TB_lumiose_regress.py', job, '--mode', leg]
                       + (['--build-run', build_run] if build_run is not None else []),
            'env': env}
    return out


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('job')
    cli.add_argument('--mode', choices=('gen', 'check', 'play', 'continue'), default='gen')
    cli.add_argument('--build-run', help='slot label containing the successful host build release record')
    cli.add_argument('--with-ride', action='store_true')
    cli.add_argument('--outdir', default=str(HERE))
    args = cli.parse_args()
    job = args.job
    suffix = os.environ.get('MH_TB_SUFFIX', '')
    with_ride = args.with_ride or os.environ.get('MH_TB_RIDE') == '1'
    job_number(job)
    if args.mode == 'gen':
        written = []
        for label, body in specs(job, suffix, with_ride, args.build_run).items():
            path = Path(args.outdir) / f'TB_{label}-spec.json'
            if path.exists():
                raise SystemExit(f'{path.name} exists; use MH_TB_SUFFIX for a fresh label')
            path.write_text(json.dumps(body, indent=2) + '\n', encoding='utf-8')
            written.append(str(path))
        print('\n'.join(written))
        return 0
    import MH_smoke as smoke
    av = smoke.av
    lab = labels(job, suffix)
    pin = smoke.host_pin(job, args.build_run)
    c = build_cases(smoke.cases(pin, job, lab, args.build_run), job, lab, with_ride)
    _, stamp = smoke.stamp_of(c)
    if args.mode == 'check':
        for label in lab.values():
            smoke.require(not (av.QA / label).exists() and not (av.PRIVATE / 'runs' / label).exists(), f'{label} in use')
        print(json.dumps({'static_check': 'passed', 'route_sha256': route_sha(c), 'stack_stamp': stamp, 'labels': lab}))
        return 0
    smoke.require(pin is not None, f'Build {job} before the Lumiose regression')
    code = av.native_run(c, args.mode, stamp)
    if code:
        return code
    label = lab[args.mode]
    checks = smoke.log_checks(label, job)
    result = {'build': job, 'leg': args.mode, 'label': label, 'route_sha256': route_sha(c), 'stack_stamp': stamp, **checks}
    (av.PRIVATE / 'runs' / label / 'TB_result.json').write_text(json.dumps(result), encoding='utf-8')
    print(json.dumps({'tb_lumiose': args.mode, **result}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
