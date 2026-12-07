"""W25R (IU): Medali's Treasure Eatery order as SV runs it (Violet main_dynamic.blua proto 2967, gym_normal_020).

Static only: `rule` re-reads the SV copy, `self-test` runs the fixtures. No game, lock or build.

SV (proto 2967, the waiter branch `ownerName == tr0450_waiter`; no clue or battle gate in it):
  shop_00, GYM_TRAINING_NORMAL_START, then four talk menus. All four are always asked; each pick only writes an
  event-local bool (R0[43..46]); nothing is saved:
      dish    shop_01  select_01..05  right = 0 (grilled rice balls)
      size    shop_02  select_06..08  right = 1 (medium)
      cook    shop_03  select_09..11  right = 2 (Fire Blast style)
      garnish shop_04  select_12..14  right = 1 (lemon)
  All right -> the secret-menu reveal (no shop_05 / shop_06 on this path):
      shop_07 (waiter to chef), camera whoosh, cook_01 (chef), EVENT_B01 + battle-court-comes-out sound,
      system_03 (*rumble*), TRANSITION_IN, white fade, TRANSITION_OUT, EVENT_C01, waiter faces the player,
      shop_08, shop_09, shop_10, EVENT_C02, SUCCESS, gym test cleared (C664F.S4586(4)), FINISH, end(4, true).
  Any wrong -> shop_05, black fade + cooking sound, fail sound, FAILED, system_01, FAILED_EVENT_01, shop_06,
      player motion 19, FAILED_EVENT_02, system_02, RETIRED, RETIRED_FINISH, end(4, false).
State after a wrong order: unchanged. The four answers lived in the event object; no flag or work is written,
so the next waiter talk replays shop_00 and all four menus from the first.
"""
import json
import sys

PROTO = 2967
ORDER = (('dish', 'gym_normal_030_shop_01', tuple(range(1, 6)), 0),
         ('size', 'gym_normal_030_shop_02', tuple(range(6, 9)), 1),
         ('cook', 'gym_normal_030_shop_03', tuple(range(9, 12)), 2),
         ('garnish', 'gym_normal_030_shop_04', tuple(range(12, 15)), 1))
GREETING = 'gym_normal_030_shop_00'
REVEAL = ('gym_normal_030_shop_07', 'gym_normal_030_cook_01', 'gym_normal_030_system_03',
          'gym_normal_030_shop_08', 'gym_normal_030_shop_09', 'gym_normal_030_shop_10')
WRONG = ('gym_normal_030_shop_05', 'gym_normal_030_system_01', 'gym_normal_030_shop_06', 'gym_normal_030_system_02')
EVENTS_RIGHT = ('GYM_TRAINING_NORMAL_EVENT_B01', 'GYM_TRAINING_NORMAL_TRANSITION_IN', 'GYM_TRAINING_NORMAL_TRANSITION_OUT',
                'GYM_TRAINING_NORMAL_EVENT_C01', 'GYM_TRAINING_NORMAL_EVENT_C02', 'GYM_TRAINING_NORMAL_SUCCESS',
                'GYM_TRAINING_NORMAL_FINISH')
EVENTS_WRONG = ('GYM_TRAINING_NORMAL_FAILED', 'GYM_TRAINING_NORMAL_FAILED_EVENT_01', 'GYM_TRAINING_NORMAL_FAILED_EVENT_02',
                'GYM_TRAINING_NORMAL_RETIRED', 'GYM_TRAINING_NORMAL_RETIRED_FINISH')


def options(i):
    return [f'gym_normal_030_select_{n:02}' for n in ORDER[i][2]]


def serve(picks):
    """SV result of one visit: ('right'|'wrong', lines, saved-state change)."""
    if len(picks) != 4 or any(not 0 <= p < len(ORDER[i][2]) for i, p in enumerate(picks)):
        raise ValueError('four picks, one per menu')
    right = all(p == ORDER[i][3] for i, p in enumerate(picks))
    return ('right', REVEAL, {'passed': True}) if right else ('wrong', WRONG, {})


def strings(proto):
    """String constants in load order (LOADK), the event's script trace."""
    import HH_lua54 as L
    ks, out = proto.k, []
    for x in proto.code:
        op = L.OPS[x & 0x7f]
        v = ks[x >> 15] if op == 'LOADK' else ks[x >> 24] if op in ('SETI', 'SETFIELD') and (x >> 15) & 1 else None
        if isinstance(v, str):
            out.append(v)
    return out


def rule():
    import HH_lua54 as L
    from W25A_auction import read_dynamic
    from W9_archive import Game
    from sv_source import fixture_or_selected
    with Game('sv', source=fixture_or_selected()) as game:
        p = L.load(read_dynamic(game)).p[PROTO]
    s = strings(p)
    at = s.index(GREETING)
    menus = [x for x in s[at:] if x.startswith('gym_normal_030_s')]
    order = [x for x in menus if x.startswith('gym_normal_030_shop_0') and x[-1] in '1234'][:4]
    picks = [[x for x in menus if x.startswith('gym_normal_030_select')]]
    tail = [x for x in s[at:] if x.startswith(('gym_normal_030_', 'GYM_TRAINING_NORMAL_'))]
    right = [x for x in tail[tail.index('gym_normal_030_shop_07'):tail.index('GYM_TRAINING_NORMAL_FINISH') + 1]]
    wrong = tail[tail.index('gym_normal_030_shop_05'):]
    # the bool each pick writes: SETI/SETFIELD R0[43..46] = True on exactly the right pick
    sets = []
    for pc, x in enumerate(p.code):
        if L.OPS[x & 0x7f] == 'SETI' and (x >> 7) & 0xff == 0 and 43 <= (x >> 16) & 0xff <= 46:
            sets.append(((x >> 16) & 0xff, p.k[x >> 24] if (x >> 15) & 1 else None))
    facts = dict(order=order, selects=picks[0][:14], right=[x for x in right if x.startswith('gym_')],
                 right_events=[x for x in right if x.startswith('GYM_')], wrong=[x for x in wrong if x.startswith('gym_')],
                 wrong_events=[x for x in wrong if x.startswith('GYM_')], sets=sets)
    want_sets = [(43 + i, v == ORDER[i][3]) for i in range(4) for v in range(len(ORDER[i][2]))]
    ok = (order == [o[1] for o in ORDER] and facts['selects'] == [f'gym_normal_030_select_{n:02}' for n in range(1, 15)]
          and tuple(facts['right']) == REVEAL and tuple(facts['wrong']) == WRONG and sets == want_sets
          and tuple(facts['right_events']) == EVENTS_RIGHT and tuple(facts['wrong_events']) == EVENTS_WRONG)
    facts['ok'] = ok
    if not ok:
        raise ValueError(f'SV Medali order changed: {json.dumps(facts)[:700]}')
    return facts


def self_test():
    assert serve([0, 1, 2, 1])[0] == 'right' and serve([0, 1, 2, 1])[1] == REVEAL
    assert 'gym_normal_030_shop_05' not in REVEAL and 'gym_normal_030_shop_06' not in REVEAL
    for i in range(4):                     # any single wrong pick fails, and only after all four menus
        picks = [o[3] for o in ORDER]
        picks[i] = (picks[i] + 1) % len(ORDER[i][2])
        assert serve(picks) == ('wrong', WRONG, {})
    assert [len(options(i)) for i in range(4)] == [5, 3, 3, 3]
    return 'ok'


if __name__ == '__main__':
    if sys.argv[1:] == ['rule']:
        print(json.dumps(rule())[:900])
    else:
        print('W25R self-test', self_test())
