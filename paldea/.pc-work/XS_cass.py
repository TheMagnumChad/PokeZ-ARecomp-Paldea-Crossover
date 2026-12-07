"""XS: Cassiopeia's base-clear calls and League Points as one-shot beats on the Starmobile result rows.

SV: team_0030/0050/0070/0090/0110 is the phone call after the 1st..5th base clear (by count, any order). Line variants
02/04/05 are per leader: a Giacomo, b Atticus, c Ortega, d Mela, e Eri. system_02 is "You earned N LP!" after
ADD_MONEY(1, N) (5,000 / 6,000 / 7,000 / 10,000 / 20,000).

Port (stand-in, no phone UI): on the first-clear branch of each kind-20 `spn_pld_star_<base>_01` row, the count is the
number of other clears already on, so the branch is split into copies by the other four clears (XS_starfall_flags
already put the "other four on" copy first). Each copy says the call text as narrator ('none' speaker, TZ bank
`pld_tz`, labels registered by XS_finale_b) and sets PLD_XS_LP_CLEAR<n>. LP ruling (JN_house_hang.md, UR_merge.md):
LP is its own currency in UR's save ledger (main.lpx), credited once per story flag; UR_lp.c credits only
PLD_TZ_LP_0210 today, so the five flags need UR's grant table (vx-starfall-host.md).

    python -B XS_cass.py check | stage        (stage: private/xs-cass-01 from xs-starfall-flags-01's boss rows)
"""
import copy
import hashlib
import itertools
import json
import sys
from pathlib import Path

import XS_starfall_flags as XF

OUT = XF.PRIVATE / 'xs-cass-01'
LETTER = {'AKU': 'a', 'DOKU': 'b', 'FAIRY': 'c', 'HONOO': 'd', 'KAKUTOU': 'e'}
CALLS = {1: 'team_0030', 2: 'team_0050', 3: 'team_0070', 4: 'team_0090', 5: 'team_0110'}
LP = {1: 5000, 2: 6000, 3: 7000, 4: 10000, 5: 20000}
LP_FLAGS = {n: f'PLD_XS_LP_CLEAR{n}' for n in LP}
BANK = 'pld_tz'


def lines(n, crew):
    """Two messages: the shared opener, then the leader-specific call ending with the LP line (SV script order)."""
    ev, x = CALLS[n], LETTER[crew]
    return [[f'{ev}_cassiopeia_01'],
            [f'{ev}_cassiopeia_02{x}', f'{ev}_cassiopeia_03', f'{ev}_cassiopeia_04{x}', f'{ev}_cassiopeia_05{x}',
             f'{ev}_cassiopeia_06', f'{ev}_system_02']]


def all_lines():
    return [g for n in LP for c in LETTER for g in lines(n, c)]


def key(labels):
    return 'msg_pld_tz_' + labels[0] + (f'__p{len(labels)}' if len(labels) > 1 else '')   # TZ_open.Bank.msg


def beat(n, crew):
    return [{'code': 3, 'params': ['none', BANK, key(g), '1']} for g in lines(n, crew)] + [XF.setf(LP_FLAGS[n])]


def patch(rows):
    """Expects XS_starfall_flags' boss recipes already applied. Beats go on the first row per key only (PG and DG
    both carry one; whichever fires, the call must not repeat)."""
    from DG_mirror_writers import STAR_BOSSES
    out = copy.deepcopy(rows)
    clears = {flag.split('_')[3]: (k, flag) for k, flag in STAR_BOSSES.items()}
    for crew in XF.CREW_ORDER:
        boss, clear = clears[crew]
        others = [f for c, (_, f) in clears.items() if c != crew]
        row = next((r for r in out if r['kind'] == 20 and (r['params'] or []) == [boss]), None)
        if row is None:
            raise ValueError(f'{boss}: no kind-20 row')
        own = [XF.cond(clear, False)]
        five, = [i for i, b in enumerate(row['branches']) if b['conds'] == own + [XF.cond(f, True) for f in others]]
        first, = [i for i, b in enumerate(row['branches']) if b['conds'] == own]
        row['branches'][five]['cmds'][0] += beat(5, crew)
        base = row['branches'][first]
        copies = []
        for states in itertools.product((True, False), repeat=4):
            if all(states):
                continue          # caught by the fifth-clear branch above it
            b = copy.deepcopy(base)
            b['conds'] = own + [XF.cond(f, s) for f, s in zip(others, states)]
            b['cmds'][0] += beat(1 + sum(states), crew)
            copies.append(b)
        row['branches'][first:first + 1] = copies
    return out


def check():
    assert len({key(g) for g in all_lines()}) == len({tuple(g) for g in all_lines()}), 'text key collision'
    import W6C_trigger as trigger
    rows = trigger.rows((XF.OUT / 'romfs' / XF.BOSS_REL).read_bytes())
    new = patch(rows)
    for crew in XF.CREW_ORDER:       # every count 1..5 reachable exactly once per boss row, branches exclusive
        boss = next(r for r in new if r['kind'] == 20 and r['params'][0].endswith(f'{dict(AKU="segin", HONOO="schedar", DOKU="navi", FAIRY="ruchbah", KAKUTOU="caph")[crew]}_01'))
        got = [c['params'][0] for b in boss['branches'] for c in b['cmds'][0] if c['code'] == 8 and c['params'][0] in LP_FLAGS.values()]
        assert sorted(set(got)) == sorted(LP_FLAGS.values()) and len(got) == 16, (crew, len(got))
    return rows, new


def stage():
    import W6C_trigger as trigger
    from UT_team_star import replace_rows
    rows, new = check()
    src = XF.OUT / 'romfs' / XF.BOSS_REL
    raw = src.read_bytes()
    out = replace_rows(raw, {i: r for i, r in enumerate(new) if r != rows[i]})
    assert trigger.rows(out) == new
    target = OUT / 'romfs' / XF.BOSS_REL
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(out)
    doc = dict(layer=OUT.name, mounted=False, native_verified=False, source=str(src),
               source_sha256=hashlib.sha256(raw).hexdigest(), sha256=hashlib.sha256(out).hexdigest(),
               changed=sum(a != b for a, b in zip(rows, new)), lp=LP, lp_flags=LP_FLAGS, bank=BANK,
               labels=all_lines(), speaker='none (narrator; stand-in for the phone call)',
               needs=['xs-finale-02 bank pld_tz (labels) and flag table (LP flags)',
                      'UR ledger grant table for PLD_XS_LP_CLEAR1..5 (host)'])
    (OUT / 'manifest.json').write_text(json.dumps(doc, indent=1), encoding='utf-8')
    print(f'{OUT.name}: {doc["changed"]} boss rows changed, {len(all_lines())} messages, LP flags {len(LP_FLAGS)}')


if __name__ == '__main__':
    {'check': lambda: print('XS_cass check OK', len(check()[1])), 'stage': stage}[sys.argv[1]]()
