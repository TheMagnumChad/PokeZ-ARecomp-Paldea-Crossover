"""XS: Starfall Street finale + Clive's base-exit talks as a delta stage over VB's tz-open-06 (private/xs-finale-01).

Same pattern as VB_open over UY_open: the TZ builder is re-run with VB's/UY's/UK's edits plus ours, and only members that
differ from tz-open-06 are kept. Evidence (SV Violet 4.0.0, read-only; XS_starfall.md "Round 2"):
  * team_0115 (Clavell reveal): event_npc_team_0115_principal (tr0080_00) set to (2392.5, -1886) yaw 0 at the Academy door,
    p1_msc1 frame; Y 165.64 from team_0115_main_0.trsog. Battle clavel_01_<player starter> @ school_gate_btpos.
  * team_0130 (Penny battle): room a_sch_ground01 (= port p1_eh09, KN_rooms.md). Battle tail sets botan (14.75, 18.5) yaw
    172.87, player (16.75, -3.5), Clive (24, 7.5); trainer botan_01 @ sch_ground02_btpos.
  * team_0190 (farewell): event_npc_team_0190_botan (2392.52, 142.59, -1753.48) yaw 0 (team_0190_pre_start_0.trsog) = TZ's
    common_0225 Penny actor spot, so the farewell is the last branch on TZ's 'penny' row; GIVE_ITEM 2229 = TM169 Draco Meteor
    -> Z-A ITEMID_WAZAMASIN58 (SE_tm_rewards.INSTALL_TMS[169]).
  * ajito_<crew>_040: Clive (nelke, tr0081_00 = W24 4010) lines in script order. Only Segin's Clive spot is decoded
    (1497.69, -2553.32, yaw -174.3); the other four stand 2.5 u in front of the decoded player/leader spot (shortcut).
Teams: Compass option XS_OPTION (default 1, DK/W25 convention) of clavel_01_<starter>_optN and botan_01_optN.

    python -B XS_finale.py --stage | --check | --specs | <plan.json> [--dry-check]
"""
import math
import os
import re
import sys
from pathlib import Path

os.environ.setdefault('W6_TALK', 'tf21')
import VB_open as V  # noqa: E402

U, T, S, E, QF = V.U, V.T, V.S, V.E, V.QF
trainers = T.trainers
STAGE, BASE = U.PRIVATE / 'xs-finale-01', V.STAGE
LAYER = {'w6c_ingredient': 'XS_finale'}
OPTION = int(os.environ.get('XS_OPTION', '1'))
CLEARS = [f'CROSSOVER_SV_DAN_{c}_CLEAR' for c in ('AKU', 'HONOO', 'DOKU', 'FAIRY', 'KAKUTOU')]
DAN_FINAL = 'FSYS_YMAP_SCENARIO_DAN_FINAL'
TM_DRACO = 'ITEMID_WAZAMASIN58'
CLAVELL_T, PENNY_T, CLIVE_T = 4009, S.PENNY, S.CLAVELL          # tr0080 principal; tr0050 junior; tr0081 (Clive look)
PACKS = {CLAVELL_T: 'tr0080_principal-tr0080_00'}
STARTERS = ('kusa', 'hono', 'mizu')
CLIVE = {  # crew: (x, z, yaw deg, exact?, ajito_<crew>_040 nelke labels in script order)
    'aku': (1497.69, -2553.32, -174.3, True, (1, 2, 8, 9, 10, 11, 13, 15, 16)),
    'honoo': (3570.71, -1971.43, 124.0, False, (1, 4, 5, 6, 7, 9, 11, 12, 13)),
    'doku': (3120.64, -3199.76, -160.0, False, (1, 3, 4, 5)),
    'fairy': (2227.35, -4800.39, 180.0, False, tuple(range(1, 11))),
    'kakutou': (4477.45, -3650.06, -170.0, False, (1, 2, 8, 9, 11, 14, 15, 16)),
}
KEYS = ('xs_clavell', 'xs_clavell_post', 'xs_penny', 'xs_farewell', *(f'xs_clive_{c}' for c in CLIVE))
QA = {'xs_clavell': ('xs_clavell', ()), 'xs_penny': ('xs_penny', ('xs_clavell', 'xs_clavell_post'))}
S.QA_SEEDS = {**S.QA_SEEDS, **QA}      # TZ's preflight checks TZ_VARIANT against this table (our process only)


