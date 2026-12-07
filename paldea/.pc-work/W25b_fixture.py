"""W25b static fixture: decode a staged b2 stage and play every gym test as a first-match trigger machine.

Read-only (stage on D:). Extends W25_fixture.Machine (unchanged) with: kind-10 event results (menu picks), kind 4/5
position boxes, the athletic timer (command 108 / kind 72 by seconds remaining / kind 71 timeout), chained battles from
victory rows, defeat rows (kind 13), HUD notices (command 32) and money (command 58). The W25T judge is simulated with
the stage manifest's call sequences. Scenarios: Medali (wrong order fails, right order passes, inscription box),
Alfornada (perfect round 1, failed then passed round 2), Montenevera (loss restarts the show; chained win), Cortondo,
Artazon, Levincia, Cascarrafa; then every gated leader refuses before PASSED and battles after it.

    python -B W25b_fixture.py <stage root>   (e.g. D:/.../private/w25/r2/event-host-host/production-field/stock)
"""
import json
import sys

import W6C_trigger as T
import W25_fixture as F

ATH = 'ik_event/bin/trigger/athletic_time_attack/trigger_athletic_time_attack.bin'
P = lambda k: f'CROSSOVER_SV_GYMTEST_{k.upper()}_PASSED'                 # noqa: E731
S = lambda k, n: f'CROSSOVER_W25_{k.upper()}_{n}'                        # noqa: E731
B = lambda k, n: f'CROSSOVER_SV_GYMTEST_{k.upper()}_{n}'                 # noqa: E731


class Machine(F.Machine):
    def __init__(self, root):
        super().__init__(root)
        r = lambda k: F.L(self.root / 'romfs' / k).read_bytes()          # noqa: E731
        self.other = {}
        for row in T.rows(r(F.MAP)):
            if row['kind'] in (4, 5, 10):
                self.other.setdefault((row['kind'], tuple(row['params'] or ())), []).append(row)
        self.timer_rows = [x for x in T.rows(r(ATH)) if x['kind'] in (71, 72)] if (
            self.root / 'romfs' / ATH).exists() else []
        self.defeat = {}
        for row in self.result_rows:
            if row['kind'] == 13 and row['params']:
                self.defeat.setdefault(row['params'][0], []).append(row)
        self.b2 = self.m.get('tests') == 'b2'

    def reset(self):
        super().reset()
        self.menus, self.hud, self.money, self.timer, self.lose_next = [], [], 0, None, set()

    def run(self, cmds, win=True):
        for group in cmds:
            for c in group:
                code, p = c['code'], c['params']
                if code == 8:
                    (self.flags.add if p[1] == 'TRUE' else self.flags.discard)(p[0])
                elif code == 3:
                    self.log.append(p[2])
                elif code == 32:
                    self.hud.append(p[1])
                elif code == 22:
                    if p != ['PokemonCenterEvent', 'W25C_vs']:      # IE: the call-only event opens no menu
                        self.menus.append(tuple(p))
                elif code == 58:
                    self.money += int(p[0])
                elif code == 108:
                    self.timer = (int(p[0]), p[1])
                    self.flags.add(p[1])
                elif code in (109, 110):
                    self.timer = None
                elif code == 23:
                    self.battles.append(p[0])
                    if p[0] in self.lose_next:
                        self.lose_next.discard(p[0])
                        self.fire(self.defeat.get(p[0], []))
                    else:
                        self.fire(self.victory.get(p[0], []))

    def choose(self, index):
        """Pick option `index` in the open menu. 'event': kind-10 [Ev_w25_*, i]. 'menu' (W25C): the stock-event
        intercept shows the key's prompt and options, and kind-10 [PokemonCenterEvent, base + i] takes the pick."""
        p = self.menus.pop()
        ev = p[0]
        if self.b2 and self.m.get('choice_backend') == 'menu':
            c = self.m['w25c']
            assert ev == c['host_event'] and len(p) == 2, p
            menu = c['keys'][p[1]]
            assert 0 <= index < len(menu['options']), (p, index)
            self.log.append(menu['prompt'])
            ev = (ev, str(menu['base'] + index))
            rows = self.other.get((10, ev))
        else:
            rows = self.other.get((10, (ev, str(index))))
        assert rows, (ev, index)
        self.fire(rows)
        return ev

    def position(self, name, kind=None):
        rows = [r for (k, p), rs in self.other.items() for r in rs if p == (name,) and (kind is None or k == kind)]
        assert rows, name
        self.fire(rows)

    def run_timer(self, judge=None):
        """Tick the athletic timer down; judge(r, i) is the simulated W25T (sets bridge flags)."""
        seconds, flag = self.timer
        for sec in range(seconds - 1, 0, -1):
            if not self.timer:
                return
            for row in self.timer_rows:
                if row['kind'] == 72 and row['params'] == [str(sec)]:
                    self.fire([row])
            if judge:
                judge(sec)
        if self.timer:
            self.timer = None
            self.fire([r for r in self.timer_rows if r['kind'] == 71])


