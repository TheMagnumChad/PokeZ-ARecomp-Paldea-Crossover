"""Run a pinned KT ESP control. Only the lead may use --run."""
import argparse
import re
import sys
import types
from pathlib import Path

import MH_module_run as host
import W25b_run as b2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--run', action='store_true')
    parser.add_argument('control', type=Path)
    args = parser.parse_args()
    plan = b2._route(args.control)
    host.HOST_JOB, host.HOST_DIR = 'mh-26', 'za-mh-26'
    module, env, prefix = host.module_of(plan)
    if args.check:
        b2.R.dry_check(args.control)
        return 0

    shim = types.ModuleType('run_unified_za_qa')
    shim.__dict__.update(host.runner(env))
    sys.modules[shim.__name__] = shim
    status = b2.R.run(args.control)
    host.log_checks(module, env, prefix, plan['label'])
    log = (host.QA / plan['label'] / 'game.log').read_text(encoding='utf-8', errors='replace')
    expect_index, expect_verdict = plan['kt_judge']
    actual = re.findall(r'\[w25t3\] (attempt|verdict) r=1 (?:index=)?(\w+)', log)
    if actual != [('attempt', str(expect_index)), ('verdict', expect_verdict)]:
        raise ValueError(f'Unexpected round-one attempt/verdict: {actual}')
    return status


if __name__ == '__main__':
    raise SystemExit(main())
