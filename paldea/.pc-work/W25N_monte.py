"""W25N (IU): Montenevera's show as SV runs it (Violet main_dynamic.blua proto 2715, gym_ghost_020; 2719 explain).

Static only: `rule` re-reads the SV copy, `self-test` runs the fixtures. No game, lock or build.

SV, MC Sledge (`ghost_gym_mc`):
  first talk (WEVT_GYM_GHOST_TALKED_TRAINER == 0): mc_01, then the work is set to 1 (saved);
  every talk: menu mc_06 = [select_01 "Yep! I'm ready!", select_03 "Could you explain again?", select_02 "Not yet"]
    0 -> ACCEPT (a party without two Pokemon gets mc_no_double), mc_07, READY_PRE, the stage;
    1 -> proto 2719 (mc_02, mc_04, mc_05, mc_19), menu again;   2 -> mc_cancel, end.
  stage (one event, three battles; each battle returns win/lose):
    START, mc_20, mc_21, mc_30, boy_01 (Tas), VS_1ST, battle gym_ghost_01
    VS_2ND_READY, crowd wave 1 (motion 12: oldm, adultf, infantm, adultf_1), system_01, mc_22, mc_23, mc_24,
      mc_25, musician_01 (Lani), VS_2ND, battle gym_ghost_02
    VS_3RD_READY, crowd wave 2 (oldm, adultf_1, hunkf, infantf, infantf_1, middlem), system_02, mc_26, mc_27,
      mc_28, mc_29, mc_31, VS_3RD, battle gym_ghost_03 (MC Sledge)
    VS_3RD_END, crowd wave 3 (all six), system_03, mobs_01, mobs_02, mc_13, SUCCESS (gym test cleared), mc_14,
      mc_15, mc_16, mobs_03, ghost_01, ghost_02, ghost_03, mobs_04, ghost_04, mc_17, mc_18, FINISH.
  A lost battle at any leg: STOP_GYM_GHOST_AUDIENCE_LP, GYM_TRAINING_GHOST_RETIRED, return. Wins inside the
  show are event-local; the crowd waves are one-shot reaction motions and the stage lighting is part of the
  event, so nothing of the run persists. The next MC talk skips mc_01 (the work stays 1) and offers mc_06; the
  stage starts again from Tas.
Port (gameplay decision doubles -> singles): mc_02, mc_04, mc_20, mc_31 and mc_no_double speak of Double Battles
and are dropped; every other line keeps SV's order.
"""
import json
import sys

PROTO, EXPLAIN = 2715, 2719
L = lambda *xs: tuple(f'gym_ghost_020_{x}' for x in xs)                  # noqa: E731
MENU = L('select_01', 'select_03', 'select_02')            # SV on-screen order; results 0 ready, 1 explain, 2 not yet
FIRST = L('mc_01')
EXPLAIN_LINES = L('mc_02', 'mc_04', 'mc_05', 'mc_19')
LEGS = (
    dict(battle='gym_ghost_01', before=L('mc_07', 'mc_20', 'mc_21', 'mc_30', 'boy_01'), crowd=()),
    dict(battle='gym_ghost_02', before=L('system_01', 'mc_22', 'mc_23', 'mc_24', 'mc_25', 'musician_01'),
         crowd=('tr0840_oldm', 'tr0790_adultf', 'tr0720_infantm', 'tr0790_adultf_1')),
    dict(battle='gym_ghost_03', before=L('system_02', 'mc_26', 'mc_27', 'mc_28', 'mc_29', 'mc_31'),
         crowd=('tr0840_oldm', 'tr0790_adultf_1', 'tr0870_hunkf', 'tr0730_infantf', 'tr0730_infantf_1',
                'tr0800_middlem')),
)
ENDING = L('system_03', 'mobs_01', 'mobs_02', 'mc_13', 'mc_14', 'mc_15', 'mc_16', 'mobs_03', 'ghost_01', 'ghost_02',
           'ghost_03', 'mobs_04', 'ghost_04', 'mc_17', 'mc_18')
