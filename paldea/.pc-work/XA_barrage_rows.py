"""XA (r20): data-only Star Barrage on Z-A's own trigger system, layered on UT's composed tables. Static; new file.

Stock Z-A 2.0.2 evidence (decoded 2026-12-04, notes D:/Games/Paldea/temp/xa/note-for-starfall.md):
  kind 46 DEPLETION_WILD_POKEMON [spawner object]  trigger_main_10: the three Oyabun alphas -> cmd 93 [SYS_WORK_OYABUN_MOMIJI, 1]
  cmd 108 [seconds, run flag]  start a timed challenge (trigger_sub_0113 Froakie course: 30/40/50 s; sets its run flag)
  cmd 109 stop (goal reached), cmd 110 cancel (give up)
  kind 71 ATHLETIC_TIMEUP [], kind 72 ATHLETIC_NOTICE_TIME [seconds left]  (trigger_athletic_time_attack)
  cmd 8 set flag [f, TRUE|FALSE], cmd 9 set work [w, n], cmd 93 add work [w, n]
  work_condition op 1 = equal (SYS_WORK_QUEST_147 == 10 / == 255); flag_condition op 1 on / op 2 off
  Trigger branches: the first branch whose conditions hold runs (W6C_trigger).
Rows per base (Segin: 48 yard spawners spn_ut_<ordinal:014d>, UT's yard gate ACTIVE && !CLEAR):
  menu result (kind 10, UT's row)  SET ACTIVE, then [9 KO 0], [108 seconds TIMER]
  each yard spawner (kind 46)      ACTIVE & !CLEAR & KO == quota-1 -> +1, CLEAR TRUE, 109 stop
                                   ACTIVE & !CLEAR                 -> +1
  timeup (kind 71)                 TIMER & ACTIVE & !CLEAR -> ACTIVE FALSE (yard despawns, grunt re-offers)
Needs: SYS_WORK_UT_<BASE>_KO and FEVT_UT_<BASE>_RUSH_TIMER registered (W25 _append_flags pattern, work table too).
Unproven until a trace run (see the note): 46 fires once per KO on a refilling single spawner and not on despawn;
108 accepts 600 s, shows its clock, and leaves Pokemon battles enabled.

  python -B XA_barrage_rows.py check     # builds Segin rows on the stock trigger_map_t2, round-trips via W6C
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

# SV AjitoCommonLevel Easy (EG5): quota 30 for all; 600 s (EG); yard points (EG4).
BASES = {'segin': dict(points=48, quota=30, seconds=600), 'schedar': dict(points=40, quota=30, seconds=600),
         'navi': dict(points=32, quota=30, seconds=600), 'ruchbah': dict(points=47, quota=30, seconds=600),
         'caph': dict(points=31, quota=30, seconds=600)}
KIND_MENU, KIND_DEPLETION, KIND_TIMEUP = 10, 46, 71
CMD_SET_FLAG, CMD_SET_WORK, CMD_ADD_WORK, CMD_TIMER, CMD_TIMER_STOP = 8, 9, 93, 108, 109
MAP_TRIGGER = 'ik_event/bin/trigger/map/trigger_map_t2.bin'


def names(base, code='ut'):
    up = base.upper()
    return dict(active=f'FEVT_UT_{up}_RUSH_ACTIVE', clear=f'FEVT_UT_{up}_RUSH_CLEAR',
                timer=f'FEVT_UT_{up}_RUSH_TIMER', ko=f'SYS_WORK_UT_{up}_KO',
                spawners=[f'spn_{code}_{i:014d}' for i in range(BASES[base]['points'])])


def cond(name, op, params):
    return {'name': name, 'op': op, 'params': params}


def rows(base, menu_host, menu_base):
    b, n = BASES[base], names(base)
    live = [[cond('flag_condition', 1, [n['active']])], [cond('flag_condition', 2, [n['clear']])]]
    add = {'code': CMD_ADD_WORK, 'params': [n['ko'], '1']}
    last = live + [[cond('work_condition', 1, [n['ko'], str(b['quota'] - 1)])]]
    menu = {'kind': KIND_MENU, 'params': [menu_host, str(menu_base)], 'branches': [{'conds': [], 'cmds': [[
        {'code': CMD_SET_FLAG, 'params': [n['active'], 'TRUE']},
        {'code': CMD_SET_WORK, 'params': [n['ko'], '0']},
        {'code': CMD_TIMER, 'params': [str(b['seconds']), n['timer']]}]]}]}
    ko = [{'kind': KIND_DEPLETION, 'params': [s], 'branches': [
        {'conds': last, 'cmds': [[add, {'code': CMD_SET_FLAG, 'params': [n['clear'], 'TRUE']},
                                  {'code': CMD_TIMER_STOP, 'params': None}]]},
        {'conds': live, 'cmds': [[add]]}]} for s in n['spawners']]
    timeup = {'kind': KIND_TIMEUP, 'params': None, 'branches': [
        {'conds': [[cond('flag_condition', 1, [n['timer']])]] + live,
         'cmds': [[{'code': CMD_SET_FLAG, 'params': [n['active'], 'FALSE']}]]}]}
    return menu, ko, timeup


def rows_host(base):
    """Host-fallback variant (XA_ut2_star_barrage.c owns clock and count): one KO pulse per depletion, no cmd 108."""
    n = names(base)
    live = [[cond('flag_condition', 1, [n['active']])], [cond('flag_condition', 2, [n['clear']])]]
    return [{'kind': KIND_DEPLETION, 'params': [s], 'branches': [
        {'conds': live, 'cmds': [[{'code': CMD_SET_FLAG, 'params': [f'FEVT_UT_{base.upper()}_RUSH_KO', 'TRUE']}]]}]}
        for s in n['spawners']]


def apply(raw, base, menu_host, menu_base):
    """UT-composed trigger_map_t2 -> same table with UT's menu result replaced and the KO/timeup rows appended."""
    import W6C_trigger as trigger
    from UT_team_star import replace_rows
    menu, ko, timeup = rows(base, menu_host, menu_base)
    old = trigger.rows(raw)
    hit = [i for i, r in enumerate(old) if r['kind'] == KIND_MENU and r['params'] == menu['params']]
    out = replace_rows(raw, {hit[0]: menu}) if len(hit) == 1 else trigger.append(raw, [menu])
    out = trigger.append(out, ko + [timeup])
    if trigger.rows(out)[-len(ko) - 1:] != ko + [timeup]:
        raise ValueError('XA barrage readback differs')
    return out


def check():
    import W6C_trigger as trigger
    raw = (trigger.BIN / 'trigger' / 'map' / 'trigger_map_t2.bin').read_bytes()
    out = apply(raw, 'segin', 'XA_CHECK_HOST', 9740)
    n = len(trigger.rows(out)) - len(trigger.rows(raw))
    spawners = len(names('segin')['spawners'])
    assert n == spawners + 2, (n, spawners)
    for base, b in BASES.items():
        assert b['quota'] == 30 and b['seconds'] == 600 and len(names(base)['spawners']) == b['points']
    return {'segin_rows_added': n, 'bytes': [len(raw), len(out)], 'bases': {k: v['points'] for k, v in BASES.items()}}


if __name__ == '__main__':
    if sys.argv[1:] != ['check']:
        raise SystemExit(__doc__)
    print(json.dumps(check()))