def fname(key):
    return 'PLD_TZ_' + key.upper()          # S.flag() outside build(), where our keys are not registered


def clive_spot(crew):
    x, z, yaw, exact, _ = CLIVE[crew]
    if not exact:          # shortcut: SV's own Clive spot is in the undecoded ajito_<crew>_040 scene; 2.5 u ahead of the player
        a = math.radians(yaw)
        x, z, yaw = x + 2.5 * math.sin(a), z + 2.5 * math.cos(a), yaw + 180.0
    y = trainers.ground_y(x, z)
    U.require(y is not None, f'XS no ground height for Clive at {crew}')
    return S.WORLD, (round(x, 3), y, round(z, 3)), math.radians(yaw), CLIVE_T


def locations():
    out = {'xs_clavell': (S.CITY, (2392.5, 165.64, -1886.0), 0.0, CLAVELL_T),
           'xs_penny': (S.YARD, (14.75, 0.0, 18.5), math.radians(172.87), PENNY_T)}
    out.update({f'xs_clive_{c}': clive_spot(c) for c in CLIVE})
    return out


def battle_entries(za):
    saved = trainers.PROFILE
    trainers.PROFILE = 'compass'
    try:
        sv = trainers.read_sv()
    finally:
        trainers.PROFILE = saved
    context = trainers.load_ctx(sv, za)
    out = []
    for key, who, source in ([(f'xs_clavell_{s}', 'xs_clavell', f'clavel_01_{s}_opt{OPTION}') for s in STARTERS] +
                             [('xs_penny', 'xs_penny', f'botan_01_opt{OPTION}')]):
        stock = sv['trdata'][source]
        cls = trainers.za_class('sch_girl' if who == 'xs_penny' else 'businessman', None)   # OZ/UT stand-in classes
        row, team, cls = trainers.project_trainer(stock, za['donor'], context, trainers.DOUBLES, trainer_class=cls)
        trid, battle = f'pld_tz_{key}', f'btl_pld_tz_{key}'
        row['trid'] = trid
        out.append({'sv_id': source, 'key': key, 'who': who, 'trid': trid, 'btl': battle,
                    'court': f'bae_pld_tz_{who}_01', 'name_label': stock['trNameLabel'], 'class': cls,
                    'ids': {'trid': trid, 'btl': battle, 'npc': S.actor(who), 'flag': f'PLD_TZ_{key.upper()}_WON'},
                    'za_row': row, 'team': team})
    return out


# ------------------------------------------------------------------ rows
def say(bank, who, event, *labels):
    return E.cmd(3, S.actor(who), bank.name, bank.msg(*(f'{event}_{s}' for s in labels)), '1')


def all_clear():
    return [E.on(c) for c in CLEARS]


