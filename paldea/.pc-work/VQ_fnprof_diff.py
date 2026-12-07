"""VQ32: differential function profile of two finished runs (offline): functions called in only one of them, and the
[x0] per-entry log (LARECOMP_FNPROF_X0) grouped by function, argument and caller.

usage: VQ_fnprof_diff.py ACTING_LABEL NON_ACTING_LABEL [MORE_NON_ACTING...]   (run dirs under unified-za-qa)
"""
import collections
import re
import sys
from pathlib import Path

QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')


def prof(label):
    out = {}
    for line in (QA / label / 'fnprof.txt').read_text(encoding='utf-8', errors='replace').splitlines():
        f = line.split()
        if len(f) >= 2:
            out[int(f[0], 16)] = int(f[1])
    return out


def x0_lines(label):
    rx = re.compile(r'^\[x0\] f(\d+) ([0-9a-f]+) x0 ([0-9a-f]+) lr ([0-9a-f]+)', re.M)
    return [m.groups() for m in rx.finditer((QA / label / 'game.log').read_text(encoding='utf-8', errors='replace'))]


def main(acting, *others):
    a = prof(acting)
    o = [prof(x) for x in others]
    only_a = sorted(((n, f) for f, n in a.items() if all(f not in p for p in o)), reverse=True)
    only_o = sorted(((min(p[f] for p in o), f) for f in o[0] if all(f in p for p in o) and f not in a), reverse=True)
    print(f'{acting}: {len(a)} functions; ' + ', '.join(f'{x}: {len(p)}' for x, p in zip(others, o)))
    print(f'only in {acting} (acting): {len(only_a)}; top:', [(hex(f), n) for n, f in only_a[:25]])
    print(f'only in {"+".join(others)} (non-acting): {len(only_o)}; top:', [(hex(f), n) for n, f in only_o[:25]])
    for label in (acting, *others):
        rows = x0_lines(label)
        g = collections.Counter((fn, x0, lr) for _, fn, x0, lr in rows)
        first = min((int(f) for f, *_ in rows), default=None)
        print(f'[x0] {label}: {len(rows)} entries, first f{first}:', [(fn, x0, lr, n) for (fn, x0, lr), n in g.most_common(12)])


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
