"""JE: Mom's two recipe gifts (IF_recipe_picker.md §9.2), as a new stage over the EK5 opening. Static only.

  JE_mom_stage.py            build in memory, check, print a summary
  JE_mom_stage.py --stage    write private/ek5-mom-tf21 once (refuses an existing stage)
  JE_mom_stage.py --check    rebuild, compare every staged byte, run the static checks and FO_refcheck

The stage is the whole EK5 stage (same mod name 'ek5', so it replaces it) with these differences:
  * downstairs Mom's talk row: the gift branches of Violet main.blua, then the old line;
  * bank script/pld_ek gains the six a_t01_i02 gift lines from SV's script/a_t01_i01.
No flag row is added: FEVT_MOTHER_NORMAL_RECIPE_ADD_END and FEVT_MOTHER_MASTER_RECIPE_ADD_END are already in the
AJ 1,892-row prefix of every W7 table (so no host row count changes). `use()` points EK5_stage (and so EK5_run) at
this stage.
"""
from itertools import combinations
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ.setdefault('W6_TALK', 'tf21')                # the current rollout (IE)

import DD_progress_flags as progress  # noqa: E402
import EK5_stage as ek  # noqa: E402
import W6C_trigger as T  # noqa: E402
from W7_sv_registration import rows as flag_rows  # noqa: E402

NORMAL = 'FEVT_MOTHER_NORMAL_RECIPE_ADD_END'
MASTER = 'FEVT_MOTHER_MASTER_RECIPE_ADD_END'
CLEAR = 'FSYS_SCENARIO_GAME_CLEAR'
BADGES = progress.BADGES
NEEDED = 3
SOURCE = 'script/a_t01_i01'
FIRST_GIFT = ('mama_01_01', 'system_01', 'mama_01_02')
LATE_GIFT = ('mama_02_01', 'system_02', 'mama_02_02')
BOTH_GIFTS = ('mama_02_01', 'system_01', 'system_02', 'mama_02_02')
TALK_BANK = ek.BANK

_base_stage, _base_rows, _base_flags = ek.STAGE, ek.map_rows, ek.flags
STAGE = ek.w.SV_SOURCE.workspace(ek.w.PRIVATE / ('ek5-mom-tf21' if ek.TF21 else 'ek5-mom'))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def mom_branches(bank, old):
    """First matching branch wins. `old` is the EK5 row's single `always` branch."""
    def gift(conds, labels, *flags):
        say = ek.cmd(3, ek.MOM, TALK_BANK, bank.msg(*(f'a_t01_i02_{x}' for x in labels)), '1')
        return ek.branch(conds, say, *(ek.setflag(f) for f in flags))

    out = [gift([ek.on(CLEAR), ek.off(MASTER), ek.off(NORMAL)], BOTH_GIFTS, NORMAL, MASTER),
           gift([ek.on(CLEAR), ek.off(MASTER)], LATE_GIFT, MASTER)]
    out += [gift([ek.off(NORMAL), *(ek.on(f) for f in trio)], FIRST_GIFT, NORMAL)
            for trio in combinations(BADGES, NEEDED)]
    return out + [old]


def map_rows(bank, sv_gate):
    talk, results = _base_rows(bank, sv_gate)
    mom, = (r for r in talk if r['params'] == [ek.MOM])
    old, = mom['branches']
    require(old['conds'] == [ek.always()], 'EK5 Mom row changed')
    mom['branches'] = mom_branches(bank, old)
    return talk, results


def flags():
    body = _base_flags()
    names = flag_rows(body)[1]
    for name in (NORMAL, MASTER, CLEAR, *BADGES):
        require(names.count(name) == 1, f'W7 table lacks {name}')
    return body


