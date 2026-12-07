"""XA (r21): Star Barrage as stock Z-A trigger rows, callable per base (replaces XA_barrage_rows.py for callers).

Stock evidence: D:/Games/Paldea/temp/xa/note-for-starfall.md. Codes used here:
  kind 10 menu result [host, menu id]   kind 46 DEPLETION_WILD_POKEMON [spawner object]
  kind 71 ATHLETIC_TIMEUP []           kind 72 ATHLETIC_NOTICE_TIME [seconds left]
  cmd 8 set flag, 9 set work, 92 add to work (stock: SYS_WORK_BoumegaRush_COUNT per Rogue Mega win, TEMP_WORK_* too),
  108 start timed challenge [seconds, run flag], 109 stop it.  work_condition op 1 equal; flag_condition 1 on / 2 off.
Counter: TEMP_WORK_UT_<BASE>_KO (temp_work.bin: volatile, no 256-record system-work save bound, reset at each start).
Timer flag: FEVT_UT_<BASE>_RUSH_TIMER (system_flag.bin, where UT/XS register their FEVT_UT_* rows).

Per base (Starfall's XS_bases stage or UT's Segin stage):
  apply(trigger_raw, base, spawners, menu_host, menu_id, quota=30, seconds=600, test=None) -> bytes
    replaces the stage's menu result row [menu_host, menu_id] (UT: SET ACTIVE; XS stand-in: SET ACTIVE + SET CLEAR,
    i.e. "counts the barrage as won straight away") with SET ACTIVE, KO=0, cmd 108; appends one kind-46 row per yard
    spawner and the kind-71 timeup row (ACTIVE off: UT's yard gate drops, the grunt re-offers).
  register(system_flag_raw, temp_work_raw, base, extra_flags=()) -> (flags, temp_work) with the W25 collision check.
  test = dict(quota=3, notices=(590, 540)): QA-ONLY rows. Milestone flags FEVT_XA_<BASE>_TEST_KO_<n> per count and
    FEVT_XA_<BASE>_TEST_T<s> on each notice, so an authenticated save shows the count; never ship a test row set.

  python -B XA_barrage_rows2.py check     # Segin real (30) and test (3) sets on stock tables, W6C/W7 readback
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

KIND_MENU, KIND_DEPLETION, KIND_TIMEUP, KIND_NOTICE = 10, 46, 71, 72
SET_FLAG, SET_WORK, ADD_WORK, TIMER, TIMER_STOP = 8, 9, 92, 108, 109
TRIGGER = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
SYSTEM_FLAG, TEMP_WORK = 'ik_event/bin/flag/system_flag.bin', 'ik_event/bin/flag/temp_work.bin'
BASES = ('segin', 'schedar', 'navi', 'ruchbah', 'caph')
POINTS = dict(segin=48, schedar=40, navi=32, ruchbah=47, caph=31)       # EG4 yard points per base


def names(base):
    up = base.upper()
    return dict(active=f'FEVT_UT_{up}_RUSH_ACTIVE', clear=f'FEVT_UT_{up}_RUSH_CLEAR',
                timer=f'FEVT_UT_{up}_RUSH_TIMER', ko=f'TEMP_WORK_UT_{up}_KO')


def test_flags(base, test):
    up = base.upper()
    return ([f'FEVT_XA_{up}_TEST_KO_{k}' for k in range(1, test['quota'] + 1)] +
            [f'FEVT_XA_{up}_TEST_T{s}' for s in test.get('notices', ())])


def _c(name, op, params):
    return [{'name': name, 'op': op, 'params': params}]


def _set(flag, value=True):
    return {'code': SET_FLAG, 'params': [flag, 'TRUE' if value else 'FALSE']}


def rows(base, spawners, menu_host, menu_id, quota=30, seconds=600, test=None):
    n = names(base)
    if test:
        quota = test['quota']
    live = [_c('flag_condition', 1, [n['active']]), _c('flag_condition', 2, [n['clear']])]
    add = {'code': ADD_WORK, 'params': [n['ko'], '1']}
    marks = test_flags(base, test) if test else []

    def at(k):            # count k -> k+1
        mark = [_set(marks[k])] if test else []
        if k == quota - 1:
            return {'conds': live + [_c('work_condition', 1, [n['ko'], str(k)])],
                    'cmds': [[add, *mark, _set(n['clear']), {'code': TIMER_STOP, 'params': None}]]}
        return {'conds': live + [_c('work_condition', 1, [n['ko'], str(k)])], 'cmds': [[add, *mark]]}
    branches = [at(quota - 1)] + ([at(k) for k in range(quota - 1)] if test else []) + [{'conds': live, 'cmds': [[add]]}]
    menu = {'kind': KIND_MENU, 'params': [menu_host, str(menu_id)], 'branches': [{'conds': [], 'cmds': [[
        _set(n['active']), {'code': SET_WORK, 'params': [n['ko'], '0']},
        {'code': TIMER, 'params': [str(seconds), n['timer']]}]]}]}
    ko = [{'kind': KIND_DEPLETION, 'params': [s], 'branches': branches} for s in spawners]
    tail = [{'kind': KIND_TIMEUP, 'params': None, 'branches': [
        {'conds': [_c('flag_condition', 1, [n['timer']])] + live, 'cmds': [[_set(n['active'], False)]]}]}]
    if test:
        tail += [{'kind': KIND_NOTICE, 'params': [str(s)], 'branches': [
            {'conds': [_c('flag_condition', 1, [n['timer']])], 'cmds': [[_set(f'FEVT_XA_{base.upper()}_TEST_T{s}')]]}]}
            for s in test.get('notices', ())]
    return menu, ko + tail


def apply(raw, base, spawners, menu_host, menu_id, **kw):
    import W6C_trigger as trigger
    from UT_team_star import replace_rows
    menu, extra = rows(base, spawners, menu_host, menu_id, **kw)
    old = trigger.rows(raw)
    hit = [i for i, r in enumerate(old) if r['kind'] == KIND_MENU and r['params'] == menu['params']]
    if len(hit) > 1:
        raise ValueError('several menu result rows for this menu id')
    if any(r['kind'] == KIND_DEPLETION and r['params'] and r['params'][0] in set(spawners) for r in old):
        raise ValueError('a yard spawner already has a depletion row')
    out = replace_rows(raw, {hit[0]: menu}) if hit else trigger.append(raw, [menu])
    out = trigger.append(out, extra)
    if trigger.rows(out)[-len(extra):] != extra:
        raise ValueError('XA barrage readback differs')
    return out


def register(flag_raw, work_raw, base, extra_flags=()):
    """system_flag + temp_work with the W25 duplicate/FNV-collision check against every Z-A table."""
    import W6T_trainers as w
    from W25_gym_tests import _append_flags
    from W7_sv_registration import rows as table, append_rows
    n = names(base)
    flags = _append_flags(flag_raw, [n['timer'], *extra_flags], w.read_za(), 4096)
    _, have = table(work_raw)
    if n['ko'] in have:
        raise ValueError('KO work already registered')
    work = append_rows(work_raw, [n['ko']])
    if table(work)[1] != have + [n['ko']]:
        raise ValueError('temp_work readback')
    return flags, work


def generated(out):
    """Name revision for all five bases (private, beside xg-flags-01): names, FNV keys, collision report."""
    import hashlib
    import W6C_build as b
    from W7_sv_registration import rows as table
    from XG_release_stage import fnv, packed, write
    names_all = {base: names(base) for base in BASES}
    new = [v for d in names_all.values() for k, v in d.items() if k in ('timer', 'ko')]
    native = set()
    for t in ('system_flag', 'event_flag', 'system_work', 'temp_work', 'temp_flag'):
        native |= set(table(b._za(f'ik_event/bin/flag/{t}.bin'))[1])
    side = json.loads(Path('D:/Games/Paldea/pc-agent-20261114/private/xg-flags-01/sidecar.json').read_bytes())['aliases']
    keys = {fnv(x) for x in native | set(side)}
    if len(set(map(fnv, new))) != len(new) or set(new) & (native | set(side)) or {fnv(x) for x in new} & keys:
        raise ValueError('barrage name collision')
    body = packed(dict(system_flag=[d['timer'] for d in names_all.values()],
                       temp_work=[d['ko'] for d in names_all.values()],
                       fnv={x: f'{fnv(x):016x}' for x in new}, checked_against=len(native) + len(side)))
    write(Path(out), {'names.json': body}, layer='xa-barrage-names-01', sidecar_aliases=len(side),
          names_sha256=hashlib.sha256(body).hexdigest())
    return new


def check():
    from unittest.mock import patch
    with patch.object(sys, 'argv', [sys.argv[0], '--stock', '--doubles', 'singles', '--tf7']):
        import W6T_trainers  # noqa: F401  (reads argv at import, as UT_run does)
    import W6C_trigger as trigger
    import W6C_build as b
    raw = (trigger.BIN / 'trigger' / 'map' / 'trigger_map_t2.bin').read_bytes()
    spn = [f'spn_ut_{i:014d}' for i in range(POINTS['segin'])]
    real = apply(raw, 'segin', spn, 'XA_CHECK_HOST', 9740)
    test = dict(quota=3, notices=(590, 540))
    qa = apply(raw, 'segin', spn, 'XA_CHECK_HOST', 9740, test=test)
    flags, work = register(b._za(SYSTEM_FLAG), b._za(TEMP_WORK), 'segin', test_flags('segin', test))
    new = generated('D:/Games/Paldea/pc-agent-20261114/private/xa-barrage-names-01')
    return dict(real_rows=len(trigger.rows(real)) - len(trigger.rows(raw)),
                test_rows=len(trigger.rows(qa)) - len(trigger.rows(raw)), flags_bytes=len(flags),
                temp_work_bytes=len(work), names=len(new))


if __name__ == '__main__':
    if sys.argv[1:] != ['check']:
        raise SystemExit(__doc__)
    print(json.dumps(check()))