def check_static_b2(mc):
    out = F.check_static(mc)
    labels = set()
    for rows in list(mc.other.values()) + [mc.timer_rows] + list(mc.victory.values()) + list(mc.defeat.values()):
        for row in rows:
            for b in row['branches']:
                for g in b['cmds']:
                    for c in g:
                        if c['code'] in (3, 32) and 'w25_gym' in c['params'][:2]:
                            labels.add(c['params'][2] if c['code'] == 3 else c['params'][1])
    if mc.m.get('choice_backend') == 'menu':
        import W25C_menu as C
        c = mc.m['w25c']
        keys = c['keys']
        ev_raw = F.L(mc.root / 'romfs' / C.EVENT).read_bytes()
        decoded = C.check(ev_raw, keys)                    # the staged Lua block matches the manifest
        inherited = set(c.get('inherited_keys', ()))
        bids = mc.m['iu']['auction']['states'] if mc.m.get('iu') else len(mc.m['auction']['levels'])
        assert decoded['keys'] == len(keys) and len(keys.keys() - inherited) == 4 + 1 + bids, decoded
        for key, menu in keys.items():
            for i in range(len(menu['options'])):
                assert (10, (c['host_event'], str(menu['base'] + i))) in mc.other, (key, i)
            if key not in inherited:
                labels.update([menu['prompt'], *menu['options']])
        opened = {x['params'][1] for rows in list(mc.other.values()) + list(mc.talk.values())
                  for row in rows for b in row['branches'] for g in b['cmds'] for x in g
                  if x['code'] == 22 and (x['params'] or [None])[0] == c['host_event']
                  and x['params'][1:2] and x['params'][1].startswith(C.KEY_PREFIX)}
        assert opened <= set(keys), sorted(opened - set(keys))[:3]
        out['w25c'] = dict(decoded, opened_keys=len(opened))
    else:
        for ev in mc.m.get('menus', {}):
            assert any(k == 10 and p[0] == ev for k, p in mc.other), ev
    for lang, bank in mc.banks.items():
        missing = labels - set(bank.labels)
        assert not missing, (lang, sorted(missing)[:3])
        assert all(bank.text(x).strip() for x in labels), lang
    out.update(extra_rows=sum(len(v) for v in mc.other.values()), timer_rows=len(mc.timer_rows),
               hud_and_result_labels=len(labels))
    return out


def leader_after(mc, k):
    lead = f'@gym_{k}_leader_01'
    assert not F.gated(mc, k) or P(k) in mc.flags
    b = mc.talk_to(lead)
    assert b and b[0] in F.leader_btl(mc, k), (k, b)
    return b[0]


def refuse(mc, k):
    F.badges_before(mc, k)
    if F.gated(mc, k):
        assert not mc.talk_to(f'@gym_{k}_leader_01'), k


def scenario_normal(mc):
    mc.reset()
    refuse(mc, 'normal')
    mc.talk_to('normal_reception')
    mc.position('pos_pld_w25_normal_darkspot', 4)
    assert S('normal', 'CLUE_FIREBLAST') in mc.flags
    out = {}
    if mc.m['choice_backend'] in ('event', 'menu'):
        mc.talk_to('normal_waiter')
        for i in (1, 1, 2, 1):                  # grilled fish: wrong
            mc.choose(i)
        assert P('normal') not in mc.flags and mc.log[-1].endswith('system_02'), mc.log[-1]
        mc.talk_to('normal_waiter')
        for i in (0, 1, 2, 0):                  # right until the garnish
            mc.choose(i)
        assert P('normal') not in mc.flags
        mc.talk_to('normal_waiter')
        for i in (0, 1, 2, 1):                  # SV's order
            mc.choose(i)
        assert P('normal') in mc.flags and not mc.menus
        out['order'] = 'wrong x2 then right'
    else:                                       # talk fallback: v1's four clues, the inscription is the box
        mc.talk_to('normal_waiter')
        assert P('normal') not in mc.flags
        for n in ('normal_taxi', 'normal_icecream', '@gym_normal_leader_01'):
            mc.talk_to(n)
        mc.talk_to('normal_waiter')
        assert P('normal') in mc.flags
        out['order'] = 'talk fallback (clues)'
    out['leader'] = leader_after(mc, 'normal')
    return out


