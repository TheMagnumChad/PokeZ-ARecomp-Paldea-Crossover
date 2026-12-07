"""Static mh-10 composition probe for W9T stage 5 + W22 rev 3 (W9T_tera.md, "Stage 5", mh-10 merge entry).

Composes mh-09 in memory with two modules swapped (w9t -> W9T_build5/W9T_tera5.c, w22 -> W22_build3/W22_passives3.c)
and runs MH_build's own composition checks, scanner self-test and order gates on the merged runtime/main.c, plus the new
refresh-order gate the mh-10 merge must add. No MH file is edited or written; no compiler, game or lock.
Usage: W9T_mh10_probe.py
"""
from dataclasses import replace
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import MH_build as M  # noqa: E402
import W9T_build5 as w9t5  # noqa: E402
import W22_build3 as w22r3  # noqa: E402

W9T5_SOURCES = ('W9T_build5.py', 'W9T_tera5.c', 'W9T_build4.py', 'W9T_tera4.c', 'W9T_build3.py', 'W9T_build2.py',
                'W9T_build.py')
W22_REV3_SOURCES = ('W22_build3.py', 'W22_passives3.c', 'W22_build2.py', 'W22_passives2.c', 'W22_build.py',
                    'W22_ledger.json')


def modules_mh10():
    modules = M.modules_for('mh-09')
    i = next(i for i, m in enumerate(modules) if m.key == 'w9t')
    modules[i] = replace(modules[i], sources=W9T5_SOURCES, provider=lambda: M.p_w9t(w9t5),
                         declared=lambda: w9t5.fields()['hooked_entries'], symbols=lambda: w9t5.PRIVATE_SYMBOLS,
                         data_envs=w9t5.DATA_ENVS,
                         note='W9 player Tera stage 5: stage 4 + on-field form refresh (0x12ee60 safe point, '
                              '0x3aaf00 observed)')
    i = next(i for i, m in enumerate(modules) if m.key == 'w22')
    modules[i] = replace(modules[i], sources=W22_REV3_SOURCES, provider=lambda: M.p_w9t(w22r3),
                         declared=lambda: w22r3.fields()['hooked_entries'], symbols=lambda: w22r3.PRIVATE_SYMBOLS,
                         data_envs=w22r3.DATA_ENVS,
                         note='W22 rev 3: rev 2 + W9T stage-5 model refresh requests')
    return modules


def refresh_order(main):
    """mh-10 gate: W9T stage 5's link macro precedes W22 rev 3's guard, otherwise W22 compiles the stub (rev3
    model_refresh=0)."""
    marks = {'w9t_refresh': '#define W9T_FORM_REFRESH 1', 'w22_refresh_use': '#if defined(W9T_FORM_REFRESH)'}
    at = {}
    for key, needle in marks.items():
        M.require(main.count(needle) == 1, f'refresh link: {needle!r} is missing or repeated')
        at[key] = main.index(needle)
    M.require(at['w9t_refresh'] < at['w22_refresh_use'],
              f'W22 rev 3 precedes W9T stage 5: its model refresh would compile as the stub: {at}')
    return at


def main():
    original = M.modules_for
    M.modules_for = lambda label=M.BUILD: modules_mh10() if label == 'mh-10' else original(label)
    M.BUILD_LABELS = (*M.BUILD_LABELS, 'mh-10')
    try:
        _, merged, plan = M.prepared('mh-10')
    finally:
        M.modules_for = original
    scan = M.scanner_self_test(merged)
    main_c = merged[M.MAIN].decode('latin-1')
    out = {'w20h_order': M.w20h_order(main_c), 'w22_order': M.w22_order(main_c),
           'serial_order': M.serial_order(main_c), 'refresh_order': refresh_order(main_c)}
    early = M.moved_block(main_c, '#define W22_BUILD_ID ', 'W22_passives3.c', '#define W9T_BUILD_ID ')
    try:
        refresh_order(early)
        raise AssertionError('refresh_order accepted W22 rev 3 ahead of W9T stage 5')
    except ValueError:
        out['refresh_order_probe'] = 'caught'
    for name in ('W9T_tera5.c', 'W22_passives3.c', 'W20H_moves3.c'):
        M.require(main_c.count(M.lf((HERE / name).read_bytes()).decode('latin-1').rstrip('\n')) == 1,
                  f'{name} is not verbatim in the merged main.c')
    for name in ('W9T_tera4.c', 'W22_passives2.c'):
        M.require(M.lf((HERE / name).read_bytes()).decode('latin-1').rstrip('\n') not in main_c,
                  f'mh-10 still carries the replaced {name}')
    for entry in ('0x3aaf00', '0x12ee60'):
        M.require(plan['entries'].get(entry) == ['w9t'], f'{entry} must be exclusive to w9t: {plan["entries"].get(entry)}')
    M.require(sum(owners == ['w9t'] for owners in plan['entries'].values()) == 24, 'W9T must claim 24 exclusive entries')
    M.require(not plan['private_symbols'] or set(plan['private_symbols']) == set(M.prepared_symbols_mh07()),
              'mh-10 added private symbols')
    unit = merged[M.MAIN]
    print(json.dumps({'probe': 'ok', 'label': 'mh-10 (in memory)', 'scanner': scan, 'gates': out,
                      'entries': len(plan['entries']), 'main_c_bytes': len(unit), 'main_c_sha256': M.h(unit),
                      'hooks': {k: v for k, v in plan['hooks'].items() if k in ('w9t', 'w22', 'w20h')}}, indent=1))


if __name__ == '__main__':
    main()
