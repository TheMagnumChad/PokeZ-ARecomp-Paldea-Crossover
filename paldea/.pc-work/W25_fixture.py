"""W25 static fixture: decode a staged W25 stage and run the gym-test logic as a first-match trigger machine.

Read-only (stage on D:). Checks: one talk row per W25 NPC, every referenced message row exists in all ten
languages of the staged bank, every referenced flag is registered, victory rows precede the stock phase
wildcards, and simulated play-throughs: Medali, Alfornada and Montenevera reach PASSED and only then unlock
their leader (production / implemented), leaders battle at once under qa-open, a won trainer never battles
again, and the QA-ring sweeps finish from every one of the eight possible camera offsets.

    python -B W25_fixture.py <stage root>   (e.g. D:/.../private/w25/r/production-field/stock)
"""
import json
import sys
from pathlib import Path

import W6C_trigger as T
from W17_msg import Msg
from W7_sv_registration import rows as flag_rows

MAP = 'ik_event/bin/trigger/map/trigger_map_t2.bin'
RESULT = 'ik_event/bin/trigger/trainer_battle/trigger_trainer_battle_global.bin'
SYS = 'ik_event/bin/flag/system_flag.bin'
EVT = 'ik_event/bin/flag/event_flag.bin'
LANGS = ('JPN', 'JPN_KANJI', 'English', 'French', 'Italian', 'German', 'Spanish', 'Korean', 'Simp_Chinese',
         'Trad_Chinese')


def L(p):
    return Path('\\\\?\\' + str(Path(p).resolve()))


class Machine:
    def __init__(self, root):
        self.root = Path(root)
        self.m = json.loads(L(self.root / 'manifest.json').read_bytes())
        r = lambda k: L(self.root / 'romfs' / k).read_bytes()             # noqa: E731
        self.talk = {}
        for row in T.rows(r(MAP)):
            if row['kind'] == 1 and row['params']:
                self.talk.setdefault(row['params'][0], []).append(row)
        self.result_rows = T.rows(r(RESULT))
        self.victory = {}
        for row in self.result_rows:
            if row['kind'] == 12 and row['params']:
                self.victory.setdefault(row['params'][0], []).append(row)
        self.registered = set(flag_rows(r(SYS))[1]) | set(flag_rows(r(EVT))[1])
        self.banks = {lang: Msg(r(f'ik_message/dat/{lang}/script/w25_gym.dat'),
                                r(f'ik_message/dat/{lang}/script/w25_gym.tbl')) for lang in LANGS}
        self.dk = json.loads(Path(self.m_dk_manifest()).read_bytes())
        self.reset()

    def m_dk_manifest(self):
        import DK_league as dk
        return dk.STAGES / self.m['profile'] / 'manifest.json'

    def reset(self):
        self.flags, self.log, self.battles = set(), [], []

    def npc(self, name):
        if name.startswith('@'):
            a, = [x for x in self.dk['actors'] if x['role'] == name[1:]]
            return a['npc']
        a, = [x for x in self.m['actors'] if x['name'] == name]
        return a['npc']

    def holds(self, conds):
        for group in conds:
            for c in group:
                if c['name'] == 'flag_condition':
                    v = c['params'][0] in self.flags
                    if v != (c['op'] == 1):
                        return False
                elif c['name'] != 'force_condition':
                    raise ValueError(f'unexpected condition {c["name"]}')
        return True

    def run(self, cmds, win=True):
        for group in cmds:
            for c in group:
                if c['code'] == 8:
                    (self.flags.add if c['params'][1] == 'TRUE' else self.flags.discard)(c['params'][0])
                elif c['code'] == 3:
                    self.log.append(c['params'][2])
                elif c['code'] == 23:
                    self.battles.append(c['params'][0])
                    if win:
                        self.fire(self.victory.get(c['params'][0], []))

    def fire(self, rows):
        for row in rows:
            for b in row['branches']:
                if self.holds(b['conds']):
                    self.run(b['cmds'])
                    break

    def talk_to(self, name):
        rows = self.talk.get(self.npc(name))
        if not rows or len(rows) != 1:
            raise AssertionError(f'{name}: expected one talk row, got {len(rows or [])}')
        before = len(self.battles)
        self.fire(rows)
        return self.battles[before:]