def finale_rows(bank, battles):
    done, on, off = (lambda k: E.setflag(S.flag(k))), (lambda k: E.on(S.flag(k))), (lambda k: E.off(S.flag(k)))
    heal = E.cmd(22, 'DemoPlay', S.HEAL)
    pre = [say(bank, 'xs_clavell', 'team_0115', 'nelke_01', 'nelke_02a', 'nelke_03', 'nelke_04', 'nelke_05'),
           say(bank, 'xs_clavell', 'team_0115', 'nelke_06', 'nelke_07a', 'nelke_08', 'nelke_09a', 'nelke_10',
               'nelke_11', 'nelke_12', 'nelke_13', 'nelke_14', 'nelke_15'), heal]
    post = say(bank, 'xs_clavell', 'team_0115', *(f'nelke_{i}' for i in range(16, 31)), 'nelke_32')
    clavell = [E.branch([on('xs_clavell'), off('xs_clavell_post')], post, done('xs_clavell_post'))]
    clavell += [E.branch(all_clear() + [off('xs_clavell'), E.work(E.CHOICES[s][0])], *pre,
                         E.cmd(23, battles[f'xs_clavell_{s}'])) for s in STARTERS]
    clavell.append(E.branch(all_clear() + [off('xs_clavell')], *pre, E.cmd(23, battles['xs_clavell_kusa'])))
    talk = [E.row(1, [S.actor('xs_clavell')], *clavell)]
    c = 'team_0130'
    talk.append(E.row(1, [S.actor('xs_penny')], E.branch(
        [on('xs_clavell'), off('xs_penny')],
        say(bank, 'xs_penny', c, *(f'cassiopeia_{i:02}' for i in (1, 2, 3, 4, 5, 6, 7, 10))),
        say(bank, 'yard', c, 'nelke_01'), say(bank, 'xs_penny', c, 'cassiopeia_11'), say(bank, 'yard', c, 'nelke_03'),
        say(bank, 'xs_penny', c, 'cassiopeia_12', 'cassiopeia_13'), say(bank, 'yard', c, 'nelke_04'),
        say(bank, 'xs_penny', c, *(f'cassiopeia_{i:02}' for i in (9, 14, 15, 16, 17))), heal,
        E.cmd(23, battles['xs_penny']))))
    for crew, (*_, labels) in CLIVE.items():
        key = f'xs_clive_{crew}'
        talk.append(E.row(1, [S.actor(key)], E.branch(
            [E.on(f'CROSSOVER_SV_DAN_{crew.upper()}_CLEAR'), off(key)],
            say(bank, key, f'ajito_{crew}_040', *(f'nelke_{i:02}' for i in labels)), done(key))))
    farewell = E.branch([on('xs_penny'), off('xs_farewell')],
                        say(bank, 'penny', 'team_0190', *(f'botan_{i:02}' for i in (1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12))),
                        E.cmd(25, TM_DRACO, '1'),
                        say(bank, 'penny', 'team_0190', *(f'botan_{i:02}' for i in range(13, 19))), done('xs_farewell'))
    return talk, farewell


def wrap_rows(original):
    def rows(bank, battles, links):
        talk, choices, menus = original(bank, battles, links)
        mine, farewell = finale_rows(bank, battles)
        penny, = [r for r in talk if r['params'] == [S.actor('penny')]]
        penny['branches'].append(farewell)        # last: VB edits the opening branch (index 0)
        return talk + E.w.wrap_prebattle(mine), choices, menus
    return rows


def wrap_append(original):
    """Win rows of our battles: Clavell -> xs_clavell; Penny -> xs_penny + DAN_FINAL off (SV team_0160)."""
    wins = {f'btl_pld_tz_xs_clavell_{s}': [E.setflag(S.flag('xs_clavell'))] for s in STARTERS}
    wins['btl_pld_tz_xs_penny'] = [E.setflag(S.flag('xs_penny')), E.cmd(8, DAN_FINAL, 'FALSE')]

    def append(raw, new_rows, before=None):
        for row in new_rows:
            if row['kind'] == 12 and row['params'] and row['params'][0] in wins:
                row['branches'] = [E.branch([E.always()], *wins[row['params'][0]])]
        return original(raw, new_rows, before=before)
    return append


def wrap_actors(original):
    def actors():
        za, battles, current = original()
        mine = locations()
        U.require(not current.keys() & mine.keys(), 'XS actor collision')
        return za, battles + battle_entries(za), current | mine
    return actors


