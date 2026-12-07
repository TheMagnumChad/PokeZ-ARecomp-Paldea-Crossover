"""XS_compose with the epilogue: stack top XS_epilogue (xs-epilogue-01) and CROSSOVER_PATH_STARFALL_DONE in rule 1.
    python -B XS_compose2.py <spec.json> [--with <layer> ...]"""
import sys

import XS_compose as X

X.STAGES = {**X.STAGES, 'XS_epilogue': 'xs-epilogue-01'}
X.CLEARS = X.CLEARS + ['CROSSOVER_PATH_STARFALL_DONE']
X.RUSH = X.RUSH + [f'FEVT_UT_{b}_RUSH_TIMER' for b in ('SEGIN', 'SCHEDAR', 'NAVI', 'RUCHBAH', 'CAPH')]  # XA     # counted with the clears: must be registered once

if __name__ == '__main__':
    args = sys.argv[1:]
    problems, notes = X.check(args[0], args[2:] if args[1:2] == ['--with'] else [])
    print('\n'.join(notes + [f'FAIL {p}' for p in problems]))
    print('PASS' if not problems else f'{len(problems)} problem(s)')
    sys.exit(1 if problems else 0)