def esp_judge(mc, r, plan):
    """Simulated W25T: per call +1 if plan says right else -1; FAIL at <= -7; PASS/PERFECT after the last call."""
    esp = mc.m['esp']
    flags = esp['flags'][str(r)]
    n = esp['calls'][str(r)]
    state = {'seen': 0, 'score': 0, 'right': 0}

    def judge(sec):
        calls = flags['calls']
        while state['seen'] < n and calls[state['seen']] in mc.flags:
            i = state['seen']
            ok = plan(i)
            state['score'] += 1 if ok else -1
            state['right'] += ok
            state['seen'] += 1
            if state['score'] <= esp['fail_score']:
                mc.flags.add(flags['fail'])
            elif state['seen'] == n:
                mc.flags.add(flags['pass'])
                if state['right'] == n:
                    mc.flags.add(flags['perfect'])
    return judge


def scenario_esper(mc):
    mc.reset()
    refuse(mc, 'esper')
    if mc.m.get('esp_mode') != 'host':
        return F.scenario_esper(mc)
    mc.talk_to('esper_reception')
    mc.talk_to('esper_dendra')
    assert mc.timer and mc.timer[1] == S('esper', 'EX1_ACTIVE')
    mc.run_timer(esp_judge(mc, 1, lambda i: True))
    assert S('esper', 'EX1_DONE') in mc.flags and mc.hud[-1].endswith('trainer_27'), mc.hud[-3:]
    assert mc.talk_to('gym_esper_01')
    mc.talk_to('esper_dendra')                       # 10, 11, exercise 2
    mc.run_timer(esp_judge(mc, 2, lambda i: False))  # every pose missed: fails at -7
    assert S('esper', 'EX2_FAILED') in mc.flags and not mc.timer
    mc.talk_to('esper_dendra')                       # retry exercise 2 (battle 1 already won)
    mc.run_timer(esp_judge(mc, 2, lambda i: i % 3 != 0))
    assert S('esper', 'EX2_DONE') in mc.flags
    assert mc.talk_to('gym_esper_02')
    assert S('esper', 'DONE') in mc.flags
    mc.talk_to('esper_dendra')
    mc.talk_to('esper_reception')
    assert P('esper') in mc.flags
    return {'leader': leader_after(mc, 'esper'), 'battles': mc.battles}


def scenario_ghost(mc):
    mc.reset()
    refuse(mc, 'ghost')
    mc.talk_to('ghost_reception')
    mc.talk_to('gym_ghost_03')
    out = {}
    tas, lani, mcb = (next(a['btl'] for a in mc.m['actors'] if a['name'] == n) for n in
                      ('gym_ghost_01', 'gym_ghost_02', 'gym_ghost_03'))
    if mc.m['choice_backend'] in ('event', 'menu'):
        mc.choose(2)                                 # explain: SV briefing again, the ready menu reopens
        assert len(mc.menus) == 1 and not mc.battles, (mc.menus, mc.battles)
        mc.choose(1)                                 # not yet: no show, the menu closes
        assert not mc.menus and not mc.battles and S('ghost', 'SHOW_LIVE') not in mc.flags
        mc.talk_to('gym_ghost_03')                   # talk again: the ready menu
        assert len(mc.menus) == 1
        mc.lose_next = {lani}
        mc.choose(0)                                 # ready: Tas, then Lani (lost): the show resets
        assert mc.battles == [tas, lani], mc.battles
        assert S('ghost', 'SHOW_LIVE') not in mc.flags
        mc.talk_to('gym_ghost_03')
        mc.choose(0)
        assert mc.battles[2:] == [tas, lani, mcb], mc.battles
        out['show'] = 'explain reopens, not-yet closes; loss restarts; three chained battles'
    else:
        mc.lose_next = {lani}
        assert mc.talk_to('gym_ghost_01') == [tas, lani]
        assert mc.talk_to('gym_ghost_01') == [tas, lani, mcb]
        out['show'] = 'talk start; loss restarts; three chained battles'
    assert S('ghost', 'DONE') in mc.flags
    assert not mc.talk_to(f'@gym_ghost_leader_01')
    mc.talk_to('gym_ghost_03')                       # ending
    mc.talk_to('ghost_reception')
    assert P('ghost') in mc.flags
    out['leader'] = leader_after(mc, 'ghost')
    return out