def wrap_placement(original):
    """Clavell's three trainer rows pick by starter work (TZ's gate pattern)."""
    by_trid = {f'pld_tz_xs_clavell_{s}': s for s in STARTERS}

    def build_placement(npcs, ids, *, trainer_info=None, **kw):
        if trainer_info and S.actor('xs_clavell') in trainer_info:
            trainer_info = dict(trainer_info)
            trainer_info[S.actor('xs_clavell')] = [
                ([{'param': [{'condition': 'work_condition', 'op': 1, 'param': [E.FIRST, E.CHOICES[by_trid[t]][0]]}]}],
                 t, court) for _, t, court in trainer_info[S.actor('xs_clavell')]]
        return original(npcs, ids, trainer_info=trainer_info, **kw)
    return build_placement


class Bank(T.Bank):
    """TZ's bank, but stems come from each label's event id (common_NNNN, team_NNNN, ajito_<crew>_040)."""

    def build(self, lower):
        from W7S_convert import LIVE_VERIFIED, za_census
        from W17_msg import Msg

        allowed = set(za_census()[0]) | LIVE_VERIFIED
        langs = set(T.qm.SV_LANG.values())
        stem_of = {}
        for labels in self.labels.values():
            for label in labels:
                stem_of[label] = re.match(r'(common_\d+|team_\d+|ajito_[a-z]+_\d+)_', label).group(1)
        stems = {(lang, ev): f'message/dat/{lang}/script/{ev}' for lang in langs for ev in set(stem_of.values())}
        raw = T.du.source.resolve([s + ext for s in stems.values() for ext in ('.dat', '.tbl')])
        banks = {}
        for key, stem in stems.items():
            dat, tbl = (raw[stem + ext][1] for ext in ('.dat', '.tbl'))
            U.require(dat is not None and tbl is not None, f'Missing SV text bank: {stem}')
            bank = Msg(dat, tbl)
            banks[key] = {n: parts for n, (parts, _) in zip(bank.labels, bank.lines, strict=True)}
        _, bases = T.qm.namelist_members(allowed, lower.get)

        def parts(lang, labels):
            missing = [l for l in labels if l not in banks[lang, stem_of[l]]]
            U.require(not missing, f'XS SV label missing: {missing}')
            return [tuple(banks[lang, stem_of[l]][l]) for l in labels]
        return T.qm._bank_files(self.labels, parts, (self.name, 'msg_pld_tz_max'), allowed, bases)


def wrap_qa(original):
    def qa_variant(raw, key, locs):
        out = original(raw, key, locs)
        if key not in QA:
            return out
        rows = T.trigger.rows(out)
        # TZ's qa_variant puts the seed copy ahead of the original row: the first match is the seed
        index = next(i for i, row in enumerate(rows) if row['kind'] == 1 and row['params'] == [QF.PK.NEMONA_PO])
        seed = rows[index]
        for group in seed['branches'][0]['cmds']:
            group[-1:-1] = [E.setflag(c) for c in CLEARS]        # the five base clears, before the hop
        return _replace(out, index, seed)
    return qa_variant


def _replace(raw, index, row):
    from UT_team_star import replace_rows
    return replace_rows(raw, {index: row})


def post(mods):
    """Room battle court for the yard, and appearance gates for our actors (placement element conditions)."""
    from W9_flat import Schema
    from W9_flat_write import encode
    files, roots = mods['ek5'], mods[QF.VSA]
    # The TZ chain's system_flag table lacks DD's five clears (they live in w7-sv-flags); register them here so the
    # gates and the QA seed resolve when this table wins the mount.
    flags = T.B.L['flags']
    files[flags] = T._append_flags(files[flags], CLEARS, trainers.read_za(), 2048)
    for name in T.ce.aliases(T.ce.root_path(S.YARD)):
        if name in roots and T.B.court_container_link(S.YARD).encode() not in roots[name]:
            roots[name] = E.link(roots[name], T.B.court_container_link(S.YARD))
    for k, v in T.B.court_container_files(S.YARD).items():
        U.require(files.setdefault(k, v) == v, f'XS court container collision: {k}')

    def flag(name, op):
        return {'param': [{'condition': 'flag_condition', 'op': op, 'param': [name]}]}
    gates = {S.actor('xs_clavell'): [flag(c, 1) for c in CLEARS] + [flag(fname('xs_clavell_post'), 2)],
             S.actor('xs_penny'): [flag(fname('xs_clavell'), 1), flag(fname('xs_penny'), 2)]}
    gates.update({S.actor(f'xs_clive_{c}'): [flag(f'CROSSOVER_SV_DAN_{c.upper()}_CLEAR', 1),
                                              flag(fname(f'xs_clive_{c}'), 2)] for c in CLIVE})
    schema = Schema(T.B._za(T.PLACEMENT.removesuffix('.bin') + '.bfbs'))
    table = schema.decode(files[T.PLACEMENT])
    hit = set()
    for group in table['values']:
        for row in group['root']:
            if row['id'] in gates:
                for cond in row['appearingConditionList']:
                    cond['element'] = list(gates[row['id']])
                hit.add(row['id'])
    U.require(hit == gates.keys(), f'XS placement rows missing: {sorted(gates.keys() - hit)}')
    files[T.PLACEMENT] = encode(schema, table)
    U.require(schema.decode(files[T.PLACEMENT]) == table, 'XS placement readback')