ENDING_CROWD = ('tr0730_infantf_1', 'tr0800_middlem', 'tr0840_oldm', 'tr0790_adultf_1', 'tr0870_hunkf', 'tr0730_infantf')
DOUBLES_ONLY = set(L('mc_02', 'mc_04', 'mc_20', 'mc_31', 'mc_no_double'))
CROWD_MOTION = 12


def singles(lines):
    return tuple(x for x in lines if x not in DOUBLES_ONLY)


def run(results):
    """SV show for battle results (True win / False loss): (lines in order, legs won, passed)."""
    out = []
    for i, leg in enumerate(LEGS):
        out += leg['before']
        if not results[i]:
            return out, i, False                        # RETIRED: nothing kept, next talk restarts at Tas
    return out + list(ENDING), 3, True


def strings(proto):
    import W25R_medali
    return W25R_medali.strings(proto)


def rule():
    import HH_lua54 as Lu
    from W25A_auction import read_dynamic
    from W9_archive import Game
    from sv_source import fixture_or_selected
    with Game('sv', source=fixture_or_selected()) as game:
        dyn = Lu.load(read_dynamic(game))
    p, e = dyn.p[PROTO], dyn.p[EXPLAIN]
    s = strings(p)
    gym = [x for x in s if x.startswith('gym_ghost_020_') and x != 'gym_ghost_020_effect_concentrated']
    menu = tuple(gym[gym.index('gym_ghost_020_select_01'):gym.index('gym_ghost_020_select_01') + 3])
    st = gym.index('gym_ghost_020_mc_07')
    show = gym[st:]
    legs, cur = [], []
    for x in show:
        cur.append(x)
        if x in ('gym_ghost_020_boy_01', 'gym_ghost_020_musician_01', 'gym_ghost_020_mc_31'):
            legs.append(tuple(cur))
            cur = []
    battles = list(dict.fromkeys(x for x in s if x in ('gym_ghost_01', 'gym_ghost_02', 'gym_ghost_03')))
    names = [x for x in s if x.startswith('tr0') and x not in ('tr0360_tanpan', 'tr0380_musician')]
    retired = s.count('GYM_TRAINING_GHOST_RETIRED')
    facts = dict(menu=menu, first=gym[:1], explain=[x for x in strings(e) if x.startswith('gym_ghost_020_')],
                 legs=legs, ending=cur, battles=battles, crowd_names=names, retired=retired,
                 work='WEVT_GYM_GHOST_TALKED_TRAINER' in s)
    want_legs = [leg['before'] for leg in LEGS]
    ok = (menu == MENU and tuple(facts['explain']) == EXPLAIN_LINES and [tuple(x) for x in legs] == want_legs and
          tuple(cur) == ENDING and battles == ['gym_ghost_01', 'gym_ghost_02', 'gym_ghost_03'] and
          names[:16] == list(LEGS[1]['crowd'] + LEGS[2]['crowd']) + list(ENDING_CROWD) and retired >= 3 and facts['work'])
    facts['ok'] = ok
    if not ok:
        raise ValueError(f'SV Montenevera show changed: {json.dumps(facts)}')
    return facts


def self_test():
    lines, won, ok = run([True, True, True])
    assert ok and won == 3 and lines[-2:] == list(L('mc_17', 'mc_18'))
    for leg in range(3):                      # a loss at any leg: no pass, restart from Tas
        res = [True] * 3
        res[leg] = False
        lines, won, ok = run(res)
        assert not ok and won == leg and lines[-1] == LEGS[leg]['before'][-1]
    assert 'gym_ghost_020_mc_20' not in singles(LEGS[0]['before']) and singles(MENU) == MENU
    return 'ok'


if __name__ == '__main__':
    if sys.argv[1:] == ['rule']:
        f = rule()
        print(f['ok'], json.dumps(f)[:600])
    else:
        print('W25N self-test', self_test())