def scenario_mushi(mc):
    mc.reset()
    refuse(mc, 'mushi')
    assert not mc.talk_to('gym_mushi_01')
    mc.talk_to('mushi_reception')
    mc.talk_to('mushi_staff')
    assert mc.talk_to('gym_mushi_01') and mc.talk_to('gym_mushi_02')
    assert {B('mushi', 'GATE1_OPEN'), B('mushi', 'GATE2_OPEN')} <= mc.flags
    if mc.m['olive_mode'] == 'walk':
        mc.position('pos_pld_w25_mushi_goal', 5)
    else:
        mc.flags.add(B('mushi', 'OLIVE_GOAL'))      # W25O sets this when the olive enters goal_pos
    mc.talk_to('mushi_staff')
    assert P('mushi') in mc.flags
    mc.talk_to('mushi_reception')
    return {'leader': leader_after(mc, 'mushi')}


def scenario_kusa(mc):
    mc.reset()
    refuse(mc, 'kusa')
    names = [a['name'] for a in mc.m['actors'] if a['gym'] == 'kusa' and a['name'].startswith(('kusa_pk',
                                                                                                'gym_kusa_test'))]
    assert len(names) == 10
    assert not mc.talk_to('gym_kusa_test_01')          # before the keeper starts the game
    mc.talk_to('kusa_reception')
    mc.talk_to('kusa_keeper')
    nb = 0
    for n in names:
        nb += bool(mc.talk_to(n))
        assert not mc.talk_to(n), n
        mc.talk_to('kusa_keeper')
        assert (P('kusa') in mc.flags) == (n == names[-1]), n
    assert nb == 5
    return {'battles': nb, 'leader': leader_after(mc, 'kusa')}


def scenario_denki(mc):
    mc.reset()
    refuse(mc, 'denki')
    mc.talk_to('denki_reception')
    mc.talk_to('denki_iono')
    assert mc.hud
    mc.talk_to('denki_decoy_11')
    assert mc.log[-1].endswith('denki_26__gym_denki_020_denki_27')
    assert not mc.talk_to('gym_denki_02')
    mc.talk_to('denki_walksabout_1')
    assert mc.talk_to('gym_denki_02')
    mc.talk_to('denki_iono')
    assert not mc.talk_to('gym_denki_04')
    mc.talk_to('denki_walksabout_2')
    assert mc.talk_to('gym_denki_04')
    mc.talk_to('denki_iono')
    mc.talk_to('denki_walksabout_3')
    mc.talk_to('denki_iono')
    assert P('denki') in mc.flags
    return {'leader': leader_after(mc, 'denki')}


def scenario_mizu(mc):
    mc.reset()
    refuse(mc, 'mizu')
    a = mc.m['auction']
    mc.talk_to('mizu_reception')
    assert mc.talk_to('gym_mizu_01')
    mc.talk_to('mizu_kofu')
    assert S('mizu', 'AUCTION_OPEN') in mc.flags
    bids = 0
    if mc.m['choice_backend'] in ('event', 'menu'):
        mc.talk_to('mizu_mc')
        mc.choose(2)                                   # don't bid: lost, back to the start price
        assert S('mizu', f'PRICE_{a["start"]}') in mc.flags and S('mizu', 'AUCTION_WON') not in mc.flags
    while S('mizu', 'AUCTION_WON') not in mc.flags:
        mc.talk_to('mizu_mc')
        if mc.m['choice_backend'] in ('event', 'menu'):
            mc.choose(0)
        bids += 1
        assert bids < 20
    mc.talk_to('mizu_kofu')
    price, = [p for p in a['levels'] if S('mizu', f'WON_AT_{p}') in mc.flags]
    assert mc.money == a['funds'] - price, (mc.money, price)
    mc.talk_to('mizu_reception')
    assert P('mizu') in mc.flags
    return {'bids': bids, 'price': price, 'tip': mc.money, 'leader': leader_after(mc, 'mizu')}