def build():
    saved = (T.actor_rows, T.PACKS, S.rows, S.FLAG_KEYS, S.QA_SEEDS, T.trigger.append, T.B.build_placement,
             T.Bank, T.qa_variant)
    T.actor_rows = wrap_actors(T.actor_rows)
    T.PACKS = T.PACKS | PACKS
    S.rows = wrap_rows(S.rows)
    S.FLAG_KEYS = S.FLAG_KEYS + KEYS
    S.QA_SEEDS = {**S.QA_SEEDS, **QA}
    T.trigger.append = wrap_append(T.trigger.append)
    T.B.build_placement = wrap_placement(T.B.build_placement)
    T.Bank = Bank
    T.qa_variant = wrap_qa(T.qa_variant)
    try:
        mods, variants, report = V.build()
    finally:
        (T.actor_rows, T.PACKS, S.rows, S.FLAG_KEYS, S.QA_SEEDS, T.trigger.append, T.B.build_placement,
         T.Bank, T.qa_variant) = saved
    post(mods)
    report['xs'] = {'base': BASE.name, 'base_sha256': U.seal(BASE / 'manifest.json'), 'compass_option': OPTION,
                    'actors': {k: [v[0], list(v[1]), round(math.degrees(v[2]), 2), v[3]] for k, v in locations().items()},
                    'flags': [fname(k) for k in KEYS], 'requires': CLEARS + [DAN_FINAL],
                    'tm': {'sv_item': 2229, 'tm': 169, 'operand': TM_DRACO}, 'native_verified': False}
    return mods, variants, report


def effective():
    files, variants = V.effective()
    base = U.read(BASE / 'manifest.json')
    return files | base['files'], variants | base['variants']


def publish(check):
    saved = U.STAGE, U.build, U.effective
    U.STAGE, U.build, U.effective = STAGE, build, effective
    try:
        return U.publish(check)
    finally:
        U.STAGE, U.build, U.effective = saved


def parents(fn, *args):
    """Our QA seeds exist only in xs-finale-01: the parent chain checks/mounts its base map, ours overrides it."""
    saved = T.VARIANT
    T.VARIANT = '' if saved in QA else saved
    try:
        return fn(*args)
    finally:
        T.VARIANT = saved


def preflight():
    from ST_open_preflight import _stage_members
    parents(V.preflight)
    doc = _stage_members(STAGE, QF.long, T.VARIANT)
    U.require(U.seal(BASE / 'manifest.json') == doc['report']['xs']['base_sha256'], 'XS base tz-open-06 changed')
    return doc


def staged(doc):
    stage = U.STAGE
    U.STAGE = STAGE
    try:
        return list(U.staged(doc))
    finally:
        U.STAGE = stage


def mount(value, data):
    from W9X_titan import private_write
    doc = preflight()
    report = parents(V.mount, value, data)
    for mod, member, source in staged(doc):
        private_write(QF._target(Path(data), mod, member), source.read_bytes())
    for member, body in T.cast.tables(lambda member: QF._target(Path(data), 'ek5', member).read_bytes()).items():
        private_write(QF._target(Path(data), 'ek5', member), body)
    return dict(report, xs=STAGE.name)


