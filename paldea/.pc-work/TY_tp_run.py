"""Run the NS house lip-sync replays against the merged TP2 host."""
import argparse
from functools import partial
import json
from pathlib import Path
from unittest.mock import patch

import NS_house as ns

HOST = 'mh-59'
KEY = 'tp-lipsync'
ENV = 'LARECOMP_TP_LIPSYNC'


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('plan', type=Path)
    cli.add_argument('--dry-check', action='store_true')
    args = cli.parse_args()
    plan = json.loads(args.plan.read_bytes())
    ns.require(plan['w6c_ingredient']['trainers'] == 'stand-in', 'NS covers the stand-in variant only')
    ns.require(plan['fo_host']['module'] == KEY and plan['fo_host']['layers'] == {'w6c_ingredient': 'NS_house'},
               'TP2 replays need the NS house layer')
    module_runner = ns.mh17()
    runner = module_runner.run
    checks = partial(runner.log_checks, install_prefix=f'[tp] installed mode={plan["fo_host"]["env"][ENV]} rev=tp2 ')

    def readout(_module, label):
        lines = (runner.QA / label / 'game.log').read_text(encoding='utf-8', errors='replace').splitlines()
        installed = next(line for line in lines if line.startswith('[tp] installed mode='))
        runner.require(installed.endswith(' int=1 feed=1 start=1 tick=1 glyph=1'), 'TP2 needs all five routes')
        return {'talk': [line for line in lines if line.startswith('[tp] talk ')][:12]}

    argv = [str(args.plan)]
    if args.dry_check:
        print(json.dumps(ns.dry_check(plan)))
        argv.insert(0, '--check')
    with (
        patch.multiple(runner, HOST_JOB=HOST, HOST_DIR=f'za-{HOST}',
                       host_pin=module_runner.GENERIC_HOST_PIN, log_checks=checks),
        patch.dict(runner.INSTALL_LINES, {KEY: r'\[tp\] installed'}),
        patch.dict(runner.VALUES, {ENV: {'trace', 'on'}}),
        patch.dict(module_runner.MODULES, {KEY: '[tp]'}),
        patch.object(module_runner, 'readout', readout),
    ):
        return module_runner.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