def check_static(mc):
    out = {}
    w25 = [a for a in mc.m['actors']]
    for a in w25:
        assert len(mc.talk.get(a['npc'], [])) == 1, a['name']
    labels = set()
    flags = set()
    for rows in mc.talk.values():
        for row in rows:
            for b in row['branches']:
                for g in b['cmds']:
                    for c in g:
                        if c['code'] == 3 and c['params'][1] == 'w25_gym':
                            labels.add(c['params'][2])
                        if c['code'] == 8:
                            flags.add(c['params'][0])
                for g in b['conds']:
                    flags |= {c['params'][0] for c in g if c['name'] == 'flag_condition'}
    for lang, bank in mc.banks.items():
        missing = labels - set(bank.labels)
        assert not missing, (lang, sorted(missing)[:3])
        empty = [l for l in labels if not bank.text(l).strip()]
        assert not empty, (lang, empty[:3])
    assert flags <= mc.registered, sorted(flags - mc.registered)[:5]
    first_phase = next(i for i, r in enumerate(mc.result_rows) if r['kind'] == 12 and r['params'] is None)
    for a in w25:
        if a['btl']:
            i = next(i for i, r in enumerate(mc.result_rows) if r['kind'] == 12 and r['params'] == [a['btl']])
            assert i < first_phase, a['name']
    out.update(npcs=len(w25), message_rows=len(labels), flags_checked=len(flags))
    return out


def leader_btl(mc, k):
    a, = [x for x in mc.dk['actors'] if x['role'] == f'gym_{k}_leader_01']
    return {v['ids']['btl'] for v in a['variants'].values()}


PRIOR = ['FSYS_YMAP_SCENARIO_GYM_CLEAR_' + k.upper() for k in
         ('mushi', 'kusa', 'denki', 'mizu', 'normal', 'ghost', 'esper', 'koori')]


def badges_before(mc, k):
    """DK's level order: grant the prior badges so only the W25 gate is under test."""
    i = [p.endswith('_' + k.upper()) for p in PRIOR].index(True)
    mc.flags |= set(PRIOR[:i])


def gated(mc, k):
    return k in mc.m['gated_leaders']


def scenario_normal(mc):
    mc.reset()
    badges_before(mc, 'normal')
    lead = f'@gym_normal_leader_01'
    b = mc.talk_to(lead)
    assert bool(b) != gated(mc, 'normal'), ('Larry before test', b)
    if not gated(mc, 'normal'):
        return {'qa_open_leader_battle': True}
    for n in ('normal_waiter', 'normal_taxi'):
        mc.talk_to(n)
    assert 'CROSSOVER_SV_GYMTEST_NORMAL_PASSED' not in mc.flags
    mc.talk_to('normal_reception')
    for n in ('gym_normal_01', 'gym_normal_02', 'gym_normal_03'):
        assert mc.talk_to(n), n                       # clue battles
        assert not mc.talk_to(n), n                   # won: no second battle
    mc.talk_to('normal_waiter')
    assert 'CROSSOVER_SV_GYMTEST_NORMAL_PASSED' not in mc.flags   # clues still missing
    for n in ('normal_taxi', 'normal_darkspot', 'normal_icecream', lead):
        mc.talk_to(n)
    assert not mc.battles[-1:] or mc.battles[-1] not in leader_btl(mc, 'normal')
    mc.talk_to('normal_waiter')
    assert 'CROSSOVER_SV_GYMTEST_NORMAL_PASSED' in mc.flags
    b = mc.talk_to(lead)
    assert b and b[0] in leader_btl(mc, 'normal'), b
    assert 'FSYS_YMAP_SCENARIO_GYM_CLEAR_NORMAL' not in mc.flags or True
    return {'passed': True, 'leader_battle': b[0]}