# ------------------------------------------------------------------------------------- IU (SV state machines)
def said(mc, entries=None):
    """The SV labels behind logged talk / HUD keys, in order (manifest bank_rows)."""
    rows = mc.m['bank_rows']
    return [lb for x in (mc.log if entries is None else entries) for lb in rows.get(x, [x])]


def scenario_mizu_iu(mc):
    """W25A: every SV pick path from the start; "Don't bid yet" never loses; Kofu pays 50,000 - final once."""
    import W25A_auction as A
    nodes, edges = A.graph()
    out = {}
    for path in ((2, 1), (0, 0, 0), (1, 1), (2, 2, 1)):
        mc.reset()
        F.badges_before(mc, 'mizu')
        for n in ('mizu_reception', 'gym_mizu_01', 'mizu_kofu'):
            mc.talk_to(n)
        st = A.start()
        assert S('mizu', 'AUCTION_OPEN') in mc.flags and S('mizu', f'AU_{st.key}') in mc.flags
        won = None
        for pick in path:
            mc.talk_to('mizu_mc')
            mc.choose(pick)
            step = edges[(st.key, pick)]
            want = [lb if v is None else f'{lb}@{v}' for lb, v in step.lines]
            bless = {r['bless'] for r in A.RIVALS}
            got = [x for x in said(mc) if x.startswith(('gym_mizu_020_seri_03b', 'sub_003_member')) and x not in bless]
            got = got[len(got) - len(want):] if want else []
            assert got == want[:len(got)] and len(got) == len(want), (path, got, want)
            if step.won is not None:
                won = step.won
                break
            st = step.state
            assert S('mizu', f'AU_{st.key}') in mc.flags and S('mizu', 'AUCTION_WON') not in mc.flags
        assert won and S('mizu', f'WON_AT_{won}') in mc.flags, (path, won)
        mc.talk_to('mizu_kofu')
        assert mc.money == A.wallet(won), (mc.money, won)
        mc.talk_to('mizu_kofu')                          # revisit: no second payment
        assert mc.money == A.wallet(won)
        mc.talk_to('mizu_reception')
        assert P('mizu') in mc.flags
        out['-'.join(map(str, path))] = dict(price=won, tip=mc.money)
    return out


def scenario_normal_iu(mc):
    import W25R_medali as R
    mc.reset()
    F.badges_before(mc, 'normal')
    mc.talk_to('normal_reception')
    mc.talk_to('normal_waiter')
    for i in (1, 1, 2, 1):                      # wrong dish: all four asked, SV fail lines, nothing kept
        mc.choose(i)
    assert P('normal') not in mc.flags and tuple(said(mc)[-4:]) == R.WRONG, said(mc)[-4:]
    assert not any(f.startswith(S('normal', 'ORDER_')) for f in mc.flags)
    mc.talk_to('normal_waiter')
    for i in (0, 1, 2, 1):
        mc.choose(i)
    assert P('normal') in mc.flags and tuple(said(mc)[-len(R.REVEAL):]) == R.REVEAL, said(mc)[-6:]
    return {'order': 'wrong then right; SV reveal', 'leader': leader_after(mc, 'normal')}


