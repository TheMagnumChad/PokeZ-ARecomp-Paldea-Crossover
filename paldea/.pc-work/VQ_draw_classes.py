"""VQ80: summarise a LARECOMP_DEBUG_FRAME draw log by pass (offline).
Each draw logs '[draw] e|a inst N mode M count C prog vs=.. fs=.. | ...' then '[draw]   vp ... (fs hash H) ... | pass WxH ...'.
Groups draws by (pass WxH, first-draw fs hash of the run of draws in that pass) and prints, per group: draws, total and
max instances, draws with inst > 1 (instanced: grass / flowers / props sets), the top vs/fs programs.
usage: VQ_draw_classes.py RUN_LABEL   (unified-za-qa/<label>/game.log)
"""
import collections
import re
import sys
from pathlib import Path

QA = Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa')
HEAD = re.compile(r'^\[draw\] [ea] inst (\d+) mode \d+ count (\d+) prog vs=([0-9a-f]+) fs=([0-9a-f]+)')
VP = re.compile(r'^\[draw\]   vp .*\(stretch [-0-9.]+, fs hash ([0-9a-f]+)\).*\| pass (\d+)x(\d+)')


def main(label):
    groups, cur, last_pass, first_fs = collections.OrderedDict(), None, None, None
    for ln in (QA / label / 'game.log').read_text(encoding='utf-8', errors='replace').splitlines():
        m = HEAD.match(ln)
        if m:
            cur = (int(m[1]), int(m[2]), m[3], m[4])
            continue
        m = VP.match(ln)
        if m and cur:
            pas = f'{m[2]}x{m[3]}'
            if pas != last_pass:
                last_pass, first_fs = pas, m[1]
            g = groups.setdefault((pas, first_fs), {'draws': 0, 'inst': 0, 'max_inst': 0, 'instanced': 0,
                                                    'progs': collections.Counter()})
            g['draws'] += 1
            g['inst'] += cur[0]
            g['max_inst'] = max(g['max_inst'], cur[0])
            g['instanced'] += cur[0] > 1
            g['progs'][(cur[2], cur[3])] += 1
            cur = None
        elif ln.startswith('[pass] '):
            last_pass = None
    for (pas, fs), g in groups.items():
        top = ', '.join(f'vs {v[:8]} fs {f[:8]} x{n}' for (v, f), n in g['progs'].most_common(4))
        print(f'pass {pas} first-fs {fs[:8]}: {g["draws"]} draws, {g["instanced"]} instanced, inst total {g["inst"]} '
              f'max {g["max_inst"]} | {top}')


if __name__ == '__main__':
    main(sys.argv[1])