def use():
    ek.map_rows, ek.flags = map_rows, flags
    if SOURCE not in ek.Bank.SOURCES:
        ek.Bank.SOURCES = ek.Bank.SOURCES + (SOURCE,)
    ek.STAGE = STAGE
    ek.OVERLAY = STAGE / 'overlay'
    ek.ROMFS = ek.OVERLAY / 'mods' / ek.MOD / 'romfs'


def runs(branch, state):
    """Groups AND; a group of one condition is that condition."""
    for group in branch['conds']:
        cond, = group
        if cond['name'] != 'force_condition' and (cond['params'][0] in state) != (cond['op'] == 1):
            return False
    return True


def talk(branches, state):
    """One talk: (message key, flags it sets)."""
    first = next(b for b in branches if runs(b, state))
    commands, = first['cmds']
    say, *sets = commands
    return say['params'][2], {c['params'][0] for c in sets}


def check_rows(branches):
    """Every badge/clear/gift state against SV's order."""
    require(len(branches) == 2 + 56 + 1, 'branch count')
    count = 0
    for mask in range(256):
        held = {f for i, f in enumerate(BADGES) if mask >> i & 1}
        for clear in (False, True):
            for normal, master in ((False, False), (True, False), (False, True), (True, True)):
                state = held | {f for f, v in ((CLEAR, clear), (NORMAL, normal), (MASTER, master)) if v}
                if not master and clear:
                    want = {MASTER} | (set() if normal else {NORMAL})
                    labels = LATE_GIFT if normal else BOTH_GIFTS
                elif not normal and len(held) >= NEEDED:
                    want, labels = {NORMAL}, FIRST_GIFT
                else:
                    want, labels = set(), None
                key, got = talk(branches, state)
                expected = 'common_0060_mama_07' if labels is None else f'a_t01_i02_{labels[0]}__p{len(labels)}'
                require(got == want and expected in key, f'state {mask} {clear} {normal} {master}: {key} {got}')
                count += 1
    return count


def static():
    """Build in memory and check the members that differ from the EK5 build."""
    from W17_msg import Msg
    use()
    files, variants, manifest = ek.build()
    states = 0
    for body in (files[ek.w.MAP_TRIGGER], variants[f'variants/sv/{ek.w.MAP_TRIGGER}']):
        row, = (r for r in T.rows(body) if r['kind'] == 1 and r['params'] == [ek.MOM])
        states += check_rows(row['branches'])
    base = json.loads((_base_stage / 'overlay/overlay-manifest.json').read_bytes())
    require(set(files) == set(base['files']), 'member list differs from EK5')
    changed = sorted(k for k, v in files.items() if ek.w._sha(v) != base['files'][k]['sha256'])
    require(all(k == ek.w.MAP_TRIGGER or k.startswith('ik_message/') and f'/script/{ek.BANK}.' in k for k in changed),
            f'unexpected change against EK5: {changed[:4]}')
    english = Msg(*(files[f'ik_message/dat/English/script/{ek.BANK}.{e}'] for e in ('dat', 'tbl')))
    require(sum('a_t01_i02_' in label for label in english.labels) == 3, 'three gift messages')
    return files, variants, manifest, {'states': states, 'changed': len(changed), 'new_flag_rows': 0,
                                       'flag_rows': len(flag_rows(files[ek.w.L['flags']])[1])}


def refcheck(files):
    from FO_refcheck import check as run, default_stock
    res = run({k: ek.long_path(ek.ROMFS / k) for k in files}, default_stock())
    require(not res['rows'] and res['strict_missing'] == 0, f"FO_refcheck: {res['rows'][:4]}")
    return {'references': res['references'], 'missing': len(res['rows'])}


def main(argv):
    files, variants, manifest, report = static()
    if argv == ['--stage']:
        ek.stage()
    if argv in (['--stage'], ['--check']):
        ek.check()
        import IE_check
        report.update(refcheck=refcheck(files), tf21=IE_check.check(ek.ROMFS))
    else:
        require(not argv, __doc__)
    return {'stage': str(STAGE), 'files': len(files), **report}


if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1:])))
