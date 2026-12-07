"""W25b: the remaining SV gym tests (Cortondo, Artazon, Levincia, Cascarrafa) and near-1:1 Medali / Alfornada /
Montenevera, as an extension of W25_gym_tests (`--tests b2`). Static builder only (no game, native job, compiler or
lock). Reads the player's SV copy; every generated file goes to the private D: stage (`private/w25/r2/...`).

v1 stages are untouched: W25_gym_tests keeps its output byte-identical unless install() is called.

What b2 adds (SV source in brackets):
  normal  SV four-step order menu at the Treasure Eatery (gym_normal_030 select_01..14, shop_01..10). Choice backend
          'event' (default): each menu is a Z-A event-result interface: command 22 [Ev_w25_<menu>] opens the menu,
          kind-10 rows [Ev_w25_<menu>, <index>] take the pick (the stock shape, e.g. Ev_sub_003_010 / Ev_sys_cats).
          The four Ev_w25_* event_ik children are the one missing native piece (spec in W25_gym_tests.md, W25C).
          Backend 'menu' (W25C, no host build): command 22 ['PokemonCenterEvent', 'W25C_<menu>'] enters a block
          prepended to the stock Center event (event_ik proto 6340) that shows the SV prompt and the stock list menu
          and sets the event result; kind-10 rows ['PokemonCenterEvent', str(base + pick)] take it (W25C_menu.py).
          Backend 'talk' keeps v1's clue shortcut. Correct order -> PASSED; wrong order -> SV's fail lines, retry.
          The dark-spot inscription is a kind-4 interact box at SV's object (no NPC), the ice cream vendor stands at
          SV's stand.
  esper   SV timed pose input via the W25T host module (flag bridge: data raises CALL flags, the host opens the SV
          window, reads the pad and answers OK / MISS system flags). Supporter talk is the fallback when W25T is off.
  ghost   SV show order audit (see W25_gym_tests.md); data unchanged apart from the audited order.
  mushi   Olive Roll: course staff, the two gate trainers at SV's gates, the olive and the goal. Olive 'host'
          (default): W25O host module pushes the olive actor and sets ..._MUSHI_OLIVE_GOAL. Olive 'walk': a kind-5
          contact box at SV's goal_pos (player-carried fallback).
  kusa    Sunflora Hide-and-Seek: keeper, ten Sunflora Pokemon NPCs at SV's gym_kusa_poke positions, five battle
          (SV gym_kusa_020_KIMAWARI_01..05 as one-Pokemon Sunflora parties), keeper passes on ten finds.
  denki   "Where in Levincia Is Mr. Walksabout?": Iono's stream base, three rounds (street, Pokemon Center, battle
          court) with Mr. Walksabout and decoys, stream hints as command-32 HUD notices, Maniac battles between
          rounds (SV denki_13/21), pass on the third find.
  mizu    Wallet errand, apprentice battle, Kofu at Porto Marinada, and the auction from SV's seri tables
          (venue/npc/item 101): bid menu (event backend; auctioneer-talk fallback), rival bidders by SV budgets,
          Kofu's funds as a money tip (command 58) after the win.
"""
import copy
import json
import math
import struct

KEYS_B2 = ('mushi', 'kusa', 'denki', 'mizu')
RELEASE_B2 = 'w25-gymtests-02'
SUNFLORA = 'DEV_KIMAWARI'

# --------------------------------------------------------------------------------------------- SV constants
# Read from the SV copy at build time (sv_inputs) and checked against these pins.
ORDER = {   # SV gym_normal_030: menu -> (prompt, options, correct index)
    'dish': ('gym_normal_030_shop_01', [f'gym_normal_030_select_{i:02}' for i in range(1, 6)], 0),
    'size': ('gym_normal_030_shop_02', [f'gym_normal_030_select_{i:02}' for i in range(6, 9)], 1),
    'cook': ('gym_normal_030_shop_03', [f'gym_normal_030_select_{i:02}' for i in range(9, 12)], 2),
    'garnish': ('gym_normal_030_shop_04', [f'gym_normal_030_select_{i:02}' for i in range(12, 15)], 1),
}
ORDER_SEQ = ('dish', 'size', 'cook', 'garnish')
KUSA_FIND_PLAIN = ('pk_001', 'pk_002', 'pk_003', 'pk_009', 'pk_010')   # SV picks five non-battle pk per test
KUSA_BATTLE = ('pk_004', 'pk_005', 'pk_006', 'pk_007', 'pk_008')       # SV's five isBattle rows
# Auction. SV: event venue/npc/item 101 (read). The player's two bid steps and Kofu's funds are not in the SV
# tables (they come from native code): ASSUMED until an SV observation; one constant each.
AUCTION_STEP = (5000, 10000)          # ASSUMED: "Bid +step" options = the two event bidders' minBidPrice
AUCTION_FUNDS = 50000                 # ASSUMED: Kofu's "fightin' funds" (mizu_19)
HUD_ICON = 'chara_001_ob_n'           # stock command-32 icon (DZ uses the same)


# W25C (--choice menu): stock-event menus through the PokemonCenterEvent intercept (W25C_menu.py). Result bases per
# menu; the kind-10 rows are ['PokemonCenterEvent', str(base + pick)].
W25C_BASE = {'Ev_w25_order_dish': 25100, 'Ev_w25_order_size': 25110, 'Ev_w25_order_cook': 25120,
             'Ev_w25_order_garnish': 25130, 'Ev_w25_ghost_ready': 25200, 'Ev_w25_mizu_bid': 25300}


class Menus:
    """One choice interface for the 'event' (W25C children), 'menu' (W25C stock intercept) and 'talk' backends.
    open(ev, variant) -> command 22; result(ev, i) -> kind-10 params; prompt_in_lua: the menu shows its own prompt."""

    def __init__(self, g, state, s, ids):
        self.g, self.state, self.s, self.ids = g, state, s, ids
        self.mode = state['choice']
        self.prompt_in_lua = self.mode == 'menu'

    def define(self, ev, prompt, options, speaker, variant=None, cancel=False):
        """W25C key record (menu mode only; the 'event' manifest 'menus' entries are written by the callers)."""
        st = self.state
        if self.mode != 'menu':
            return
        import W25C_menu as C
        name = C.key(ev[len('Ev_w25_'):] + (f'_{variant}' if variant is not None else ''))
        st.setdefault('w25c', {})[name] = dict(
            menu=ev, prompt=self.s.bank.msg(prompt), options=[self.s.bank.msg(o) for o in options], bank=self.g.BANK,
            speaker=self.ids[speaker]['npc'], base=W25C_BASE[ev], cancel=cancel, sv_prompt=prompt,
            sv_options=list(options))

    def open(self, ev, variant=None):
        if self.mode == 'menu':
            import W25C_menu as C
            return {'code': 22, 'params': [C.HOST, C.key(ev[len('Ev_w25_'):] + (
                f'_{variant}' if variant is not None else ''))]}
        return {'code': 22, 'params': [ev]}

    def result(self, ev, i):
        if self.mode == 'menu':
            import W25C_menu as C
            return [C.HOST, str(W25C_BASE[ev] + i)]
        return [ev, str(i)]


def bridge(k, name):
    """System flags shared with the host modules (persisted, scannable by w7_scan_flags)."""
    return f'CROSSOVER_SV_GYMTEST_{k.upper()}_{name}'


# ------------------------------------------------------------------------------------------------- install
def install(g, *, choice='event', olive='host', esp='host', positions=None, event_base=None, iu=False,
            esp_attempts=1, esp_reset=False):
    """Mutate the W25_gym_tests module `g` for the b2 release. Idempotent per process.
    iu: IU's SV state machines (W25A auction, W25R Medali reveal, W25N Montenevera show, IU_gyms.md); new root.
    esp_attempts: pre-drawn W25E sequences per round, rotated on each start (1 = the sealed single sequence).
    esp_reset: MK: clear a round's one-hot TRY flags when it passes (and all of them at gym DONE), as SV keeps no
    attempt state past the talk event; new root suffix t4 (same system flag table as t3)."""
    if getattr(g, '_W25B', None):
        return g._W25B
    state = dict(choice=choice, olive=olive, esp=esp, sv=None, pos=positions, event_base=event_base, iu=iu,
                 esp_attempts=esp_attempts, esp_reset=bool(esp_reset and esp_attempts > 1))
    if iu and 'script/sub_003' not in g.SV_BANKS:
        g.SV_BANKS.append('script/sub_003')            # SV rival bidder lines (sub_003_member_c/f)
    g._W25B = state
    g.RELEASE = RELEASE_B2 + g.w.TFX
    for k in KEYS_B2:
        g.GYM_TESTS[k] = dict(g.GYM_TESTS[k], implemented=True, b2=True)
    g.GYM_TESTS['normal'] = dict(g.GYM_TESTS['normal'], needs='b2: SV four-step order menu (choice backend '
                                 f'{choice}); inscription as a kind-4 interact box; SV ice cream stand.')
    g.GYM_TESTS['esper'] = dict(g.GYM_TESTS['esper'], needs='b2: SV timed pose input through the W25T host '
                                'module (flag bridge); supporter talk when W25T is off.')
    g.GYM_TESTS['mushi']['needs'] = f'b2: olive {olive} (W25O host push, or a kind-5 goal box), SV gates.'
    g.GYM_TESTS['kusa']['needs'] = 'b2: ten Sunflora Pokemon NPCs, five Sunflora battles, keeper pass.'
    g.GYM_TESTS['denki']['needs'] = 'b2: three rounds with HUD stream hints; Maniac battles between rounds.'
    g.GYM_TESTS['mizu']['needs'] = f'b2: errand + auction (choice backend {choice}); money tip (command 58).'
    g.LAYOUTS = tuple(g.LAYOUTS) + ('qa-mushi', 'qa-kusa', 'qa-denki', 'qa-mizu', 'qa-ghost')
    g.HOOK.update(sv=lambda sv, za: _sv(g, state, sv, za), scripts=lambda s, ids, entries: scripts(g, state, s, ids),
                  files=lambda *a: files(g, state, *a), manifest=lambda m, f: _manifest(g, state, m, f),
                  root=lambda profile, gate, layout: g.ROOT / ('fr' if g.w.TF20 else 'r2') / (
                      f'{choice}-{olive}-{esp}' + ('-iu' if iu else '') + (f'-a{esp_attempts}t{4 if state["esp_reset"] else 3}' if esp_attempts > 1 else '')) / (
                      f'{gate}-{layout}{g.w.TFX}') / profile,
                  system_flags=system_flags(esp, esp_attempts), used=lambda s: used_flags(g, state, s))
    g.AUTHORED.update(AUTHORED_B2)
    _bank_values(g)
    _actors(g, state)
    return state


