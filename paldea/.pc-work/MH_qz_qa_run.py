"""Private QA replay for mh-42's synthetic party egg."""
import argparse
import json
from pathlib import Path
import re

import MH_module_run as run
from QZ_build import ENV, LABEL


QA_ENV = {'LARECOMP_HJ_PICNIC': '1', 'LARECOMP_HJ_EGG': '1', ENV: 'qa',
          'LARECOMP_QZ_QA_EGGS': '1', 'LARECOMP_QZ_QA_CYCLES': '2', 'LARECOMP_QZ_QA_PER': '8'}
EXPECTED = (
    r'\[qz\] installed 1 mode=qa hooks=1/1 steps=8 step_m=\d+\.\d+ hatch=stub party=synthetic',
    r'\[qz\] egg adopt ec=51a00001 qa cycles=2',
    r'\[qz\] cycle slot=0 species=1 left=1/2 per=8',
    r'\[qz\] cycle slot=0 species=1 left=0/2 per=8',
    r'\[qz\] cycle slot=0 species=1 left=0/2 -> ready',
    r'\[qz\] hatch ready slot=0 species=1 form=0 ec=51a00001 mode=stub',
)


def check_log(log):
    events = [line for line in log.splitlines() if line.startswith(
        ('[qz] installed ', '[qz] egg adopt ', '[qz] cycle ', '[qz] hatch ready '))]
    run.require(len(events) == len(EXPECTED) and
                all(re.fullmatch(pattern, line) for pattern, line in zip(EXPECTED, events)),
                f'Expected two cycles and one hatch request after adoption. Saw {events}')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('control', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    plan = json.loads(args.control.read_bytes())
    label = plan['label']
    run.require(re.fullmatch(r'qz-qa-steps-[0-9]{2}[a-z]?', label), 'Expected a fresh QZ QA label')
    output = run.QA / label
    run.require(not output.exists() and not (run.PRIVATE / 'runs' / label).exists(), f'{label} already used')
    seed = run.QA / plan['qa_save_seed'] / 'save/save_0/main'
    run.require(seed.is_file(), 'Retained private walk seed missing')
    if args.check:
        print(f'{label}: private walk fixture ready for za-{LABEL}')
        return 0

    before = run.digest(seed)
    run.HOST_JOB, run.HOST_DIR = LABEL, f'za-{LABEL}'
    status = run.runner(QA_ENV)['main'](args.control)
    if status:
        return status
    check_log((output / 'game.log').read_text(encoding='utf-8', errors='replace'))
    save = output / 'save/save_0'
    run.require(before == run.digest(seed) == run.digest(save / 'main'), 'QA walk changed a save')
    run.require(not list(save.glob('main.qzx*')), 'Synthetic QA wrote a QZ sidecar')
    print(f'{label}: two cycles and one stub request; private save unchanged')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