select = T.select


def specs():
    """One proof spec: seed at Clavell with the five clears, talk, battle start (VB homeroom spec as template)."""
    import json
    folder = U.TEMP / 'xs'
    label = 'xs-finale-a01'
    U.require(not (U.RUNS / label).exists() and not (U.PRIVATE / 'unified-za-qa' / label).exists(), f'XS label used: {label}')
    source = U.TEMP / 'vb' / 'vb-homeroom-a03'
    plan = U.read(source.with_suffix('.json'))
    spec = U.read(source.with_name(source.name + '-spec.json'))
    plan['label'], plan['fo_host']['layers'] = label, LAYER
    # keep VB's load + seed taps (through the lighthouse seed talk at f3010), then talk Clavell through team_0115
    seed = [tap for tap in plan['input'].split(',') if int(tap.split(':', 1)[0]) <= 3010]
    plan['input'] = ','.join([*seed, *(f'{f}:A:8' for f in range(9200, 12001, 70))])
    plan['stop_frame'], plan['capture_frames'] = 14000, list(range(9100, 14000, 400))
    spec.setdefault('env', {})['TZ_VARIANT'] = 'xs_clavell'
    spec.update(label=label, purpose=f'Hidden muted {STAGE.name} QA on a private save. Seed hops to Director Clavell at '
                'the Academy door with the five Team Star clears set; talk through team_0115 and reach the Clavell battle '
                '(starter-matched Compass team). Requires the lead-assigned TF_GIFT_HOST.',
                command=[*spec['command'][:2], Path(__file__).resolve().as_posix(), (folder / f'{label}.json').as_posix()])
    pp, sp = folder / f'{label}.json', folder / f'{label}-spec.json'
    for path, doc in ((pp, plan), (sp, spec)):
        path.write_text(json.dumps(doc, indent=1) + '\n', encoding='utf-8')
    (U.TEMP / 'xs-new-specs.txt').write_text(sp.as_posix() + '\n', encoding='utf-8')
    return sp


def main(argv):
    if argv in (['--stage'], ['--check']):
        doc = publish(check=argv == ['--check'])
        print(STAGE.name, len(doc['files']), 'members', len(doc['variants']), 'variants')
        return 0
    if argv == ['--specs']:
        print(specs())
        return 0
    U.require(len(argv) in (1, 2) and argv[1:] in ([], ['--dry-check']), 'Expected <plan.json> [--dry-check]')
    plan = U.read(Path(argv[0]))
    U.require(plan['fo_host']['layers'] == LAYER, 'Unexpected XS layer')
    doc = preflight()
    if argv[1:] == ['--dry-check']:
        U.TV.SU.dry_check(plan)
        print(STAGE.name, len(staged(doc)), 'sealed members checked')
        return 0
    host = os.environ.get('TF_GIFT_HOST', '')
    U.require(re.fullmatch(r'mh-\d{2,3}', host), 'Set TF_GIFT_HOST to the built Orb-aware host label')
    runner = U.TV.SU.mh17()
    runner.LAYERS['w6c_ingredient'].add('XS_finale')
    runner.run.HOST_JOB, runner.run.HOST_DIR = host, 'za-' + host
    for module, env, log in ((U.TF.HOST_MODULE, U.TF.HOST_ENV, 'tf-open'), ('uy-orb', 'LARECOMP_UY_ORB', 'uy-orb')):
        runner.MODULES[module] = f'[{log}]'
        runner.run.INSTALL_LINES[module] = rf'\[{log}\] installed'
        runner.run.VALUES[env] = {'1'}
    return runner.main([str(Path(argv[0]))])


if __name__ == '__main__':
    sys.modules['XS_finale'] = sys.modules[__name__]
    raise SystemExit(main(sys.argv[1:]))