def scenario_ghost_iu(mc):
    import W25N_monte as N
    mc.reset()
    F.badges_before(mc, 'ghost')
    mc.talk_to('ghost_reception')
    mc.talk_to('gym_ghost_03')
    tas, lani, mcb = (next(a['btl'] for a in mc.m['actors'] if a['name'] == n) for n in
                      ('gym_ghost_01', 'gym_ghost_02', 'gym_ghost_03'))
    assert said(mc)[-1] == N.FIRST[-1], said(mc)[-1:]
    mc.choose(1)                                   # SV "Could you explain again?": briefing, the menu reopens
    assert len(mc.menus) == 1 and not mc.battles
    mc.choose(2)                                   # "Not yet": mc_cancel, closed
    assert not mc.menus and not mc.battles
    mc.talk_to('gym_ghost_03')
    assert len(mc.menus) == 1 and said(mc)[-1] != N.FIRST[-1]      # no mc_01 again (SV work stays 1)
    mc.lose_next = {lani}
    mc.choose(0)
    assert mc.battles == [tas, lani] and S('ghost', 'SHOW_LIVE') not in mc.flags
    assert S('ghost', 'DONE') not in mc.flags
    mc.talk_to('gym_ghost_03')
    mc.choose(0)                                   # restart from Tas
    assert mc.battles[2:] == [tas, lani, mcb], mc.battles
    assert S('ghost', 'DONE') in mc.flags and S('ghost', 'SHOW_ENDED') in mc.flags
    hud = said(mc, mc.hud)
    assert 'gym_ghost_020_mc_18' in hud and 'gym_ghost_020_boy_01' in hud and 'gym_ghost_020_mc_20' not in hud, hud[-4:]
    mc.talk_to('ghost_reception')
    assert P('ghost') in mc.flags
    return {'show': 'SV menu order; loss at Lani restarts from Tas; ending at once', 'leader': leader_after(mc, 'ghost')}


def scenario_esper_iu(mc):
    """W25E attempts: each start or retry of a round shows the next pre-drawn sequence (no judge: every round
    times out and fails, which is the retry path)."""
    import W25b_tests as b2
    att = (mc.m.get('esp') or {}).get('attempts')
    if not att:
        return 'single sequence (esp_attempts 1)'
    mc.reset()
    F.badges_before(mc, 'esper')
    mc.talk_to('esper_reception')
    seen = []
    for j in range(len(att['1']['sequences']) + 1):
        mc.hud.clear()
        mc.talk_to('esper_dendra')                    # first talk: rules + start; later: the retry branch
        assert mc.timer, j
        mc.run_timer()
        lines = [x for x in said(mc, mc.hud) if x.startswith('gym_esper_020_game_')]
        seq = att['1']['sequences'][j % len(att['1']['sequences'])]
        want = [f'gym_esper_020_game_{b2.ESP_LINES[e][i % 3]:02}' for i, e in enumerate(seq)]
        assert lines == want, (j, lines[:3], want[:3])
        assert S('esper', 'EX1_FAILED') in mc.flags
        seen.append(tuple(seq))
    assert len(set(seen)) == len(att['1']['sequences']) and seen[0] == seen[-1]    # rotates, then wraps
    return {'attempts': len(att['1']['sequences']), 'starts': len(seen), 'distinct': len(set(seen))}


IU_SCENARIOS = {'qa-mizu': ('mizu', scenario_mizu_iu), 'qa-normal': ('normal', scenario_normal_iu),
                'qa-ghost': ('ghost', scenario_ghost_iu), 'qa-esper': ('esper', scenario_esper_iu)}


def main(root):
    mc = Machine(root)
    assert mc.b2, 'not a b2 stage'
    report = {'stage': mc.m['stage'], 'choice': mc.m['choice_backend'], 'olive': mc.m['olive_mode'],
              'esp': mc.m.get('esp_mode'), 'static': check_static_b2(mc)}
    if mc.m.get('iu') and mc.m['choice_backend'] in ('event', 'menu'):
        for layout, (k, fn) in IU_SCENARIOS.items():
            if mc.m['layout'] in (layout, 'field'):
                report[f'iu_{k}'] = fn(mc)
        print(json.dumps(report, indent=1, default=str))
        return report
    if mc.m['layout'] == 'field' and mc.m['gate'] != 'qa-open':
        for k, fn in (('normal', scenario_normal), ('esper', scenario_esper), ('ghost', scenario_ghost),
                      ('mushi', scenario_mushi), ('kusa', scenario_kusa), ('denki', scenario_denki),
                      ('mizu', scenario_mizu)):
            report[k] = fn(mc)
        mc.reset()
        F.badges_before(mc, 'koori')
        report['koori_leader'] = 'battle' if mc.talk_to('@gym_koori_leader_01') else 'gated (DZ owns the test)'
    elif mc.m['gate'] == 'qa-open':
        for k in F.PRIOR:
            kk = k.rsplit('_', 1)[1].lower()
            mc.reset()
            F.badges_before(mc, kk)
            assert mc.talk_to(f'@gym_{kk}_leader_01'), kk
        report['qa_open'] = 'all eight leaders battle'
    print(json.dumps(report, indent=1, default=str))
    return report


if __name__ == '__main__':
    main(sys.argv[1])