def _bank_values(g):
    """'label@value' bank keys: the SV row with its number variables (0200/0201 counts, 0205 prices) replaced by
    the value's digits, so fixed counts and auction prices read as in SV without a native variable."""
    original = g.Bank._units

    def units(self, lang, label):
        if '@' not in label:
            return original(self, lang, label)
        from W7S_convert import convert_units
        units, _, _ = convert_units(numbered_sv_row(self, lang, label), self.allowed)
        units = list(units)
        while units and units[-1] == 0:
            units.pop()
        while units and units[-1] in (0x25B6, 0x20):
            units.pop()
        return tuple(units)
    g.Bank._units = units


def numbered_sv_row(bank, lang, label):
    base, value = label.split('@', 1)
    hit = bank.sv[lang].get(base) or bank.sv['English'].get(base)
    if hit is None:
        raise ValueError(f'SV label not found: {base}')
    units = hit[1][0]
    digits = [ord(c) for c in _number(int(value.lstrip('+')), lang)]
    out, i, found = [], 0, False
    while i < len(units):
        if units[i] == 0x10 and i + 2 < len(units) and units[i + 2] in (0x0200, 0x0201, 0x0205):
            out.extend(digits)
            i += 2 + units[i + 1]
            found = True
            continue
        out.append(units[i])
        i += 1
    if not found:
        raise ValueError(f'{label}: no number variable to fill')
    return tuple(out)


def _number(v, lang):
    if lang in ('Italian', 'German', 'Spanish', 'French'):
        return f'{v:,}'.replace(',', '.')
    return f'{v:,}'


def used_flags(g, state, s):
    """Flags referenced by b2 rows that W25's own scan does not see: map extras, timer rows, command-108 timer flags,
    and the lemon clue (only DK's gated Larry row sets it once the waiter no longer checks clues)."""
    out = {g.step('normal', 'CLUE_LEMON')}
    rows = list(s.extra) + list(state.get('timer_rows', [])) + list(s.rows.values()) + list(s.results)
    for r in rows:
        for b in r['branches']:
            for grp in b['conds']:
                out |= {c['params'][0] for c in grp if c['name'] == 'flag_condition'}
            for grp in b['cmds']:
                out |= {c['params'][0] for c in grp if c['code'] == 8}
                out |= {c['params'][1] for c in grp if c['code'] == 108}
    return out


ESP_CALLS = {1: 10, 2: 15}       # SV: exercise 1 = 10 calls, exercise 2 = 15 (read)
ESP_WINDOW_S = 2                 # SV: fixed 2.0 s per call (read)
ESP_FAIL_SCORE = -7              # SV: +1 right, -1 wrong / none; fails at <= -7 (read)
ESP_BUTTON = {'joy': 'A', 'surprise': 'B', 'anger': 'X', 'excite': 'Y'}   # SV UI_DECIDE/CANCEL read; MENU=X,
#                                                                            MAP=Y inferred (Switch defaults)
ESP_LINES = {'joy': (6, 7, 8), 'anger': (9, 10, 11), 'surprise': (12, 13, 14), 'excite': (15, 16, 17)}


def esp_call(r, i):
    return bridge('esper', f'R{r}_CALL_{i:02}')


def esp_try(r, j):
    """One-hot attempt flag of round r (system table, so the W25T3 judge can read it)."""
    return bridge('esper', f'R{r}_TRY_{j}')


def system_flags(esp='host', attempts=1):
    out = [bridge('mushi', x) for x in ('OLIVE_GOAL', 'GATE1_OPEN', 'GATE2_OPEN')]
    if esp == 'host':
        for r, n in ESP_CALLS.items():
            out += [esp_call(r, i) for i in range(1, n + 1)]
            out += [bridge('esper', f'R{r}_{x}') for x in ('PASS', 'PERFECT', 'FAIL')]
        if attempts > 1:
            out += [esp_try(r, j) for r in ESP_CALLS for j in range(attempts)]
    return out


from W25E_esp import esp_sequence, new_attempt


# --------------------------------------------------------------------------------------------- SV inputs
def sv_inputs(game, sv):
    """Everything W25b reads from the SV copy, with pins on the rows it depends on."""
    from W9_flat import Schema

    def table(path):
        return Schema(game.read_required(path + '.bfbs')).decode(game.read_required(path + '.bin'))['values']
    out = {}
    poke = {r['objectName']: r for r in table('world/data/gym/gym_kusa_poke/gym_kusa_poke_array')}
    battles = sorted(n for n, r in poke.items() if r['isBattle'])
    if tuple(battles) != KUSA_BATTLE or len(poke) != 30:
        raise ValueError('SV gym_kusa_poke changed')
    evb = {r['label']: r for r in table('world/data/battle/eventBattlePokemon/eventBattlePokemon_array')}
    out['kusa'] = {n: dict(poke[n], battle=evb.get(poke[n]['battleId'])) for n in KUSA_FIND_PLAIN + KUSA_BATTLE}
    for n in KUSA_BATTLE:
        b = out['kusa'][n]['battle']
        if not b or b['pokeData']['devId'] != SUNFLORA:
            raise ValueError(f'SV Sunflora battle row missing: {n}')
    seri = {}
    for t in ('venue', 'npc', 'item'):
        rows = table(f'world/data/gym/gym_mizu_seri_{t}/gym_mizu_seri_{t}_array')
        seri[t] = [r for r in rows if r[f'seri{t.capitalize()}TableId'] in ((101,) if t != 'npc' else (101, 102))]
    if [r['minBidPrice'] for r in seri['npc']] != [5000, 10000] or seri['item'][0]['minPrice'] != 10000:
        raise ValueError('SV gym auction rows changed')
    out['seri'] = seri
    return out


