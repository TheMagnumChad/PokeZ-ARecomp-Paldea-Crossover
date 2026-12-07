"""HH Artazon: SV Sunflora Hide-and-Seek near 1:1, as a new stage that replaces the W25b trainer-encounter version.

Static builder only (no game launch, lock, compiler or host build). Output goes to private D: (chatgpt/HH/r1).

SV rule (read from Violet main.blua by `rule`, pinned below):
  * All thirty gym_kusa_poke rows are live during the test. Nothing selects ten of them, and nothing is random.
    Each row has an int state (findFlg): 0 hidden, 1 found and following, 2 at the lawn (test). States 4/5 are the
    post-gym sub_001 game ("find all the Sunflora in town") for the other twenty.
  * Finding a row sets state 1 in the test (4 in sub_001). The test target is the class constant 10, and the
    sub-event remainder is 30 - 10.
  * The test passes at the keeper once 10 are found ("Well done on finding all these Sunflora"). The keeper then
    sends the player to the lobby, and Brassius follows. The five isBattle rows (pk_004..008) battle when found.
HH stage (layers on W25b with the same release name, so PG composes unchanged):
  * 30 Sunflora Pokemon NPCs at SV's spots (25 plain talk, 5 battle). Each spot shows only while its FOUND flag is
    off (placement appearance flag condition, DS_dlc_bosses shape).
  * Ten unary counter flags COUNT_01..10. A find sets FOUND and the lowest unset COUNT in one branch, so a repeat
    talk or battle leaves the count unchanged. SV count lines ("You've gathered N Sunflora") come from kusapoke_14/05.
  * Found Sunflora appear at the Sunflora Lawn (30 lawn copies shown while FOUND is on, with SV ranch lines).
    SV's trailing follower (state 1) has no stock Z-A field mechanism; see HG_sunflora.md.
  * Keeper: SV keeper_02 count lines, then keeper_04/05 at 10, which sets CROSSOVER_SV_GYMTEST_KUSA_PASSED. That
    flag gates DK's Brassius talk row (gate_leaders), which is the Brassius handoff.

  HH_sunflora.py rule
  HH_sunflora.py --stock --tf7 --doubles skip --w12 03b build      (combined + PG + effective, then checks)
  HH_sunflora.py --stock --tf7 --doubles skip --w12 03b check
  HH_sunflora.py specs                                             (writes D:/Games/Paldea/temp/hh + hh-ready.txt)
  HH_sunflora.py fol-specs      HR variant: the same chain on za-mh-19b with MH-FOL on (LARECOMP_FOL=anim), the found
                                Sunflora trailing the player (HR_followers.md); D:/Games/Paldea/temp/hr + hr-ready.txt.
                                Same stage: with the module off the lawn copies stand at the lawn (the fallback).
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import IR_tf21 as IR

HERE = Path(__file__).resolve().parent
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
ROOT = PRIVATE / ('chatgpt/HH/r1' + IR.SUFFIX)
CH = PRIVATE / 'chatgpt/CH/stock-04-gated'
OUT = IR.out('hh')
READY = IR.ready('hh-ready.txt')
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
FLAGS = ['--stock', IR.FLAG, '--doubles', 'skip', '--w12', '03b']

TOTAL, TARGET = 30, 10
ALL = tuple(f'pk_{i:03}' for i in range(1, TOTAL + 1))
BATTLE = ('pk_004', 'pk_005', 'pk_006', 'pk_007', 'pk_008')
PLAIN = tuple(n for n in ALL if n not in BATTLE)
ORDER = ALL[:TARGET]                     # spec chain: SV's first ten rows (five plain, five battle)
# Violet main.blua (Haxe-compiled Lua 5.4, hashed identifiers) pins
SV_TARGET_KEY, SV_REST_KEY = 'SDF8E24895EBE382A', 'SCDC1DC2F18681201'
SV_SET_STATE = 'SC05CC3550F816834'
ROW_FIELDS = ('objectName', 'findFlagName', 'isBattle', 'battleFlagName', 'battleId', 'battleMessageName',
              'ranchMessageName', 'feature', 'positionXFlagName', 'positionYFlagName', 'positionZFlagName')
LAWN_R = ((2.2, 12), (3.4, 18))          # authored lawn rings around SV event_pos_gym_kusa_goal (30 slots)

COUNT = lambda i: f'CROSSOVER_W25_KUSA_COUNT_{i:02}'               # noqa: E731
FOUND = lambda n: f'CROSSOVER_W25_KUSA_FOUND_{n.upper()}'          # noqa: E731
PASSED = 'CROSSOVER_SV_GYMTEST_KUSA_PASSED'
TALKED = 'CROSSOVER_W25_KUSA_TALKED'
BADGE = 'FSYS_YMAP_SCENARIO_GYM_CLEAR_KUSA'


def spot_actor(n):
    return f'gym_kusa_test_{BATTLE.index(n) + 1:02}' if n in BATTLE else f'kusa_{n}'


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------------------------------------- SV rule
def _table(game):
    from W9_flat import Schema
    path = 'world/data/gym/gym_kusa_poke/gym_kusa_poke_array'
    rows = Schema(game.read_required(path + '.bfbs')).decode(game.read_required(path + '.bin'))['values']
    if tuple(r['objectName'] for r in rows) != ALL or tuple(r['objectName'] for r in rows if r['isBattle']) != BATTLE:
        raise ValueError('SV gym_kusa_poke rows changed')
    if any(r['findFlagName'] != f'WEVT_GYM_KUSA_FIND_POKE_{r["objectName"][3:]}' for r in rows):
        raise ValueError('SV per-spot find flags changed')
    return rows


def rule():
    """Read the selection/target rule from Violet main.blua. Returns the facts the stage relies on."""
    import HH_lua54 as L
    import W25_inventory as I
    from W9_archive import Game
    from sv_source import fixture_or_selected
    with Game('sv', source=fixture_or_selected()) as game:
        rows = _table(game)
        blob = I.lua_strings(game)[0]
    f = L.load(blob)
    target, rest, decoder, setters, random_users = [], [], 0, [], 0
    for _, g in L.walk(f):
        ks = g.k
        if SV_TARGET_KEY in ks:
            for pc, ins in enumerate(g.code[:-1]):
                if ins & 0x7f == 3 and ks[ins >> 15] == SV_TARGET_KEY:
                    nxt = g.code[pc + 1]
                    if nxt & 0x7f == 1:                                   # LOADI
                        target.append((nxt >> 15) - 65535)
                if ins & 0x7f == 3 and ks[ins >> 15] == SV_REST_KEY:
                    tail = g.code[pc + 1:pc + 9]
                    ints = [(x >> 15) - 65535 for x in tail if x & 0x7f == 1]
                    if any(x & 0x7f == 35 for x in tail) and ints:        # SUB from LOADI total
                        rest.append(ints[0])
        strs = {k for k in ks if isinstance(k, str)}
        if set(ROW_FIELDS) <= strs:
            decoder += 1
        if SV_SET_STATE in strs:
            vals = sorted({(x >> 15) - 65535 for x in g.code if x & 0x7f == 1})
            setters.append(vals)
        if 'C0BCF364067528E9C' in strs and ({'random', 'Random'} & strs):
            random_users += 1
    facts = dict(rows=len(rows), battle=list(BATTLE), target=sorted(set(target)), total=sorted(set(rest)),
                 row_decoders=decoder, find_setters=setters, random_in_table_users=random_users)
    ok = (facts['target'] == [TARGET] and facts['total'] == [TOTAL] and decoder >= 1 and random_users == 0 and
          any({1, 4} <= set(v) for v in setters) and any({2, 5} <= set(v) for v in setters))
    facts['ok'] = ok
    if not ok:
        raise ValueError(f'SV Sunflora rule changed: {facts}')
    return facts


# ---------------------------------------------------------------------------------------------- install
def _lawn(goal, keeper):
    out, i = {}, 0
    for r, n in LAWN_R:
        for j in range(n):
            a = 2 * math.pi * j / n
            x, z = goal[0] + r * math.sin(a), goal[2] + r * math.cos(a)
            if keeper and math.hypot(x - keeper[0], z - keeper[2]) < 1.3:
                x, z = goal[0] + (r + 1.2) * math.sin(a), goal[2] + (r + 1.2) * math.cos(a)
            out[f'kusa_lawn_{ALL[i]}'] = [round(x, 4), goal[1], round(z, 4)]
            i += 1
    return out


def install(g, event):
    """W25b (menu backend) with the HH Artazon replacing the trainer-encounter version. Idempotent."""
    import W25b_tests as b2
    if getattr(g, '_HH', None):
        return g._HH
    if b2.KUSA_BATTLE != BATTLE:
        raise ValueError('W25b battle spots changed')
    b2.KUSA_FIND_PLAIN = PLAIN
    if 'script/sub_001' not in g.SV_BANKS:
        g.SV_BANKS.append('script/sub_001')
    state = b2.install(g, choice='menu', event_base=event)
    g._HH = state
    for n in ALL:
        g.ACTORS.append(dict(gym='kusa', name=f'kusa_lawn_{n}', kind='talk', donor='sch_child_f',
                             pokemon=b2.SUNFLORA, pos=('sv', f'kusa_lawn_{n}', None)))
    sv_hook = g.HOOK['sv']

    def sv(svd, za):
        out = sv_hook(svd, za)
        pos = state['pos']
        pos.update(_lawn(pos['kusa_lawn_goal'], pos.get('kusa_keeper')))
        return out
    g.HOOK['sv'] = sv
    original_scripts = b2.scripts

    def scripts(g_, st, s, ids):
        original_scripts(g_, st, s, ids)
        if st is state:
            _kusa(g_, st, s, ids)
    b2.scripts = scripts
    original_tables = b2.pokemon_tables

    def pokemon_tables(g_, st, pokes, za, out):
        import W6C_build as B
        gates = {}
        for e in pokes:
            name = e['name']
            if name.startswith('kusa_lawn_'):
                gates[e['ids']['npc']] = (1, FOUND(name[len('kusa_lawn_'):]))
            for n in ALL:
                if name == spot_actor(n):
                    gates[e['ids']['npc']] = (2, FOUND(n))
        if len(gates) != 2 * TOTAL:
            raise ValueError(f'HH expected {2 * TOTAL} Sunflora placements, got {len(gates)}')
        append = B._schema_append

        def gated(key, edit, *, base=None):
            def edit2(v):
                rows = edit(v)
                for r in rows:
                    if r['id'] in gates:
                        op, flag = gates[r['id']]
                        cond = r['appearingConditionList'][0]
                        cond['element'] = [{'param': [{'condition': 'flag_condition', 'op': op, 'param': [flag]}]}]
                return rows
            return append(key, edit2, base=base)
        B._schema_append = gated
        try:
            return original_tables(g_, st, pokes, za, out)
        finally:
            B._schema_append = append
    b2.pokemon_tables = pokemon_tables
    manifest_hook = g.HOOK['manifest']

    def manifest(m, f):
        out = manifest_hook(m, f)
        m['hh'] = dict(
            replaces='W25b Artazon (ten fixed spots, trainer encounters)', spots=TOTAL, target=TARGET,
            battle=list(BATTLE), counter=[COUNT(i) for i in range(1, TARGET + 1)],
            found=[FOUND(n) for n in ALL], lawn={n: state['pos'][f'kusa_lawn_{n}'] for n in ALL},
            appearance='spot: FOUND off; lawn copy: FOUND on (placement flag_condition)',
            sv_rule='all 30 live; first 10 found pass; target 10 / remainder 20 read from main.blua',
            open=['SV trailing follower (state 1) has no stock Z-A mechanism: lawn copies stand in',
                  'leaving Artazon does not reset the test (SV kusapoke_10/11 retire)'])
        return out
    g.HOOK['manifest'] = manifest
    return state


def _kusa(g, state, s, ids):
    import W25b_tests as b2
    on, off, SET, BATTLE_, branch = g.on, g.off, g.SET, g.BATTLE, g.branch
    hud = lambda label: {'code': 32, 'params': [g.BANK, s.bank.msg(label), 'TRUE', b2.HUD_ICON]}   # noqa: E731
    C = [COUNT(i) for i in range(1, TARGET + 1)]

    def cnt(i):          # exactly i finds so far (0 <= i < TARGET)
        return [on(T), *(on(c) for c in C[:i]), off(C[i])]
    T = TALKED
    sv_rows = state['sv']['kusa']
    english = s.bank.sv['English']

    def found_lines(i):
        if i is None:
            return ('kusa_cry', 'kusa_found')
        if i == TARGET:
            return ('kusa_cry', f'gym_kusa_020_kusapoke_05@{TARGET}')
        return ('kusa_cry', 'kusa_found', f'gym_kusa_020_kusapoke_14@{i}')
    for n in ALL:
        name = spot_actor(n)
        if n in PLAIN:
            s.npc(name, branch([on(FOUND(n))], s.talk(name, 'kusa_cry')),
                  *(branch([*cnt(i), off(FOUND(n))], SET(FOUND(n)), SET(C[i]), s.talk(name, *found_lines(i + 1)))
                    for i in range(TARGET)),
                  branch([on(T), off(FOUND(n)), on(C[-1])], SET(FOUND(n)), s.talk(name, *found_lines(None))),
                  branch([], s.talk(name, 'kusa_cry')))
        else:
            btl, won = ids[name]['btl'], ids[name]['flag']
            s.results[:] = [r for r in s.results if not (r['kind'] == 12 and r['params'] == [btl])]
            hud_label = lambda i: ('kusa_found' if i is None else f'gym_kusa_020_kusapoke_05@{TARGET}' if i == TARGET   # noqa
                                   else f'gym_kusa_020_kusapoke_14@{i}')
            s.results.append({'kind': 12, 'params': [btl], 'branches': [
                *(branch([off(won), *(on(c) for c in C[:i]), off(C[i])], SET(won), SET(FOUND(n)), SET(C[i]),
                         hud(hud_label(i + 1))) for i in range(TARGET)),
                branch([off(won)], SET(won), SET(FOUND(n)), hud(hud_label(None)))]})
        lawn = f'kusa_lawn_{n}'
        ranch = sv_rows.get(n, {}).get('ranchMessageName') or ''
        s.npc(lawn, branch([], s.talk(lawn, ranch if ranch in english else 'kusa_cry')))
    keeper = 'kusa_keeper'
    s.npc(keeper,
          branch([on(PASSED)], s.talk(keeper, 'gym_kusa_030_keeper_01')),
          branch([on(T), on(C[-1])], SET(PASSED), s.talk(keeper, 'gym_kusa_020_keeper_04', 'gym_kusa_020_keeper_05')),
          *(branch(cnt(i), s.talk(keeper, f'gym_kusa_020_keeper_02@{i}', f'gym_kusa_020_keeper_03@{TARGET}'))
            for i in range(1, TARGET)),
          branch([on(T)], s.talk(keeper, f'gym_kusa_020_keeper_03@{TARGET}')),
          branch([], SET(T), s.talk(keeper, 'gym_kusa_020_keeper_01', 'gym_kusa_020_keeper_06',
                                    'gym_kusa_020_keeper_07', 'gym_kusa_020_keeper_09',
                                    f'gym_kusa_020_keeper_10@{TARGET}', 'gym_kusa_020_keeper_11')))


# ---------------------------------------------------------------------------------------------- fixture
def scenario(mc):
    """Static replay of the HH rule on the staged trigger tables (replaces W25b_fixture.scenario_kusa)."""
    import W25b_fixture as fx
    mc.reset()
    fx.refuse(mc, 'kusa')
    names = {a['name'] for a in mc.m['actors'] if a['gym'] == 'kusa'}
    spots = [spot_actor(n) for n in ALL]
    assert set(spots) <= names and sum(x.startswith('kusa_lawn_') for x in names) == TOTAL
    count = lambda: sum(COUNT(i) in mc.flags for i in range(1, TARGET + 1))      # noqa: E731
    assert not mc.talk_to(spot_actor('pk_004')) and not mc.talk_to('kusa_pk_001') and count() == 0
    mc.talk_to('kusa_reception')
    mc.talk_to('kusa_keeper')
    battles = 0
    for i, n in enumerate(ORDER, 1):
        battles += bool(mc.talk_to(spot_actor(n)))
        assert not mc.talk_to(spot_actor(n)) and count() == i and FOUND(n) in mc.flags, (n, count())
        mc.talk_to('kusa_keeper')
        assert (PASSED in mc.flags) == (i == TARGET), n
    assert battles == len(BATTLE)
    mc.talk_to(spot_actor('pk_011'))
    assert FOUND('pk_011') in mc.flags and count() == TARGET
    return {'battles': battles, 'finds': TARGET + 1, 'leader': fx.leader_after(mc, 'kusa')}


def check_stage(root):
    """HH structure on a staged root: placement appearance gates and the manifest section."""
    import W6C_build as B
    from W9_flat import Schema
    m = json.loads((root / 'manifest.json').read_bytes())
    hh = m.get('hh') or {}
    if hh.get('spots') != TOTAL or hh.get('target') != TARGET:
        raise ValueError('not an HH stage')
    key = B.L['placement']
    value = Schema(B._za(key + '.bfbs')).decode(_long(root / 'romfs' / (key + '.bin')).read_bytes())
    rows = {r['id']: r for grp in value['values'] for r in grp['root']}
    npc = {a['name']: a['npc'] for a in m['actors']}
    seen = 0
    for n in ALL:
        for name, op in ((spot_actor(n), 2), (f'kusa_lawn_{n}', 1)):
            el = rows[npc[name]]['appearingConditionList'][0]['element'][0]['param'][0]
            if el != {'condition': 'flag_condition', 'op': op, 'param': [FOUND(n)]}:
                raise ValueError(f'{name}: appearance gate {el}')
            seen += 1
    return dict(appearance_gates=seen)


def _long(p):
    return Path('\\\\?\\' + str(Path(p).resolve()))


def _patch_fixture():
    import W25b_fixture
    W25b_fixture.scenario_kusa = scenario


# ---------------------------------------------------------------------------------------------- stage
def build():
    import W25_glaseado as dz
    import W25_gym_tests as g
    import W25_combined as gyms
    import W25C_menu as menu
    import ET_stage
    event = CH / 'mods/ch-paldea-services/romfs' / menu.EVENT
    et = json.loads((PRIVATE / ('chatgpt/ET/r1' + IR.SUFFIX) / 'stock-production/manifest.json').read_bytes())
    if et['ch_event_sha256'] != g.w.sha(event.read_bytes()):
        raise ValueError('CH event differs from the ET production base')
    facts = rule()
    _patch_fixture()
    install(g, event)
    combined = ROOT / 'stock-production'
    if not combined.exists():
        base = g.build('stock', 'production', 'field')
        manifest, files = dz.build('stock', combined_base=base)
        manifest['ch_event_sha256'] = manifest['w25c']['event_check']['base_sha256']
        manifest['stage'] = 'w25-combined'
        manifest['final_build_ready'] = not manifest['pending_tests']
        manifest['composition'] = dict(base=base[1]['stage'], overlay=dz.LAYOUT,
                                       appended_tables=[dz.ATH, dz.REG], menu_base='ch-paldea-services')
        manifest['hh']['sv_rule_facts'] = facts
        ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
            stage = Path(scratch) / 'stage'
            for key, data in files.items():
                dest = g._long(stage / 'romfs' / key)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            (stage / 'manifest.json').write_bytes(g.cl.json_bytes(manifest))
            gyms.check(stage, event, 'stock')
            check_stage(stage)
            stage.rename(combined)
    gyms.check(combined, event, 'stock')
    print(json.dumps(check_stage(combined)))
    env = dict(os.environ, PG_ET_ROOT=str(ROOT), BX_SV_FIXTURE='1', PYTHONIOENCODING='utf-8')
    for verb in ('--stage', '--check'):
        r = subprocess.run([PY, '-B', str(HERE / 'PG_progression.py'), verb, '--gate', 'production', *FLAGS],
                           cwd=HERE, env=env, capture_output=True, text=True)
        (ROOT / f'pg{verb[1:]}.log').write_text(r.stdout + r.stderr, encoding='utf-8')
        if r.returncode:
            raise SystemExit(f'PG {verb} failed; see {ROOT / f"pg{verb[1:]}.log"}')
    ET_stage.assemble(ROOT, 'stock', 'production', event=event)
    print(json.dumps(dict(hh=str(combined), pg=str(ROOT / IR.PG_DIR / 'stock-production'),
                          effective=str(ROOT / IR.EFFECTIVE / 'stock-production'))))


def check():
    import W25_gym_tests as g
    import W25_combined as gyms
    import W25C_menu as menu
    _patch_fixture()
    event = CH / 'mods/ch-paldea-services/romfs' / menu.EVENT
    for sub in ('stock-production', IR.EFFECTIVE + '/stock-production'):
        gyms.check(ROOT / sub, event, 'stock')
        print(sub, json.dumps(check_stage(ROOT / sub)))
    del g


# ---------------------------------------------------------------------------------------------- specs
class Chain:
    """HD-style legs on the HH production stage: one private save copy per leg, seeded from the last.
    fol=True: the HR variant (HR_run.py on za-mh-19b, one fol_host block, a fol_variant evidence block per leg)."""
    def __init__(self, seed, fol=False):
        self.fol, self.prefix, self.out = fol, 'hr-k' if fol else 'hh-k', HR_OUT if fol else OUT
        self.field = json.loads((ROOT / 'stock-production/manifest.json').read_bytes())
        self.pg = ROOT / IR.PG_DIR / 'stock-production/manifest.json'
        dk = json.loads((PRIVATE / IR.DK_RELEASE / self.field['dk_stage'] / 'stock/manifest.json').read_bytes())
        self.positions = {a['name']: a['position'] for a in self.field['actors']}
        self.positions.update({a['role']: a['position'] for a in dk['actors']})
        self.prev, self.prior, self.specs, self.seed = None, [], [], seed

    def leg(self, name, actor, steps, sets=(), clears=(), before_clear=(), note='', boot=None):
        import W25b_run as replay
        label = IR.label(f'{self.prefix}-{name}')
        x, y, z = self.positions[actor]
        value = dict(area='p1_wrld', travel_position=[x, y, z - 1.2], w6t=self.field['base_stage'],
                     link_readonly_w4_assets=True, qa_label=label, league_profile='stock',
                     league_sha256=self.field['dk_manifest_sha256'], option=1, nemona_team='kusa',
                     w25_gate='production', w25_layout='field', et_combined=True, hh_root=ROOT.as_posix(),
                     w25_sha256=sha((ROOT / 'stock-production/manifest.json').read_bytes()),
                     pg_sha256=sha(self.pg.read_bytes()))
        if json.loads(self.pg.read_bytes())['w25_sha256'] != value['w25_sha256']:
            raise ValueError('HH PG was built on a different HH combined stage')
        events, caps, tick = [], [4220, 8900], 9200
        for step in steps:
            if step[0] == 'walk':
                ev, frames, tick = walk(step[1], tick)
                events.extend(ev)
                caps.extend(frames)
                continue
            ev, frames, tick = replay.schedule([step], 0, start=tick)
            events.extend(ev)
            caps.extend(frames)
        caps = sorted(set(caps + [tick + 40]))
        stop = tick + 180
        assert stop <= 15800 and len(caps) <= 18, (label, stop, len(caps))
        expect = dict(before_set=list(self.prior), after_set=sorted(set(sets)), after_clear=list(clears))
        if before_clear:
            expect['before_clear'] = list(before_clear)
        plan = dict(label=label, stop_frame=stop, capture_frames=caps, input=','.join(
            [boot or replay.R.BOOT] + [f'{t}:{b}:{n}' for t, b, n in sorted(events)]), trace_reads=True,
            w6t_ingredient=value, w25_expect=expect, hd_observation=note or name)
        plan['qa_save_seed'] = self.prev or self.seed
        runner = 'HH_run.py'
        if self.fol:
            runner = 'HR_run.py'
            plan['fol_host'] = dict(module='fol-follow', env={'LARECOMP_FOL': 'anim'}, log_prefix='[fol]')
            plan['fol_variant'] = dict(evidence=self.fol_evidence(name), released=PASSED in sets,
                                       found=sum(1 for s in sets if s.startswith('CROSSOVER_W25_KUSA_FOUND_')))
        control, spec = self.out / f'{label}.json', self.out / f'{label}-spec.json'
        control.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
        spec.write_text(json.dumps(dict(
            label='paldea-unified-za-' + label, purpose=plan['hd_observation'], cwd=HERE.as_posix(),
            timeout_seconds=3600, command=[PY, '-B', (HERE / runner).as_posix(), *FLAGS, control.as_posix()],
            env=dict(PYTHONIOENCODING='utf-8', BX_SV_FIXTURE='1', **IR.ENV)), indent=1) + '\n', encoding='utf-8')
        self.specs.append(spec)
        self.prev, self.prior = label, sorted(set(sets))


    @staticmethod
    def fol_evidence(name):
        return 'release' if name in ('pass', 'reload', 'leader') else 'follow' if name.startswith('f') else 'seed'


HR_OUT = IR.out('hr')
HR_WALK = ('STICK_LEFT', 'STICK_DOWN', 'STICK_RIGHT', 'STICK_UP')   # a ~4 m loop so the trail forms behind the player


def walk(dirs, start, hold=90):
    """HR variant step: hold each stick direction `hold` frames (about 3-4 m), one capture in the middle of each."""
    ev, caps, t = [], [], start
    for d in dirs:
        ev.append((t, d, hold))
        caps.append(t + hold // 2)
        t += hold + 20
    return ev, caps, t + 40


def specs(seed=IR.label('hd-mushi-leader'), fol=False):
    (HR_OUT if fol else OUT).mkdir(parents=True, exist_ok=True)
    c = Chain(seed, fol=fol)
    trail = [('walk', HR_WALK)] if fol else []
    talk = lambda pages: ('talk', 0, pages)          # noqa: E731
    save = ('save',)
    leader = 'gym_kusa_leader_01'
    c.leg('lock', leader, [talk(4), save], [], [PASSED, BADGE], [PASSED, BADGE],
          note='Brassius refuses before the test. Inspect the refusal and field return.')
    c.leg('start', 'kusa_keeper', [talk(6), save], [TALKED], [PASSED],
          note='Keeper starts Sunflora Hide-and-Seek (SV keeper_01..11, ten to find).')
    have = [TALKED]
    for i, n in enumerate(ORDER, 1):
        have += [FOUND(n), COUNT(i)]
        actor = spot_actor(n)
        if n in BATTLE:
            steps = [talk(1), ('battle', 2400)]
            note = f'Find {i}/10 at SV {n}: Sunflora battle, then the count notice; the spot Sunflora is gone.'
        else:
            pages = 2 if i == TARGET else 3
            steps = [talk(pages)] + ([talk(1)] if i == 1 else [])
            note = (f'Find {i}/10 at SV {n} (no battle). ' +
                    ('Talk again: the count must stay 1 (dedupe). ' if i == 1 else '') +
                    'Inspect the count line and that the spot Sunflora is gone.')
        clears = [PASSED] + ([COUNT(i + 1)] if i < TARGET else [])
        if fol:
            note += f' HR: then a short walk; the found Sunflora (up to {min(i, 10)}) must trail behind the player.'
        c.leg(f'f{i:02}', actor, steps + trail + [save], have, clears, note=note)
    c.leg('pass', 'kusa_keeper', [talk(2)] + trail + [save], have + [PASSED], [BADGE], [PASSED],
          note='Keeper at 10/10: keeper_04/05, PASSED set. Inspect the ten Sunflora on the lawn.' +
               (' HR: PASSED releases the group; every follower goes home to the lawn and stops.' if fol else ''))
    c.leg('reload', 'kusa_keeper', [], have + [PASSED], [BADGE], boot='900:A:10',
          note='Continue only. PASSED, ten finds and the lawn Sunflora must persist after Save/Continue.')
    c.leg('leader', leader, [talk(2), ('battle', 3200), save], have + [PASSED, BADGE], [],
          note='Brassius handoff: the gym test flag unlocks his battle; require the badge after the win.')
    if fol:
        return c.specs                    # HR_run.fol_ready writes hr-ready.txt (mh-19 build + smokes first)
    READY.write_text(''.join(str(p) + '\n' for p in c.specs), encoding='utf-8')
    return c.specs


if __name__ == '__main__':
    verb = sys.argv[-1]
    if verb == 'rule':
        print(json.dumps(rule()))
    elif verb == 'build':
        build()
    elif verb == 'check':
        check()
    elif verb == 'specs':
        print('\n'.join(map(str, specs())))
    elif verb == 'fol-specs':
        import HR_run
        print('\n'.join(map(str, HR_run.fol_ready(specs(fol=True)))))
    else:
        raise SystemExit(__doc__)
