"""Lead-only CC staging and five independent private horizon legs."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LAYERS = ('lod', 'water', 'clod', 'detail', 'wmat')


def stage():
    import W4V_layers as layers
    from W4L_seams import AREA, verify_composed

    prepared = layers.stage(AREA, LAYERS)
    failed = {key: row['error'] for key, row in prepared.items() if 'error' in row}
    if failed:
        raise SystemExit(json.dumps(failed))
    result = layers.compose(AREA, LAYERS)
    print(json.dumps({'compose': result, 'verified': verify_composed()}))


def read_legs(plan):
    legs = json.loads(plan.read_bytes())['legs']
    if len(legs) != 5 or len({row['label'] for row in legs}) != len(legs):
        raise ValueError('CC expects five independent QA labels')
    if sum(len(row['capture_frames']) for row in legs) > 18:
        raise ValueError('CC exceeds 18 captures across five legs')
    if any(row['w4_area_ingredient']['area'] != 'p1_wrlv' for row in legs):
        raise ValueError('Each CC leg must mount the composed Paldea area')
    return legs


def lint(plan):
    from BF_spec_lint import check_qa

    errors = []
    for row in read_legs(plan):
        problems, warnings = [], []
        check_qa(row, 'run_w4_lead_qa.py', [], HERE, os.environ, problems, warnings)
        errors.extend(problems)
        for line in problems + warnings:
            print(f'{row["label"]} {line}')
    if not errors:
        print('All five CC native controls passed BF QA validation')
    return bool(errors)


def run(plan):
    from W4L_seams import AREA, verify_composed
    from W4V_layers import STAGING

    if lint(plan):
        raise SystemExit('CC native controls failed preflight')
    manifest = json.loads((STAGING / 'p1_wrlv/overlay/overlay-manifest.json').read_bytes())
    layers = manifest['w4v']
    if (layers['base_area'] != AREA or not set(LAYERS) <= set(layers['layers'])
            or layers['plans']['water']['mode']['lod'] != 'resident'
            or layers['plans']['clod']['mode']['level'] != 'streamed'):
        raise SystemExit('Stage the complete CC visual stack before running the native check')
    print(json.dumps(verify_composed()), flush=True)
    private = STAGING / AREA / 'w4v/lod/horizon-controls'
    private.mkdir(parents=True, exist_ok=True)
    for leg in read_legs(plan):
        control = private / (leg['label'] + '.json')
        control.write_text(json.dumps(leg, indent=2))
        result = subprocess.run([sys.executable, '-B', str(HERE / 'CI_run_mesagoza.py'), str(control)], cwd=HERE,
                                check=False)
        if result.returncode:
            raise SystemExit(f'{leg["label"]} native control exited {result.returncode}')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'lint', 'run'))
    parser.add_argument('plan', type=Path, nargs='?')
    args = parser.parse_args()
    if args.mode == 'stage':
        stage()
    elif args.mode == 'lint':
        raise SystemExit(int(lint(args.plan)))
    else:
        run(args.plan)


if __name__ == '__main__':
    main()