def auction(seri):
    """Deterministic SV-rule auction ladder: rival budget = item basePrice x baseBudgetRate, rival raise =
    minBidPrice. Returns the price levels and who answers each player bid."""
    item = seri['item'][0]
    rivals = sorted(({'name': r['npcName'], 'step': r['minBidPrice'],
                      'budget': int(item['basePrice'] * r['baseBudgetRate'])} for r in seri['npc']),
                    key=lambda r: r['budget'])
    start = item['minPrice']
    levels = sorted({start + i * 5000 for i in range((AUCTION_FUNDS - start) // 5000 + 1)})

    def rival_answer(price):
        for r in rivals:
            nxt = price + r['step']
            if nxt <= r['budget']:
                return r['name'], nxt
        return None, None
    return dict(start=start, levels=levels, rivals=rivals, answer={p: rival_answer(p) for p in levels},
                funds=AUCTION_FUNDS, steps=AUCTION_STEP)


def _sv(g, state, sv, za):
    from W9_archive import Game
    from sv_source import fixture_or_selected
    with Game('sv', source=fixture_or_selected()) as game:
        state['sv'] = sv_inputs(game, sv)
        if state['pos'] is None:
            import W25b_positions
            state['pos'] = W25b_positions.read(game)
    # Sunflora parties as SV-shaped trainer rows: SV gym_mushi_01 (Lv13, one Pokemon, DEV_NULL slots 2-6) is the
    # shape donor; slot 1 takes SV's gym_kusa_020_KIMAWARI_0N species, level, sex, item and moves.
    donor = copy.deepcopy(sv['trdata']['gym_mushi_01'])
    empty = next(r['poke2'] for k, r in sorted(sv['trdata'].items()) if r['poke2']['devId'] == 'DEV_NULL')
    for j in range(2, 7):                        # Compass gives gym_mushi_01 a fuller team: empty slots 2-6
        donor[f'poke{j}'] = copy.deepcopy(empty)
    for i, n in enumerate(KUSA_BATTLE, 1):
        pd = state['sv']['kusa'][n]['battle']['pokeData']
        row = copy.deepcopy(donor)
        row['trid'] = f'gym_kusa_test_{i:02}'
        row['poke1'].update(devId=pd['devId'], formId=pd['formId'], level=pd['level'], sex=pd['sex'],
                            item=pd['item'], wazaType=pd['wazaType'],
                            **{f'waza{j}': copy.deepcopy(pd[f'waza{j}']) for j in range(1, 5)})
        if row['trid'] in sv['trdata']:
            raise ValueError(f'{row["trid"]} already in SV trdata')
        sv['trdata'][row['trid']] = row
    state['sv_full'], state['za'] = sv, za
    return sv


# ----------------------------------------------------------------------------------------------- actors
def _actors(g, state):
    """New actor rows. Positions are filled at build time from W25b_positions (SV reads); 'leader' positions are
    DK-leader-relative as in v1 until DU imports the interiors."""
    A = []
    P = lambda key, fallback: ('sv', key, fallback)                       # noqa: E731
    # Medali b2: the dark-spot inscription is a position box (no NPC); the ice cream vendor moves to SV's stand.
    g.ACTORS[:] = [a for a in g.ACTORS if a['name'] != 'normal_darkspot']
    for a in g.ACTORS:
        if a['name'] == 'normal_icecream':
            a['pos'] = P('normal_icecream', a['pos'])
            a.pop('interim', None)
    # Cortondo
    A += [dict(gym='mushi', name='mushi_reception', kind='talk', donor='ol', pos=('leader', 2.5, 0.0)),
          dict(gym='mushi', name='mushi_staff', kind='talk', donor='ol', pos=P('mushi_staff', (1358.66, 108.98,
                                                                                               -1778.73))),
          dict(gym='mushi', name='mushi_olive', kind='talk', donor='sch_child_m', pos=P('mushi_ball', (
              1353.58, 110.49, -1790.30)), interim='olive actor: SV oliveball model port pending (W25O binds it)')]
    for a in g.ACTORS:
        if a['gym'] == 'mushi' and a['kind'] == 'trainer':
            key = {'gym_mushi_01': 'mushi_gate1', 'gym_mushi_02': 'mushi_gate2'}.get(a['name'])
            if key:
                a['pos'] = P(key, a['pos'])
                a.pop('interim', None)
    # Artazon
    A += [dict(gym='kusa', name='kusa_reception', kind='talk', donor='ol', pos=('leader', 2.5, 0.0)),
          dict(gym='kusa', name='kusa_keeper', kind='talk', donor='ol', pos=P('kusa_keeper', (3764.62, 153.02,
                                                                                              -1727.09)))]
    for n in KUSA_FIND_PLAIN:
        A.append(dict(gym='kusa', name=f'kusa_{n}', kind='talk', donor='sch_child_f', pokemon=SUNFLORA,
                      pos=P(f'kusa_{n}', None)))
    for i, n in enumerate(KUSA_BATTLE, 1):
        A.append(dict(gym='kusa', name=f'gym_kusa_test_{i:02}', kind='trainer', donor='sch_child_f',
                      pokemon=SUNFLORA, pk=n, pos=P(f'kusa_{n}', None)))
    # Levincia
    A += [dict(gym='denki', name='denki_reception', kind='talk', donor='ol', pos=('leader', 2.5, 0.0)),
          dict(gym='denki', name='denki_iono', kind='talk', donor='sch_young_f', pos=P('denki_base', (
              4060.0, 42.83, -2533.5)), interim='Iono stand-in class until W24 ports her SV model')]
    for r in (1, 2, 3):
        A.append(dict(gym='denki', name=f'denki_walksabout_{r}', kind='talk', donor='businessman',
                      pos=P(f'denki_round{r}', None)))
        for d in (1, 2):
            A.append(dict(gym='denki', name=f'denki_decoy_{r}{d}', kind='talk', donor=('backpacker', 'musician')[d - 1],
                          pos=P(f'denki_round{r}_decoy{d}', None)))
    # Cascarrafa
    A += [dict(gym='mizu', name='mizu_reception', kind='talk', donor='ol', pos=P('mizu_reception', (
              1521.32, 200.04, -2792.17))),
          dict(gym='mizu', name='mizu_kofu', kind='talk', donor='backpacker', pos=P('mizu_kofu', (
              475.41, 35.86, -3061.99)), interim='market Kofu stand-in class until W24 ports his SV model'),
          dict(gym='mizu', name='mizu_mc', kind='talk', donor='waiter', pos=P('mizu_mc', None)),
          dict(gym='mizu', name='mizu_bidder_1', kind='talk', donor='sch_senior_m', pos=P('mizu_bidder_1', None)),
          dict(gym='mizu', name='mizu_bidder_2', kind='talk', donor='sch_senior_f', pos=P('mizu_bidder_2', None))]
    for a in g.ACTORS:
        if a['name'] == 'gym_mizu_01':
            a['pos'] = P('mizu_apprentice', (472.95, 35.87, -3059.92))
            a.pop('interim', None)
    g.ACTORS.extend(A)
    for a in g.ACTORS:
        if a['name'].startswith('gym_denki_0'):
            a['pos'] = P(f'denki_{a["name"][-2:]}', a['pos'])
    g.QA_RINGS.update({
        'qa-normal': ['@leader', 'normal_reception', 'normal_taxi', '#normal_darkspot', 'normal_icecream',
                      'normal_waiter'],
        'qa-mushi': ['mushi_reception', 'mushi_staff', 'gym_mushi_01', 'gym_mushi_02', 'mushi_olive',
                     '#mushi_goal'],
        'qa-kusa': ['kusa_keeper'] + [f'kusa_{n}' for n in KUSA_FIND_PLAIN[:2]] +
                   [f'gym_kusa_test_{i:02}' for i in (1, 2)] + ['kusa_reception'],
        'qa-denki': ['denki_iono', 'denki_walksabout_1', 'denki_decoy_11', 'gym_denki_02', 'denki_walksabout_2',
                     'gym_denki_04', 'denki_walksabout_3', 'denki_reception'],
        'qa-mizu': ['mizu_reception', 'gym_mizu_01', 'mizu_kofu', 'mizu_mc', 'mizu_bidder_1', 'mizu_bidder_2'],
        'qa-ghost': ['ghost_reception', 'gym_ghost_03', 'gym_ghost_01', 'gym_ghost_02'],
    })
    centre = state.setdefault('centre', {})
    g.QA_CENTRE.update({'qa-mushi': (1380.0, 108.98, -1800.0), 'qa-kusa': (3760.0, 153.02, -1730.0),
                        'qa-denki': (4060.0, 42.83, -2536.0), 'qa-mizu': (474.0, 35.87, -3064.0),
                        'qa-ghost': (2753.93, 491.32, -4010.0)})
    # placements(): resolve ('sv', key, fallback) before the stock resolver sees it.
    original = g.placements

    def placements(m, layout):
        for a in g.ACTORS:
            if isinstance(a['pos'], tuple) and a['pos'] and a['pos'][0] == 'sv':
                _, key, fb = a['pos']
                hit = (state['pos'] or {}).get(key)
                if hit is None and fb is None:
                    raise ValueError(f'W25b position missing from the SV read: {key}')
                a['_svpos'] = key
                a['pos'] = tuple(hit if hit is not None else fb)
                if hit is None:
                    a['interim'] = a.get('interim') or f'SV position {key} not read; fallback used'
        out, centre = original(m, layout)
        state['placed'] = dict(out)
        return out, centre
    g.placements = placements
    centre.update(done=True)


# ------------------------------------------------------------------------------------------------ scripts
def scripts(g, state, s, ids):
    on, off, SET, BATTLE, branch, step, passed = g.on, g.off, g.SET, g.BATTLE, g.branch, g.step, g.passed
    W = lambda n: ids[n]['flag']                                             # noqa: E731
    cmd = lambda code, *p: {'code': code, 'params': list(p) or None}         # noqa: E731
    hud = lambda *labels: cmd(32, g.BANK, s.bank.msg(*labels), 'TRUE', HUD_ICON)   # noqa: E731
    choice = state['choice']
    mn = Menus(g, state, s, ids)
    menu_backend = choice in ('event', 'menu')

    # ======================================================================= Medali: SV order menu (b2)
    k = 'normal'
    T = step(k, 'TALKED')
    clues = [step(k, c) for c in ('CLUE_MEDIUM', 'CLUE_FIREBLAST', 'CLUE_RICEBALL', 'CLUE_LEMON')]
    # Inscription: kind-4 interact box at SV's dark-spot object (pos registry row added in files()).
    s.extra.append({'kind': 4, 'params': ['pos_pld_w25_normal_darkspot'], 'branches': [
        branch([on(T)], SET(clues[1]), s.talk('normal_waiter', 'gym_normal_020_fall_01')),
        branch([], s.talk('normal_waiter', 'gym_normal_020_fall_01'))]})
    if menu_backend:
        ORD = {m: [step(k, f'ORDER_{m.upper()}_OK')] for m in ORDER_SEQ}
        wrong = step(k, 'ORDER_WRONG')
        reset = [SET(f[0], False) for f in ORD.values()] + [SET(wrong, False)]
        menus = {}
        for idx, m in enumerate(ORDER_SEQ):
            prompt, options, right = ORDER[m]
            nxt = ORDER_SEQ[idx + 1] if idx + 1 < len(ORDER_SEQ) else None
            picks = []
            for i, opt in enumerate(options):
                then = [SET(ORD[m][0])] if i == right else [SET(wrong)]
                if nxt:
                    if not mn.prompt_in_lua:
                        then.append(s.talk('normal_waiter', ORDER[nxt][0]))
                    then.append(mn.open(f'Ev_w25_order_{nxt}'))
                picks.append((opt, then))
            menus[m] = picks
        # The last menu's rows decide: all four right -> PASSED, else SV's regular-dish fail and a clean retry.
        _, options, right = ORDER['garnish']
        state.setdefault('menus', {})
        for m in ORDER_SEQ:
            ev = f'Ev_w25_order_{m}'
            state['menus'][ev] = dict(prompt=ORDER[m][0], options=ORDER[m][1], bank=g.BANK)
            mn.define(ev, ORDER[m][0], ORDER[m][1], 'normal_waiter')
            picks = menus[m]
            for i, (_, then) in enumerate(picks):
                if m != 'garnish':
                    s.extra.append({'kind': 10, 'params': mn.result(ev, i), 'branches': [branch([on(T)], *then)]})
                    continue
                ok = [on(T), on(ORD['dish'][0]), on(ORD['size'][0]), on(ORD['cook'][0]), off(wrong)]
                rows = []
                if i == right and state.get('iu'):     # IU: SV's reveal (W25R_medali.REVEAL; waiter, chef, *rumble*)
                    import W25R_medali as R
                    rows.append(branch(ok, SET(passed(k)), *reset, s.talk('normal_waiter', *R.REVEAL)))
                elif i == right:
                    rows.append(branch(ok, SET(passed(k)), *reset, s.talk(
                        'normal_waiter', 'gym_normal_030_shop_05', 'gym_normal_030_shop_07', 'gym_normal_030_cook_01',
                        'gym_normal_030_system_03', 'gym_normal_030_shop_06', 'gym_normal_030_shop_08',
                        'gym_normal_030_shop_09', 'gym_normal_030_shop_10')))
                rows.append(branch([on(T)], *reset, s.talk(
                    'normal_waiter', 'gym_normal_030_shop_05', 'gym_normal_030_system_01', 'gym_normal_030_shop_06',
                    'gym_normal_030_system_02')))
                s.extra.append({'kind': 10, 'params': mn.result(ev, i), 'branches': rows})
        s.rows['normal_waiter'] = {'kind': 1, 'params': [ids['normal_waiter']['npc']], 'branches': [
            branch([on(passed(k))], s.talk('normal_waiter', 'gym_normal_030_shop_09', 'gym_normal_030_shop_10')),
            branch([on(T)], s.talk('normal_waiter', 'gym_normal_030_shop_00') if mn.prompt_in_lua else s.talk(
                'normal_waiter', 'gym_normal_030_shop_00', 'gym_normal_030_shop_01'), mn.open('Ev_w25_order_dish')),
            branch([], s.talk('normal_waiter', 'popup_normal_takararest_01'))]}
    # ======================================================================= Alfornada: SV timed exercise
    if state['esp'] == 'host':
        esper_host(g, state, s, ids, hud)
    # ======================================================================= Montenevera: SV show order
    ghost_show(g, state, s, ids, hud)
    # ======================================================================= Cortondo: Olive Roll
    k = 'mushi'
    T, GOAL = step(k, 'TALKED'), bridge(k, 'OLIVE_GOAL')
    g1, g2 = 'gym_mushi_01', 'gym_mushi_02'
    G1, G2 = bridge(k, 'GATE1_OPEN'), bridge(k, 'GATE2_OPEN')    # read by W25O (the Smoliv walls step aside)
    s.npc('mushi_reception',
          branch([on(passed(k))], s.talk('mushi_reception', 'gym_mushi_030_receptionist_01',
                                         'gym_mushi_030_receptionist_02', 'gym_mushi_030_receptionist_03')),
          branch([], s.talk('mushi_reception', *[f'gym_mushi_010_receptionist_{x}' for x in (
              '03', '04', 'history', '05', '06', 'map', '07')])))
    st = 'mushi_staff'
    s.npc(st,
          branch([on(passed(k))], s.talk(st, 'gym_mushi_020_trainer_14')),
          branch([on(GOAL)], SET(passed(k)), s.talk(st, 'gym_mushi_020_trainer_12', 'gym_mushi_020_trainer_13',
                                                     'gym_mushi_020_trainer_14')),
          branch([on(T)], s.talk(st, 'gym_mushi_020_trainer_07', 'gym_mushi_020_trainer_03',
                                 'gym_mushi_020_trainer_11')),
          branch([], SET(T), s.talk(st, *[f'gym_mushi_020_trainer_{i:02}' for i in (1, 2, 3, 4, 5)])))
    s.npc('mushi_olive', branch([on(T)], s.talk('mushi_olive', 'mushi_olive_push')),
          branch([], s.talk('mushi_olive', 'mushi_gate_wait')))
    for n, gate, intro, after in ((g1, G1, ('gym_mushi_020_trainer_08', 'gym_mushi_020_trainer_09'),
                                   ('gym_mushi_020_trainer_10', 'gym_mushi_020_trainer_21')),
                                  (g2, G2, ('gym_mushi_020_trainer_19',), ('gym_mushi_020_trainer_20',))):
        s.rows[n] = {'kind': 1, 'params': [ids[n]['npc']], 'branches': [
            branch([on(W(n))], s.talk(n, after[-1])), branch([on(T)], s.talk(n, *intro), BATTLE(ids[n]['btl'])),
            branch([], s.talk(n, 'mushi_gate_wait'))]}
        for r in s.results:
            if r['params'] == [ids[n]['btl']]:
                r['branches'][0]['cmds'][0] += [SET(gate), hud(after[0])]
    if state['olive'] == 'walk':
        s.extra.append({'kind': 5, 'params': ['pos_pld_w25_mushi_goal'], 'branches': [
            branch([on(T), on(W(g1)), on(W(g2)), off(GOAL)], SET(GOAL), s.talk(st, 'mushi_goal'))]})
    # ======================================================================= Artazon: Sunflora hide-and-seek
    k = 'kusa'
    T = step(k, 'TALKED')
    found = {n: step(k, f'FOUND_{n.upper()}') for n in KUSA_FIND_PLAIN + KUSA_BATTLE}
    s.npc('kusa_reception',
          branch([on(passed(k))], s.talk('kusa_reception', 'gym_kusa_030_receptionist_03')),
          branch([], s.talk('kusa_reception', 'gym_kusa_020_receptionist_02', 'gym_kusa_020_receptionist_03',
                            'gym_kusa_020_receptionist_05', 'gym_kusa_020_receptionist_09')))
    s.npc('kusa_keeper',
          branch([on(passed(k))], s.talk('kusa_keeper', 'gym_kusa_030_keeper_01')),
          branch([on(T), *(on(f) for f in found.values())], SET(passed(k)), s.talk(
              'kusa_keeper', 'gym_kusa_020_keeper_04', 'gym_kusa_020_keeper_05')),
          branch([on(T)], s.talk('kusa_keeper', 'gym_kusa_020_keeper_03@10')),
          branch([], SET(T), s.talk('kusa_keeper', 'gym_kusa_020_keeper_01', 'gym_kusa_020_keeper_06',
                                    'gym_kusa_020_keeper_07', 'gym_kusa_020_keeper_09', 'gym_kusa_020_keeper_10@10',
                                    'gym_kusa_020_keeper_11')))
    for n in KUSA_FIND_PLAIN:
        name = f'kusa_{n}'
        s.npc(name, branch([on(found[n])], s.talk(name, 'kusa_cry')),
              branch([on(T)], SET(found[n]), s.talk(name, 'kusa_cry', 'kusa_found')),
              branch([], s.talk(name, 'kusa_cry')))
    for i, n in enumerate(KUSA_BATTLE, 1):
        name = f'gym_kusa_test_{i:02}'
        s.rows[name] = {'kind': 1, 'params': [ids[name]['npc']], 'branches': [
            branch([on(found[n])], s.talk(name, 'kusa_cry')),
            branch([on(T)], s.talk(name, 'kusa_cry'), BATTLE(ids[name]['btl'])),
            branch([], s.talk(name, 'kusa_cry'))]}
        s.victory(name, SET(found[n]), hud('kusa_found'))
    # ======================================================================= Levincia: Mr. Walksabout
    k = 'denki'
    T, R = step(k, 'TALKED'), {r: step(k, f'ROUND{r}_FOUND') for r in (1, 2, 3)}
    m2, m4 = 'gym_denki_02', 'gym_denki_04'
    iono = 'denki_iono'
    s.npc('denki_reception',
          branch([on(passed(k))], s.talk('denki_reception', 'gym_denki_020_denki_d_07')),
          branch([], s.talk('denki_reception', *[f'gym_denki_010_receptionist_{i:02}' for i in (3, 4, 5, 6, 8)])))
    s.npc(iono,
          branch([on(passed(k))], s.talk(iono, 'gym_denki_020_denki_d_06', 'gym_denki_020_denki_d_07')),
          branch([on(R[3])], SET(passed(k)), s.talk(iono, 'gym_denki_020_denki_d_04', 'gym_denki_020_denki_d_05',
                                                    'gym_denki_020_denki_d_06', 'gym_denki_020_denki_d_07')),
          branch([on(W(m4))], s.talk(iono, 'gym_denki_020_denki_22', 'gym_denki_020_denki_23',
                                     'gym_denki_020_denki_24', 'gym_denki_020_denki_25'),
                 hud('gym_denki_020_denki_25')),
          branch([on(R[2])], s.talk(iono, 'gym_denki_020_denki_20', 'gym_denki_020_denki_21')),
          branch([on(W(m2))], s.talk(iono, 'gym_denki_020_denki_14', 'gym_denki_020_denki_15',
                                     'gym_denki_020_denki_16', 'gym_denki_020_denki_17'),
                 hud('gym_denki_020_denki_17')),
          branch([on(R[1])], s.talk(iono, 'gym_denki_020_denki_12', 'gym_denki_020_denki_13')),
          branch([on(T)], s.talk(iono, 'gym_denki_020_denki_28', 'gym_denki_020_denki_29'),
                 hud('gym_denki_020_denki_28')),
          branch([], SET(T), s.talk(iono, *[f'gym_denki_015_denki_{i:02}' for i in (0, 1, 2, 3, 4, 5, 6, 7, 8)],
                                    'gym_denki_015_denki_20', 'gym_denki_015_denki_18', 'gym_denki_015_denki_10',
                                    'gym_denki_015_denki_11', 'gym_denki_015_denki_13', 'gym_denki_020_denki_31',
                                    'gym_denki_020_head_teacher_00', 'gym_denki_020_denki_32',
                                    'gym_denki_020_denki_28', 'gym_denki_020_denki_29', 'gym_denki_020_denki_30'),
                 hud('gym_denki_020_denki_28')))
    gate = {1: [on(T)], 2: [on(W(m2))], 3: [on(W(m4))]}
    found_line = {1: ('gym_denki_020_head_teacher_01', 'gym_denki_020_denki_10'),
                  2: ('gym_denki_020_head_teacher_02', 'gym_denki_020_denki_18'),
                  3: ('gym_denki_020_head_teacher_03',)}
    for r in (1, 2, 3):
        n = f'denki_walksabout_{r}'
        s.npc(n, branch([on(R[r])], s.talk(n, found_line[r][0])),
              branch(gate[r], SET(R[r]), s.talk(n, *found_line[r]), hud(found_line[r][-1])),
              branch([], s.talk(n, 'denki_walksabout_idle')))
        for d in (1, 2):
            dn = f'denki_decoy_{r}{d}'
            s.npc(dn, branch(gate[r] + [off(R[r])], s.talk(dn, 'gym_denki_020_denki_26', 'gym_denki_020_denki_27')),
                  branch([], s.talk(dn, 'denki_decoy_idle')))
    for n, need, intro in ((m2, R[1], 'gym_denki_020_mania_b_01'), (m4, R[2], 'gym_denki_020_mania_d_01')):
        s.rows[n] = {'kind': 1, 'params': [ids[n]['npc']], 'branches': [
            branch([on(W(n))], s.talk(n, g.trmsg(n, 'LOSE'))),
            branch([on(need)], s.talk(n, intro), BATTLE(ids[n]['btl'])),
            branch([], s.talk(n, 'denki_maniac_wait'))]}
    # ======================================================================= Cascarrafa: errand + auction
    k = 'mizu'
    T, WALLET, AUCT = step(k, 'TALKED'), step(k, 'WALLET_RETURNED'), step(k, 'AUCTION_OPEN')
    WON, TIPPED = step(k, 'AUCTION_WON'), step(k, 'TIP_PAID')
    app, kofu, mc = 'gym_mizu_01', 'mizu_kofu', 'mizu_mc'
    a = auction(state['sv']['seri'])
    state['auction'] = a
    s.npc('mizu_reception',
          branch([on(passed(k))], s.talk('mizu_reception', 'gym_mizu_030_receptionist_03')),
          branch([on(WON)], SET(passed(k)), s.talk('mizu_reception', 'gym_mizu_030_receptionist_01',
                                                    'gym_mizu_030_receptionist_02', 'gym_mizu_030_receptionist_03')),
          branch([on(T)], s.talk('mizu_reception', 'gym_mizu_020_receptionist_01', 'gym_mizu_020_receptionist_02')),
          branch([], SET(T), s.talk('mizu_reception', *[f'gym_mizu_010_receptionist_{x}' for x in (
              '01', '02', '03', '04a', '05', '06', '07', '08b', '09', '10', '11', '12')])))
    s.rows[app] = {'kind': 1, 'params': [ids[app]['npc']], 'branches': [
        branch([on(W(app))], s.talk(app, 'gym_mizu_020_trainer_07')),
        branch([on(T)], s.talk(app, 'gym_mizu_020_trainer_02', 'gym_mizu_020_trainer_03', 'gym_mizu_020_trainer_04',
                               'gym_mizu_020_select_a', 'gym_mizu_020_trainer_06'), BATTLE(ids[app]['btl'])),
        branch([], s.talk(app, 'gym_mizu_020_trainer_02'))]}
    price = {p: step(k, f'PRICE_{p}') for p in a['levels']}
    mine = {p: step(k, f'MINE_{p}') for p in a['levels']}   # player holds the top bid at p
    open_lines = ('gym_mizu_020_seri_01', f'gym_mizu_020_seri_02@{a["start"]}')
    if state.get('iu'):     # IU: SV's auction state machine (W25A_auction.py); the First menu prompt is seri_02
        import W25A_auction as A
        iu_nodes, iu_edges = A.graph()
        iu_flag = {key: step(k, f'AU_{key}') for key in iu_nodes}
        sold, start_flag, open_lines = A.outcomes()['wins'], iu_flag[A.start().key], ('gym_mizu_020_seri_01',)
        a = dict(a, funds=A.FUNDS, start=A.START_PRICE, iu=dict(wins=sold, states=len(iu_nodes)))
        state['auction'] = a
    else:
        sold, start_flag = _sold_prices(a), price[a['start']]
    s.npc(kofu,
          branch([on(TIPPED)], s.talk(kofu, 'gym_mizu_020_mizu_24', 'gym_mizu_020_mizu_25')),
          *[branch([on(step(k, f'WON_AT_{q}'))], SET(TIPPED), cmd(58, str(a['funds'] - q)),
                   s.talk(kofu, 'gym_mizu_020_mizu_20', 'gym_mizu_020_mizu_21', 'gym_mizu_020_system_02',
                          'gym_mizu_020_mizu_22', 'gym_mizu_020_mizu_23', 'gym_mizu_020_mizu_24',
                          'gym_mizu_020_mizu_25')) for q in sold],
          branch([on(AUCT)], s.talk(kofu, 'gym_mizu_020_mizu_16')),
          branch([on(W(app))], SET(WALLET), SET(AUCT), SET(start_flag),
                 s.talk(kofu, 'gym_mizu_020_mizu_01', 'gym_mizu_020_trainer_08', 'gym_mizu_020_mizu_02',
                        'gym_mizu_020_select_01', 'gym_mizu_020_system_01', 'gym_mizu_020_mizu_03',
                        'gym_mizu_020_mizu_04', 'gym_mizu_020_mizu_05', 'gym_mizu_020_mizu_06', 'gym_mizu_020_mizu_07',
                        'gym_mizu_020_mizu_08', 'gym_mizu_020_shop_01', 'gym_mizu_020_mizu_09', 'gym_mizu_020_shop_02',
                        'gym_mizu_020_mizu_10', 'gym_mizu_020_mizu_11', 'gym_mizu_020_mizu_12', 'gym_mizu_020_mizu_13',
                        'gym_mizu_020_mizu_14', 'gym_mizu_020_mizu_15', 'gym_mizu_020_mizu_16',
                        'gym_mizu_020_select_04', 'gym_mizu_020_mizu_18', 'gym_mizu_020_mizu_19', *open_lines)),
          branch([on(T)], s.talk(kofu, 'gym_mizu_020_mizu_26', 'gym_mizu_020_mizu_27', 'gym_mizu_020_mizu_28',
                                 'gym_mizu_020_mizu_29')),
          branch([], s.talk(kofu, 'gym_mizu_020_mizu_27')))
    if state.get('iu'):
        return _iu_auction(g, state, s, ids, mn, menu_backend, iu_nodes, iu_edges, iu_flag, AUCT, WON)
    # One bid at price p by the player (step = AUCTION_STEP[i]); the rival answers by SV budget rule.
    bid_cmds = {}
    for p in a['levels']:
        for i, st in enumerate(a['steps']):
            q = p + st
            if q > a['funds'] or q not in price:
                continue
            who, rq = a['answer'][q]
            cmds = [SET(price[p], False), SET(mine.get(p, ''), False) if p in mine else None]
            cmds = [c for c in cmds if c]
            if who is None:      # no rival can go higher: sold to the player at q
                cmds += [SET(WON), SET(step(k, f'WON_AT_{q}')), SET(AUCT, False), s.talk(mc, f'gym_mizu_020_seri_03b@{q}',
                                                            f'gym_mizu_020_seri_04a@{q}')]
            else:
                cmds += [SET(price[rq]), s.talk(mc, f'gym_mizu_020_seri_03b@{q}', f'gym_mizu_020_seri_03a@{rq}')]
            bid_cmds[(p, i)] = cmds
    menu_conds = lambda p: [on(AUCT), on(price[p])]                          # noqa: E731
    if menu_backend:
        ev = 'Ev_w25_mizu_bid'
        state.setdefault('menus', {})[ev] = dict(prompt='gym_mizu_020_seri_system_01@price', bank=g.BANK, options=[
            'gym_mizu_020_seri_select_01@+%d' % a['steps'][0], 'gym_mizu_020_seri_select_02@+%d' % a['steps'][1],
            'gym_mizu_020_seri_select_03'])
        for p in a['levels']:       # one W25C key per price: the prompt carries the current price
            mn.define(ev, f'gym_mizu_020_seri_system_01@{p}', state['menus'][ev]['options'], mc, variant=p)
        for i in range(len(a['steps'])):
            s.extra.append({'kind': 10, 'params': mn.result(ev, i), 'branches': [
                branch(menu_conds(p), *bid_cmds[(p, i)]) for p in a['levels'] if (p, i) in bid_cmds]})
        # "Don't bid yet": the rival takes it at the current price -> SV failure, retry from the start price.
        s.extra.append({'kind': 10, 'params': mn.result(ev, 2), 'branches': [
            branch(menu_conds(p), SET(price[p], False), SET(price[a['start']]),
                   s.talk(mc, 'mizu_auction_lost', *open_lines)) for p in a['levels']]})
        s.npc(mc, branch([on(WON)], s.talk(mc, 'mizu_auction_closed')),
              *[branch(menu_conds(p), mn.open(ev, p)) if mn.prompt_in_lua else
                branch(menu_conds(p), s.talk(mc, f'gym_mizu_020_seri_system_01@{p}'), cmd(22, ev))
                for p in a['levels']],
              branch([], s.talk(mc, 'mizu_auction_closed')))
    else:   # talk fallback: each auctioneer talk = "Bid +first step"
        s.npc(mc, branch([on(WON)], s.talk(mc, 'mizu_auction_closed')),
              *[branch(menu_conds(p), *bid_cmds[(p, 0)]) for p in a['levels'] if (p, 0) in bid_cmds],
              branch([], s.talk(mc, 'mizu_auction_closed')))
    for d in (1, 2):
        n = f'mizu_bidder_{d}'
        s.npc(n, branch([], s.talk(n, 'mizu_bidder_idle')))
    # Pending (b)/(c) trainers keep v1's one-shot rows (gym_mushi_03, gym_denki_01/03).


def esper_host(g, state, s, ids, hud):
    """SV Emotional Spectrum Practice on the stock athletic timer (command 108; kind-72 rows by seconds remaining,
    kind 71 on timeout) with the W25T host judging the face-button pose inside each 2 s window."""
    on, off, SET, branch, step = g.on, g.off, g.SET, g.branch, g.step
    cmd = lambda code, *p: {'code': code, 'params': list(p) or None}      # noqa: E731
    k, d = 'esper', 'esper_dendra'
    T, RULES, DONE, TOLD = (step(k, x) for x in ('TALKED', 'RULES', 'DONE', 'DONE_TOLD'))
    B1, B2 = ids['gym_esper_01']['flag'], ids['gym_esper_02']['flag']
    ACT = {r: step(k, f'EX{r}_ACTIVE') for r in ESP_CALLS}
    EXD = {r: step(k, f'EX{r}_DONE') for r in ESP_CALLS}
    EXF = {r: step(k, f'EX{r}_FAILED') for r in ESP_CALLS}
    seconds = {r: ESP_WINDOW_S * n + 3 for r, n in ESP_CALLS.items()}
    seqs = state['esp_seq'] = {r: new_attempt(r, seed='w25b-esp') for r in ESP_CALLS}
    n_try = state.get('esp_attempts', 1)
    if n_try > 1:       # IU: one pre-drawn W25E sequence per attempt; each start/retry rotates the one-hot TRY flag
        from W25E_esp import attempts
        tries = state['esp_attempts_seq'] = {r: attempts(r, n_try) for r in ESP_CALLS}
        TRY = {r: [esp_try(r, j) for j in range(n_try)] for r in ESP_CALLS}
        state['esp_try_flags'] = TRY

    def start(r):
        resets = [SET(esp_call(r, i), False) for i in range(1, ESP_CALLS[r] + 1)]
        resets += [SET(bridge(k, f'R{r}_{x}'), False) for x in ('PASS', 'PERFECT', 'FAIL')]
        return [*resets, SET(EXD[r], False), SET(EXF[r], False), cmd(108, str(seconds[r]), ACT[r])]
    s.rows[d] = {'kind': 1, 'params': [ids[d]['npc']], 'branches': [
        branch([on(TOLD)], s.talk(d, 'gym_esper_030_trainer_01', 'gym_esper_030_trainer_02')),
        branch([on(DONE)], SET(TOLD), s.talk(d, 'gym_esper_020_trainer_13', 'gym_esper_020_trainer_14',
                                              'gym_esper_020_trainer_15')),
        branch([on(EXD[2])], s.talk(d, 'gym_esper_020_trainer_24')),
        branch([on(B1), on(EXF[2])], SET(EXF[2], False), s.talk(d, 'gym_esper_020_trainer_18',
                                                                 'gym_esper_020_trainer_05', 'gym_esper_020_trainer_06'), *start(2)),
        branch([on(B1), off(ACT[2])], s.talk(d, 'gym_esper_020_trainer_10', 'gym_esper_020_trainer_11'), *start(2)),
        branch([on(EXD[1])], s.talk(d, 'gym_esper_020_trainer_09')),
        branch([on(EXF[1])], SET(EXF[1], False), s.talk(d, 'gym_esper_020_trainer_18', 'gym_esper_020_trainer_05',
                                                         'gym_esper_020_trainer_06'), *start(1)),
        branch([on(RULES), off(ACT[1])], s.talk(d, 'gym_esper_020_trainer_18', 'gym_esper_020_trainer_05',
                                                'gym_esper_020_trainer_06'), *start(1)),
        branch([on(T), off(RULES)], SET(RULES), s.talk(d, *[f'gym_esper_020_trainer_{i:02}' for i in (
            1, 2, 3, 25, 26, 4, 5, 6)]), *start(1)),
        branch([], s.talk(d, 'popup_gymtest_04'))]}
    if n_try > 1:
        s.rows[d]['branches'] = [x for b in s.rows[d]['branches'] for x in _rotate(b, ACT, TRY, on, off, SET)]
    for emo in ('joy', 'anger', 'surprise', 'excite'):
        fan = f'esper_fan_{emo}'
        s.rows[fan] = {'kind': 1, 'params': [ids[fan]['npc']], 'branches': [
            branch([], s.talk(fan, f'gym_esper_020_{g.actor(fan)["speech"]}'))]}
    for n, gate, post in (('gym_esper_01', EXD[1], 'popup_esperl_npc_01'), ('gym_esper_02', EXD[2],
                                                                            'popup_esperl_npc_03')):
        s.rows[n] = {'kind': 1, 'params': [ids[n]['npc']], 'branches': [
            branch([on(ids[n]['flag'])], s.talk(n, g.trmsg(n, 'LOSE'))),
            branch([on(gate)], g.BATTLE(ids[n]['btl'])), branch([], s.talk(n, post))]}
    for r_ in s.results:
        if r_['params'] == [ids['gym_esper_02']['btl']]:
            grp = r_['branches'][0]['cmds'][0]
            if SET(DONE) not in grp:
                grp.append(SET(DONE))
            if n_try > 1 and state['esp_reset']:        # MK: SV's attempt state ends with the test
                grp += [SET(f, False) for r in ESP_CALLS for f in TRY[r]]
    timer = state.setdefault('timer_rows', [])
    clear = lambda r: [SET(f, False) for f in TRY[r]] if n_try > 1 and state['esp_reset'] else []      # noqa: E731
    for r, n in ESP_CALLS.items():
        FAIL, PASS, PERF = (bridge(k, f'R{r}_{x}') for x in ('FAIL', 'PASS', 'PERFECT'))
        for i, emo in enumerate(seqs[r], 1):
            line = lambda e: f'gym_esper_020_game_{ESP_LINES[e][(i - 1) % 3]:02}'          # noqa: E731
            shows = ([branch([on(ACT[r]), on(TRY[r][j])], hud(line(tries[r][j][i - 1])), SET(esp_call(r, i)))
                      for j in range(n_try)] if n_try > 1 else [branch([on(ACT[r])], hud(line(emo)), SET(esp_call(r, i)))])
            timer.append({'kind': 72, 'params': [str(seconds[r] - 2 - ESP_WINDOW_S * (i - 1))], 'branches': [
                branch([on(ACT[r]), on(FAIL)], cmd(110), SET(ACT[r], False), SET(EXF[r]),
                       hud('gym_esper_020_trainer_16')), *shows]})
        good, ok = ('gym_esper_020_trainer_27', 'gym_esper_020_trainer_08') if r == 1 else (
            'gym_esper_020_trainer_28', 'gym_esper_020_trainer_12')
        timer.append({'kind': 71, 'params': None, 'branches': [
            branch([on(ACT[r]), on(PERF)], SET(ACT[r], False), SET(EXD[r]), *clear(r), hud(good)),
            branch([on(ACT[r]), on(PASS)], SET(ACT[r], False), SET(EXD[r]), *clear(r), hud(ok)),
            branch([on(ACT[r])], SET(ACT[r], False), SET(EXF[r]), hud('gym_esper_020_trainer_16'))]})


def _rotate(b, ACT, TRY, on, off, SET):
    """IU: a Dendra branch that starts round r (command 108 on ACT[r]) becomes one branch per current attempt: the
    first start (no TRY flag on) takes attempt 0, each later start (a retry) the next attempt, cyclically."""
    r = next((r for r, f in ACT.items() for c in b['cmds'][0] if c['code'] == 108 and c['params'][1] == f), None)
    if r is None:
        return [b]
    n = len(TRY[r])
    out = [dict(conds=b['conds'] + [off(f) for f in TRY[r]], cmds=[[SET(TRY[r][0])] + b['cmds'][0]])]
    for j in range(n):
        out.append(dict(conds=b['conds'] + [on(TRY[r][j])],
                        cmds=[[SET(TRY[r][j], False), SET(TRY[r][(j + 1) % n])] + b['cmds'][0]]))
    return out[1:] + out[:1]


def ghost_show(g, state, s, ids, hud):
    """Montenevera in SV order (audit 2026-11-30): MC briefing, ready prompt, three chained battles (SV: three in a
    row, a loss restarts the show), the show ending, then the receptionist. Only doubles-only lines are dropped."""
    on, off, SET, branch, step, passed = g.on, g.off, g.SET, g.branch, g.step, g.passed
    cmd = lambda code, *p: {'code': code, 'params': list(p) or None}      # noqa: E731
    k = 'ghost'
    T, BRIEF, LIVE, DONE, ENDED = (step(k, x) for x in ('TALKED', 'STAGE', 'SHOW_LIVE', 'DONE', 'SHOW_ENDED'))
    mc, tas, lani = 'gym_ghost_03', 'gym_ghost_01', 'gym_ghost_02'
    W = lambda n: ids[n]['flag']                                          # noqa: E731
    L = lambda *xs: [f'gym_ghost_020_{x}' for x in xs]                    # noqa: E731
    rec = 'ghost_reception'
    s.rows[rec] = {'kind': 1, 'params': [ids[rec]['npc']], 'branches': [
        branch([on(passed(k))], s.talk(rec, 'gym_ghost_040_receptionist_00')),
        branch([on(ENDED)], SET(passed(k)), s.talk(rec, 'gym_ghost_030_receptionist_01',
                                                    'gym_ghost_030_receptionist_02', 'gym_ghost_030_receptionist_03')),
        branch([on(T)], s.talk(rec, *L('receptionist_01', 'receptionist_02', 'receptionist_03', 'receptionist_04'))),
        branch([], SET(T), s.talk(rec, *[f'gym_ghost_010_receptionist_{i:02}' for i in (1, 2, 3)],
                                  *L('receptionist_02', 'receptionist_03', 'receptionist_04')))]}
    iu = state.get('iu')
    if iu:              # IU: SV's show (W25N_monte.py), singles: the Double Battle lines are dropped
        import W25N_monte as N
        legs = [N.singles(leg['before']) for leg in N.LEGS]
        show = [SET(LIVE), SET(W(tas), False), SET(W(lani), False), hud(*legs[0][:1]), hud(*legs[0][1:]),
                g.BATTLE(ids[tas]['btl'])]
    else:
        show = [SET(LIVE), SET(W(tas), False), SET(W(lani), False), hud(*L('mc_07')), hud(*L('mc_21', 'mc_30')),
                g.BATTLE(ids[tas]['btl'])]
    if state['choice'] in ('event', 'menu'):
        mn = Menus(g, state, s, ids)
        ev = 'Ev_w25_ghost_ready'
        options = list(N.MENU) if iu else ['gym_ghost_020_select_01', 'gym_ghost_020_select_02', 'gym_ghost_020_select_03']
        state.setdefault('menus', {})[ev] = dict(prompt='gym_ghost_020_mc_06', bank=g.BANK, options=options)
        mn.define(ev, 'gym_ghost_020_mc_06', state['menus'][ev]['options'], mc)
        explain = N.singles(N.EXPLAIN_LINES) if iu else L('mc_05', 'mc_19')
        explain = explain if mn.prompt_in_lua else (*explain, 'gym_ghost_020_mc_06')
        cancel, again = (2, 1) if iu else (1, 2)      # SV order: ready, explain again, not yet
        s.extra += [{'kind': 10, 'params': mn.result(ev, 0), 'branches': [branch([on(BRIEF), off(DONE)], *show)]},
                    {'kind': 10, 'params': mn.result(ev, cancel), 'branches': [branch([on(BRIEF)], s.talk(mc, *L(
                        'mc_cancel')))]},
                    {'kind': 10, 'params': mn.result(ev, again), 'branches': [branch([on(BRIEF)], s.talk(
                        mc, *explain), mn.open(ev))]}]
        ready = [mn.open(ev)] if mn.prompt_in_lua else [s.talk(mc, *L('mc_06')), cmd(22, ev)]
    else:
        ready = [s.talk(mc, *(('gym_ghost_020_mc_06', *legs[0]) if iu else L('mc_06', 'mc_07', 'mc_21', 'mc_30')))]
    s.rows[mc] = {'kind': 1, 'params': [ids[mc]['npc']], 'branches': [
        branch([on(ENDED)], s.talk(mc, *L('mc_17', 'mc_18'))),
        branch([on(DONE)], SET(ENDED), s.talk(mc, *L('mobs_01', 'mobs_02', 'mc_13', 'mc_14', 'mc_15', 'mc_16',
                                                     'mobs_03', 'ghost_01', 'ghost_02', 'ghost_03', 'mobs_04',
                                                     'ghost_04', 'mc_17', 'mc_18'))),
        branch([on(BRIEF)], *ready),
        branch([on(T)], SET(BRIEF), s.talk(mc, *(N.FIRST if iu else L('mc_01', 'mc_05', 'mc_19'))), *ready),
        branch([], s.talk(mc, 'popup_gymtest_05'))]}
    talk_fallback = state['choice'] not in ('event', 'menu')
    s.rows[tas] = {'kind': 1, 'params': [ids[tas]['npc']], 'branches': [
        branch([on(W(tas))], s.talk(tas, g.trmsg(tas, 'LOSE'))),
        *([branch([on(BRIEF), off(DONE)], SET(LIVE), g.BATTLE(ids[tas]['btl']))] if talk_fallback else []),
        branch([], s.talk(tas, 'popup_gymtest_05'))]}
    s.rows[lani] = {'kind': 1, 'params': [ids[lani]['npc']], 'branches': [
        branch([on(W(lani))], s.talk(lani, g.trmsg(lani, 'LOSE'))), branch([], s.talk(lani, 'popup_gymtest_05'))]}
    # Chained battles from the victory rows (stock shape: btr_rest1_1 -> btr_rest1_2 -> btr_rest1_3).
    for r_ in s.results:
        p = r_['params']
        grp = r_['branches'][0]['cmds'][0]
        if iu and p in ([ids[tas]['btl']], [ids[lani]['btl']]):      # SV leg 2/3 lines, then the next battle
            leg = legs[1] if p == [ids[tas]['btl']] else legs[2]
            grp += [hud(*leg[:3]), hud(*leg[3:]), g.BATTLE(ids[lani if p == [ids[tas]['btl']] else mc]['btl'])]
        elif iu and p == [ids[mc]['btl']]:     # SV plays the ending at once after the third win
            end = N.singles(N.ENDING)
            grp += [SET(LIVE, False), SET(DONE), SET(ENDED), *[hud(*end[i:i + 3]) for i in range(0, len(end), 3)]]
        elif p == [ids[tas]['btl']]:
            grp += [hud(*L('system_01', 'mc_22', 'mc_23')), hud(*L('mc_24', 'mc_25')), g.BATTLE(ids[lani]['btl'])]
        elif p == [ids[lani]['btl']]:
            grp += [hud(*L('system_02', 'mc_26', 'mc_27')), hud(*L('mc_28', 'mc_29')), g.BATTLE(ids[mc]['btl'])]
        elif p == [ids[mc]['btl']]:
            grp += [SET(LIVE, False), hud(*L('system_03'))]
    # SV: losing any show battle ends the run; the show restarts from the first battle.
    for n in (tas, lani, mc):
        s.results.append({'kind': 13, 'params': [ids[n]['btl']], 'branches': [
            branch([on(LIVE)], SET(LIVE, False), SET(W(tas), False), SET(W(lani), False))]})


def _iu_auction(g, state, s, ids, mn, menu_backend, nodes, edges, flag, AUCT, WON):
    """IU: SV's gym auction (W25A_auction.py, decoded from Violet). One flag per SV menu state and one menu per
    state (its prompt and Bid amounts are that state's). A pick runs SV's whole round: the player's bid, then each
    rival still in and not on top, in SV order. "Don't bid yet" lets the rivals raise; nothing loses."""
    import W25A_auction as A
    on, SET, branch, step = g.on, g.SET, g.branch, g.step
    k, mc = 'mizu', 'mizu_mc'
    bidder = {i: f'mizu_bidder_{i}' for i in range(1, len(A.RIVALS) + 1)}
    speaker = {A.PLAYER_BID: mc}
    for i, r in enumerate(A.RIVALS, 1):
        speaker.update({r['bid']: bidder[i], r['drop']: bidder[i], r['bless']: bidder[i]})

    def run(key, pick):
        stp = edges[(key, pick)]
        cmds = [SET(flag[key], False)] + [s.talk(speaker[lb], lb if v is None else f'{lb}@{v}') for lb, v in stp.lines]
        if stp.won is None:
            return cmds + [SET(flag[stp.state.key])]
        q = stp.won
        return cmds + [SET(WON), SET(step(k, f'WON_AT_{q}')), SET(AUCT, False), s.talk(mc, f'{A.SOLD["m"]}@{q}'),
                       *[s.talk(bidder[i], r['bless']) for i, r in enumerate(A.RIVALS, 1)]]

    def menu(st):
        o, m = st.offers(), A.MENUS[st.phase]
        return f'{A.PROMPT[st.phase]}@{st.price}', [f'{m[0]}@{o[0]}', f'{m[1]}@{o[1]}', *m[2:]]
    order = sorted(nodes, key=lambda key: (nodes[key].price, key))
    ev_of = {key: f'Ev_w25_mizu_{key.lower()}' for key in order}
    talks = []
    for n, key in enumerate(order):
        st, ev = nodes[key], ev_of[key]
        prompt, options = menu(st)
        cond = [on(AUCT), on(flag[key])]
        if menu_backend:
            W25C_BASE.setdefault(ev, 25400 + 10 * n)
            state.setdefault('menus', {})[ev] = dict(prompt=prompt, bank=g.BANK, options=options)
            mn.define(ev, prompt, options, mc)
            for i in range(len(options)):
                s.extra.append({'kind': 10, 'params': mn.result(ev, i), 'branches': [branch(cond, *run(key, i))]})
            talks.append(branch(cond, mn.open(ev)) if mn.prompt_in_lua else
                         branch(cond, s.talk(mc, prompt), mn.open(ev)))
        else:          # talk fallback: each auctioneer talk = the first Bid option (SV pick 0)
            talks.append(branch(cond, s.talk(mc, prompt), *run(key, 0)))
    s.npc(mc, branch([on(WON)], s.talk(mc, 'mizu_auction_closed')), *talks,
          branch([], s.talk(mc, 'mizu_auction_closed')))
    for i, r in enumerate(A.RIVALS, 1):
        s.npc(bidder[i], branch([], s.talk(bidder[i], r['bid'].replace('_01', '_03'))))   # SV wish line
    state['auction']['iu'].update(menus=[ev_of[key] for key in order], nodes={key: nodes[key].phase for key in order})


def _sold_prices(a):
    """Every price the player can win at: a player bid q (current price + a step, within the funds) that no rival
    can answer under SV's budget rule."""
    out = sorted({p + st for p in a['levels'] for st in a['steps'] if p + st <= a['funds'] and p + st in a['answer']
                  and a['answer'][p + st][0] is None})
    if not out:
        raise ValueError('auction never closes within the funds')
    return out


def _have(s, prefix, rng):
    """SV labels prefix_NN that exist in the SV English bank (the steps differ per gym)."""
    eng = s.bank.sv['English']
    out = [f'{prefix}_{i:02}' for i in rng if f'{prefix}_{i:02}' in eng]
    if not out:
        raise ValueError(f'no SV rows for {prefix}')
    return out


AUTHORED_B2 = {
    'mushi_olive_push': 'It\'s a giant olive! Push it all the way\ninto the goal!',
    'mushi_gate_wait': 'Talk to the staff at the start of the course\nfirst!',
    'mushi_goal': 'The giant olive rolled into the goal!',
    'kusa_cry': 'Flooora!',
    'kusa_found': 'You found a Sunflora!\nIt hurried back to the Sunflora Lawn.',
    'denki_walksabout_idle': 'Good day to you.',
    'denki_decoy_idle': 'Huh? I\'m just out for a walk.',
    'denki_maniac_wait': 'Miss Iono\'s stream is the best!',
    'mizu_auction_lost': 'Sold to the gentleman in the back!\nBetter luck next time, kid!',
    'mizu_auction_closed': 'That\'s all for today\'s auction!',
    'mizu_bidder_idle': 'I\'ve got my eye on today\'s main event...',
}


# ------------------------------------------------------------------------------------------------- files
def files(g, state, out, entries, za, dkf, m, asset_ids):
    """Pokemon-NPC placement + pokemon_data rows, and the position registry boxes."""
    import W6C_build as B
    pokes = [e for e in entries if e.get('pokemon')]
    if pokes:
        out.update(pokemon_tables(g, state, pokes, za, out))
    def box(name, kind, key, slot):
        sv = state['pos'][key]
        placed = (state.get('placed') or {}).get('#' + slot)
        xyz = g.w.to_za(placed if placed else sv['xyz'], g.w.ground_y)
        return dict(name=name, kind=kind, xyz=[float(v) for v in xyz], rot=list(sv.get('rot', [0., 0., 0.])),
                    size=list(sv.get('size', [2.0, 2.0, 2.0])), sv_xyz=sv['xyz'], qa_slot=bool(placed))
    boxes = [box('pos_pld_w25_normal_darkspot', 'interact', 'normal_darkspot', 'normal_darkspot')]
    if state['olive'] == 'walk':
        boxes.append(box('pos_pld_w25_mushi_goal', 'contact', 'mushi_goal', 'mushi_goal'))
    from W9_archive import Game
    import W25_glaseado as dz
    with Game('za') as game:
        reg = game.read_required(dz.REG)
    out[dz.REG] = position_boxes(reg, boxes)
    state['boxes'] = boxes
    if state['choice'] == 'menu':      # W25C: the stock-event menu intercept (event_ik proto 6340)
        import W25C_menu as C
        base = state.get('event_base')
        raw = base.read_bytes() if base else C.read_stock()
        if g.w.TF20:
            manifest = g.w.PRIVATE / ('w6c-20-tf21' if g.w.TF21 else 'w6c-20') / 'overlay/overlay-manifest.json'
            inherited = json.loads(manifest.read_bytes())['fix10']['menus']
            if any(state['w25c'][key] != inherited[key] for key in inherited.keys() & state['w25c'].keys()):
                raise ValueError('W6C and gym menu keys overlap')
            state['w25c'] = inherited | state['w25c']
            state['inherited_menu_keys'] = sorted(inherited)
        if g.w.TF21:                    # IE: menus whose pick starts a battle make the stock call
            import W6C_build as W6C
            import W6C_trigger as TR
            state['w25c'] = C.mark_prebattle(state['w25c'], TR.rows(out[W6C.MAP_TRIGGER]))
        out[C.EVENT] = C.patch(raw, state['w25c'])
        state['w25c_check'] = dict(C.check(out[C.EVENT], state['w25c']), base_sha256=C.sha256(raw).hexdigest(),
                                   base='stock' if C.sha256(raw).hexdigest() == C.EVENT_SHA else str(base))
    if state.get('timer_rows'):
        import W6C_trigger as trig
        with Game('za') as game:
            ath = game.read_required(dz.ATH)
        out[dz.ATH] = trig.append(ath, state['timer_rows'], before=0)
    return out


POKE_PLACEMENT_DONOR = 'npc_pokemon_sub151_1'
POKE_DATA = 'world/ik_data/field/pokemon/pokemon_data/pokemon_data/pokemon_data_array'


def pokemon_tables(g, state, pokes, za, out):
    """Placement rows (stock talkable Pokemon NPC shape) for every Pokemon entry, and one pokemon_data encount row
    per species. pokemon_data is not in DK/W12/W6T, so the stock table is the base (W25b_run checks the mount)."""
    import W6C_build as B
    from W9_flat import Schema
    import W6T_trainers as w
    key = B.L['placement']
    ctx = w.load_ctx(state['sv_full'], za)
    species = sorted({e['pokemon'] for e in pokes})
    encount = {}
    for sym in species:
        got, _, source = w.map_species(sym, ctx)      # Sunflora: W12 port (192)
        dev = got if isinstance(got, int) else ctx['za_dev'][got]
        encount[sym] = (f'npc_pokemon_pld_w25_{sym.lower()}', int(dev))
        state.setdefault('species_source', {})[sym] = source

    def edit(v):
        donor, = (r for grp in v['values'] for r in grp['root'] if r['id'] == POKE_PLACEMENT_DONOR)
        carrier, = (grp['root'] for grp in v['values'] if any(r['id'] == 'npc_driver_A01_r03_003' for r in grp['root']))
        rows = []
        for e in pokes:
            r = copy.deepcopy(donor)
            r['id'] = e['ids']['npc']
            r['encountId'] = encount[e['pokemon']][0]
            cond = r['appearingConditionList'][0]
            cond['element'] = [{'param': [{'condition': 'force_condition', 'op': 0, 'param': None}]}]
            info = cond['spawnerObjectInfoList'][0]
            info['objectName'] = e['spawner']
            info['createScenePath'] = B.HOLDER
            if w.TF7 and e.get('battle'):        # W6H Fix 7: the Sunflora 'trainer' NPC carries its own battle
                B.with_trainer_info(r, [(None, e['ids']['trid'], e['court'])])
            rows.append(r)
        carrier.extend(rows)
        if w.TF20:
            battle_ids = {e['ids']['npc'] for e in pokes if e.get('battle')}
            B.fix15_battle_npcs(v, [r for r in rows if r['id'] in battle_ids])
        return rows
    base = out.get(key + '.bin')
    out[key + '.bin'], _ = B._schema_append('placement', edit, base=base)
    schema = Schema(za_read(POKE_DATA + '.bfbs'))
    raw = za_read(POKE_DATA + '.bin')
    value, stock = schema.decode(raw), schema.decode(raw)
    grp = value['values'][0]['root']
    donor, = (r for grp_ in value['values'] for r in grp_['root'] if r['id'] == 'npc_pokemon_sub151_001')
    for sym, (eid, dev) in encount.items():
        if any(r['id'] == eid for grp_ in value['values'] for r in grp_['root']):
            raise ValueError(f'pokemon_data already has {eid}')
        grp.append(dict(copy.deepcopy(donor), id=eid, devNo=dev))
    body = B.encode(schema, value)
    back = schema.decode(body)
    if back != value or any(n['root'][:len(o['root'])] != o['root'] for o, n in zip(stock['values'], back['values'])):
        raise ValueError('pokemon_data readback / stock rows changed')
    state['pokemon_data_base_sha256'] = g.w.sha(raw)
    return {POKE_DATA + '.bin': body}


def za_read(path):
    from W9_archive import Game
    with Game('za') as game:
        return game.read_required(path)


def position_boxes(raw, boxes, *, area='p1_wrld'):
    """Append position boxes to the three field-system placement registries (DZ's method): registry 5 template row
    (interact: stock pos_bg_message_010 'objtmp_pos_box_interact'; contact: the athletic goal 'objtmp_pos_box'),
    registry 6 area/condition row, registry 7 transform + size. Stock rows unchanged."""
    import W25_glaseado as dz
    import W4_scene_write as scene
    import W6C_flat as flat
    import W6C_trigger as trig
    from W9_flat_write import Builder
    donors5 = {'interact': 'pos_bg_message_010', 'contact': dz.GOAL}
    donor6 = 'pos_t1_i001_2_bed_000'
    s = scene.parse(raw)
    for index, kind in ((5, 1), (6, 4), (7, 3)):
        obj = s['objects'][index]
        payload = obj['payload']
        buf, entries = dz.registry_data(payload)
        if obj['type'] != 'trinity_PlacementRegistry' or buf.u('B', buf.root().field_at(0)) != kind:
            raise ValueError('Unexpected position registry')
        rows = {trig._str(buf, buf.table(at), 0): at for at in entries}
        b = Builder()
        b.prepend_raw(payload, 8)
        base = b.offset()
        added = []
        for box in boxes:
            n = box['name']
            if n in rows or n + '_pos' in rows:
                raise ValueError(f'duplicate position box {n}')
            if index == 7:
                size = [f'{v:g}' for v in box['size']]
                added.append(b.table(4, [(0, 'offset', b.string(n + '_pos')),
                                         (1, ('raw', 4), struct.pack('<3f', *box['xyz'])),
                                         (2, ('raw', 4), struct.pack('<3f', *box['rot'])),
                                         (3, 'offset', b.vector_of_offsets([b.string(v) for v in size]))]))
            elif index == 5:
                d = donors5[box['kind']]
                added.append(flat._emit(b, flat.replace(flat._wtable(buf, rows[d], 12), {d: n})))
            else:
                t = flat._wtable(buf, rows[donor6], 12)
                added.append(flat._emit(b, flat.replace(t, {donor6: n, donor6 + '_pos': n + '_pos',
                                                            't1_i001_2': area})))
        vec = b.vector_of_offsets([base - at for at in entries] + added)
        obj['payload'] = b.finish(b.table(2, [(0, 'B', kind), (1, 'offset', b.table(1, [(0, 'offset', vec)]))]))
        rb, got = dz.registry_data(obj['payload'])
        shift = len(rb.d) - base
        if rb.d[shift:shift + len(payload)] != payload or got[:len(entries)] != [x + shift for x in entries]:
            raise ValueError('existing registry rows changed')
        names = [trig._str(rb, rb.table(at), 0) for at in got[len(entries):]]
        if names != [bx['name'] + ('_pos' if index == 7 else '') for bx in boxes]:
            raise ValueError('position box readback')
    return scene.write(s)


def _manifest(g, state, m, out):
    pending = [k for k in g.KEYS if not g.GYM_TESTS[k]['implemented']]
    m.update(tests='b2', choice_backend=state['choice'], olive_mode=state['olive'], pending_tests=pending,
             final_build_ready=m['gate'] == 'production' and not pending,
             native_dependencies=dict(
                 W25C_choice_children=sorted(state.get('menus', {})) if state['choice'] == 'event' else [],
                 **({'W25C_stock_menu': 'none (stock PokemonCenterEvent intercept in event_ik; no host build)'}
                    if state['choice'] == 'menu' else {}),
                 W25T_esp_pose='LARECOMP_W25T_ESP (host; supporter talk works without it)',
                 W25O_olive='LARECOMP_W25O_OLIVE (host)' if state['olive'] == 'host' else None),
             menus=state.get('menus', {}), auction=dict(state['auction'], answer={
                 str(k): v for k, v in state['auction']['answer'].items()}),
             **({'w25c': dict(host_event=__import__('W25C_menu').HOST, keys=state.get('w25c', {}),
                              event_check=state.get('w25c_check'),
                              **({'inherited_keys': state['inherited_menu_keys']} if state.get('inherited_menu_keys') else {}))} if state['choice'] == 'menu' else {}),
             position_boxes=state.get('boxes', []), sv_positions=state['pos'], esp_mode=state['esp'],
             esp=dict(calls=ESP_CALLS, window_s=ESP_WINDOW_S, fail_score=ESP_FAIL_SCORE, buttons=ESP_BUTTON,
                      sequences=state.get('esp_seq'), flags={r: dict(
                          calls=[esp_call(r, i) for i in range(1, n + 1)],
                          **{x.lower(): bridge('esper', f'R{r}_{x}') for x in ('PASS', 'PERFECT', 'FAIL')})
                          for r, n in ESP_CALLS.items()},
                      **({'attempts': {r: dict(flags=state['esp_try_flags'][r], sequences=state['esp_attempts_seq'][r])
                                       for r in ESP_CALLS},
                          'judge_note': 'W25T2 judges attempt 0 only: run this stage with W25T3 (LARECOMP_W25T3_ESP=1, '
                                        'W25T3_build.py), never with LARECOMP_W25T_ESP=1.'}
                         if state.get('esp_attempts', 1) > 1 else {})) if state['esp'] == 'host' else None,
             **({'iu': dict(auction=state['auction'].get('iu'), modules=['W25A_auction', 'W25R_medali', 'W25N_monte'],
                            esp_attempts=state.get('esp_attempts', 1))} if state.get('iu') else {}),
             pokemon_data_base_sha256=state.get('pokemon_data_base_sha256'),
             registry_note='The DZ Glaseado sibling stage also appends to the field-system placement registry; a '
                           'combined build must append both box sets to one registry (no row collides).')
