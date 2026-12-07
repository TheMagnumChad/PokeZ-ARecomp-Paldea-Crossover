"""Use the existing TJ fixture with a fresh, independently named QA run."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import TJ_run as tj


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--fixture', choices=tuple(tj.EXPECT), required=True)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('plan', type=Path)
    args = cli.parse_args()
    plan = json.loads(args.plan.read_bytes())
    label = plan['label']
    if label in tj.EXPECT or plan != tj.control(label):
        raise ValueError('TY needs a fresh TJ run label and the exact control plan')
    if args.check:
        print(f'TJ control {label} matches fixture {args.fixture}')
        return 0
    with patch.dict(tj.EXPECT, {label: tj.EXPECT[args.fixture]}):
        return tj.run(args.plan)


if __name__ == '__main__':
    raise SystemExit(main())