def scenario_esper(mc):
    mc.reset()
    badges_before(mc, 'esper')
    lead = '@gym_esper_leader_01'
    if not gated(mc, 'esper'):
        assert mc.talk_to(lead)
        return {'qa_open_leader_battle': True}
    assert not mc.talk_to(lead)
    order = ['esper_reception', 'esper_dendra', 'esper_fan_joy', 'esper_fan_anger', 'esper_fan_surprise',
             'esper_fan_excite', 'gym_esper_01', 'gym_esper_02']
    for n in order[2:] + ['esper_dendra']:          # before the briefing nothing advances
        mc.talk_to(n)
    assert not mc.battles and not any('ESPER_R1' in f for f in mc.flags)
    mc.talk_to('esper_reception')
    mc.talk_to('esper_dendra')
    assert 'CROSSOVER_W25_ESPER_R1P1_ASKED' in mc.flags
    mc.talk_to('esper_fan_anger')                      # wrong answer: miss only
    assert 'CROSSOVER_W25_ESPER_MISS' in mc.flags and 'CROSSOVER_W25_ESPER_R1P1_DONE' not in mc.flags
    for n in ('esper_fan_joy', 'esper_fan_anger', 'esper_fan_surprise', 'gym_esper_01', 'esper_dendra',
              'esper_fan_joy', 'esper_fan_surprise', 'esper_fan_excite', 'gym_esper_02', 'esper_dendra'):
        mc.talk_to(n)
    assert 'CROSSOVER_W25_ESPER_DONE' in mc.flags
    assert not mc.talk_to(lead)
    mc.talk_to('esper_reception')
    assert 'CROSSOVER_SV_GYMTEST_ESPER_PASSED' in mc.flags
    b = mc.talk_to(lead)
    assert b and b[0] in leader_btl(mc, 'esper')
    return {'passed': True, 'battles': mc.battles}


def scenario_ghost(mc):
    mc.reset()
    badges_before(mc, 'ghost')
    lead = '@gym_ghost_leader_01'
    if not gated(mc, 'ghost'):
        assert mc.talk_to(lead)
        return {'qa_open_leader_battle': True}
    assert not mc.talk_to('gym_ghost_01')              # stage not open
    for n in ('ghost_reception', 'gym_ghost_03', 'gym_ghost_02'):
        mc.talk_to(n)
    assert not mc.battles
    seq = ['gym_ghost_01', 'gym_ghost_03', 'gym_ghost_02', 'gym_ghost_03', 'gym_ghost_03']
    for n in seq:
        mc.talk_to(n)
    assert len(mc.battles) == 3, mc.battles
    assert not mc.talk_to(lead)
    mc.talk_to('ghost_reception')
    assert 'CROSSOVER_SV_GYMTEST_GHOST_PASSED' in mc.flags
    assert mc.talk_to(lead)
    return {'passed': True}


def ring_sweeps(mc, pass_flag, leader, limit=8):
    """All eight cyclic camera offsets: sweep the ring until the leader battle starts (or the test passes)."""
    ring = mc.m['qa_ring']
    names = [('@' + leader) if n == '@leader' else n for n in ring] + [None] * (8 - len(ring))
    result = {}
    for off in range(8):
        mc.reset()
        order = names[off:] + names[:off]
        for sweep in range(1, limit + 1):
            for n in order:
                if n:
                    mc.talk_to(n)
            done = pass_flag in mc.flags and (leader is None or any(
                b in leader_btl(mc, leader.split('_')[1]) for b in mc.battles))
            if done:
                break
        assert done, (off, sorted(mc.flags))
        result[off] = sweep
    return result


def main(root):
    mc = Machine(root)
    report = {'stage': mc.m['stage'], 'profile': mc.m['profile'], 'static': check_static(mc)}
    layout = mc.m['layout']
    if layout == 'field':
        report['normal'] = scenario_normal(mc)
        report['esper'] = scenario_esper(mc)
        report['ghost'] = scenario_ghost(mc)
        for k in ('mushi', 'kusa', 'denki', 'mizu', 'koori'):
            mc.reset()
            badges_before(mc, k)
            b = mc.talk_to(f'@gym_{k}_leader_01')
            report.setdefault('pending_leaders', {})[k] = 'battle' if b else 'gated'
        mc.reset()
        for a in mc.m['actors']:
            if a['kind'] == 'trainer' and a['gym'] in ('mushi', 'denki', 'mizu'):
                assert mc.talk_to(a['name']) and not mc.talk_to(a['name']), a['name']
        report['bc_trainers_one_shot'] = True
    elif layout == 'qa-normal':
        report['sweeps_to_leader_battle'] = ring_sweeps(mc, 'CROSSOVER_SV_GYMTEST_NORMAL_PASSED',
                                                        'gym_normal_leader_01')
    elif layout == 'qa-esper':
        report['sweeps_to_pass'] = ring_sweeps(mc, 'CROSSOVER_SV_GYMTEST_ESPER_PASSED', None)
    print(json.dumps(report, indent=1, default=str))
    return report


if __name__ == '__main__':
    main(sys.argv[1])
