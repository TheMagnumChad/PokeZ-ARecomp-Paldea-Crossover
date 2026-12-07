"""Compose the League interview, battle variants and victory commands."""
import VC_league as vc

BANK = 'vc_league'
NEMONA_CONTACT = 'pos_event_champ_0280'
GYMS = ('Cortondo', 'Artazon', 'Levincia', 'Cascarrafa', 'Medali', 'Montenevera',
        'Alfornada', 'Glaseado')
LEADERS = ('Katy', 'Brassius', 'Iono', 'Kofu', 'Larry', 'Ryme', 'Tulip', 'Grusha')
TYPES = ('Bug', 'Grass', 'Electric', 'Water', 'Normal', 'Ghost', 'Psychic', 'Ice')
GOALS = ('Become Champion', 'Find powerful Pokémon', 'Battle Nemona')
GYM_FLAGS = tuple(f'CROSSOVER_VC_INTERVIEW_GYM_{i}' for i in range(len(GYMS)))
GOAL_FLAGS = tuple(f'CROSSOVER_VC_INTERVIEW_GOAL_{i}' for i in range(len(GOALS)))
QUESTIONS = (
    ('How did you travel here?', ('On foot', 'By riding a Pokémon', 'By flying')),
    ('Which academy do you attend?', ('Naranja Academy', 'Uva Academy', 'Blueberry Academy')),
    ('What brought you to the League?', ('To catch a Pokémon', 'For the Champion Assessment', 'To shop')),
    ('What will you do when you become Champion?', GOALS),
    ('Which Gym was hardest for you?', GYMS),
    ('Who was the Gym Leader there?', LEADERS),
    ('Which type did that Gym specialize in?', TYPES),
    ('Which type was your first partner Pokémon?', ('Grass', 'Fire', 'Water')),
    ('What did you say you would do after becoming Champion?', GOALS),
    ('Do you care about your Pokémon?', ('Yes', 'No')),
)
TEXT = {
    'ready': 'Welcome to the Champion Assessment. Answer each question to continue.',
    'refused': 'You need all eight Gym Badges to take the Champion Assessment.',
    'failed': 'You did not pass this interview. Speak to me when you are ready to try again.',
    'passed': 'You passed the interview. The Elite Four await through the rear door.',
}


def label(name):
    return f'msg_vc_{name}'


def text_files():
    from W17_dex import ZA_LANGS
    from W17_msg import write_dat, write_tbl

    text = dict(TEXT)
    for i, (prompt, choices) in enumerate(QUESTIONS):
        text[f'q{i}'] = prompt
        text.update({f'q{i}_{j}': choice for j, choice in enumerate(choices)})
    dat = write_dat([(tuple(map(ord, line)) + (0,), 0) for line in text.values()])
    tbl = write_tbl([*(label(name) for name in text), label('max')])
    return {f'ik_message/dat/{lang}/script/{BANK}.{ext}': body for lang in ZA_LANGS
            for ext, body in (('dat', dat), ('tbl', tbl))}


def warp(endpoint):
    import math

    return {'code': 6, 'params': [endpoint['area'], *map(str, endpoint['arrival_xyz']),
                                  '0.0', str(math.degrees(endpoint['yaw'])), '0']}


def commands(routes):
    from W25C_menu import HOST, key
    from W25_gym_tests import SET, branch, off, on
    from W6C_build import STARTER_WORK

    menus, results = {}, []
    allowed = [*(on(badge) for badge in vc.BADGES), off(vc.INTERVIEW_PASSED)]

    def menu(i):
        return {'code': 22, 'params': [HOST, key(f'vc_q{i}')]}

    def say(name):
        return {'code': 3, 'params': [vc.INTERVIEW_NPC, BANK, label(name), '1']}

    def choice_state(flags, j):
        return [SET(flag, idx == j) for idx, flag in enumerate(flags)]

    fail = [SET(vc.INTERVIEW_FAILED), say('failed'), warp(routes['league-interview'][0])]
    for i, (_, choices) in enumerate(QUESTIONS):
        base = 34000 + 10 * i
        menus[key(f'vc_q{i}')] = dict(prompt=label(f'q{i}'), bank=BANK, speaker=vc.INTERVIEW_NPC,
                                     base=base, wide=True,
                                     options=[label(f'q{i}_{j}') for j in range(len(choices))])
        for j in range(len(choices)):
            prerequisites = None
            answer = [menu(i + 1)] if i + 1 < len(QUESTIONS) else []
            if (i, j) in ((1, 0), (1, 2), (2, 0), (2, 2), (9, 1)):
                answer = fail
            elif i == 3:
                answer = [*choice_state(GOAL_FLAGS, j), *answer]
            elif i == 4:
                answer = [*choice_state(GYM_FLAGS, j), *answer]
            elif i in (5, 6):
                prerequisites = on(GYM_FLAGS[j])
            elif i == 7:
                prerequisites = [{'name': 'work_condition', 'op': 1, 'params': [STARTER_WORK, str(j)]}]
            elif i == 8:
                prerequisites = on(GOAL_FLAGS[j])
            branches = [branch(allowed, *answer)]
            if prerequisites:
                branches = [branch([*allowed, prerequisites], *answer), branch(allowed, *fail)]
            elif (i, j) == (9, 0):
                passed = [SET(vc.INTERVIEW_PASSED), say('passed')]
                branches = [
                    branch([*allowed, off(vc.INTERVIEW_FAILED), on(vc.ELITE_CLEAR)],
                           SET(vc.FIRST_PASS), SET(vc.ELITE_DOOR), *passed),
                    branch([*allowed, off(vc.INTERVIEW_FAILED)], SET(vc.FIRST_PASS), *passed),
                    branch([*allowed, on(vc.ELITE_CLEAR)], SET(vc.ELITE_DOOR), *passed),
                    branch(allowed, *passed),
                ]
            results.append(dict(kind=10, params=[HOST, str(base + j)], branches=branches))
    talk = dict(kind=1, params=[vc.INTERVIEW_NPC], branches=[
        branch(allowed, say('ready'), menu(0)),
        branch([on(vc.INTERVIEW_PASSED)], say('passed')),
        branch([[{'name': 'force_condition', 'op': 0, 'params': []}]], say('refused')),
    ])
    return talk, menus, results


def contact_box(site):
    from struct import unpack_from

    from sv_source import read_layered
    from W4_scene_write import parse
    from W6C_scene import name
    from W9_flat import Buf

    path = site['scene']
    raw = read_layered([path], limit=2 << 20)[path][1]
    root, = [obj for obj in parse(raw)['objects'] if name(obj) == NEMONA_CONTACT]
    collision, = [obj['payload'] for obj in root['children'] if obj['type'] == 'trinity_CollisionComponent']
    table = Buf(collision)
    collider = table.table(table.deref(table.root().field_at(1)))
    shape = table.table(table.deref(collider.field_at(1)))
    size = unpack_from('<3f', collision, shape.field_at(1))
    if any(not 0 < value <= 250 for value in size):
        raise ValueError('Unexpected Violet Nemona contact box dimensions')
    return dict(name=NEMONA_CONTACT, kind='contact', xyz=site['xyz'], rot=[0, site['yaw'], 0], size=size)


def table_builder(files, actors, variants, routes, sites, *, script=commands, geeta_return=None):
    import SL_encounters as sl
    import W25C_menu as menu
    import W6C_build as b
    import W6C_trigger as trigger
    import W6T_trainers as w
    from TF_open_lua import HEAL, PROTO, patch as patch_heal
    from W25_gym_tests import BATTLE, SET, _append_flags, branch, off, on
    from W25_glaseado import REG
    from W25b_tests import position_boxes
    from W8_luac import load
    from W9_flat_write import encode

    za = w.read_za()
    files = dict(files)
    flags = b.L['flags']
    files[flags] = _append_flags(files[flags], [vc.INTERVIEW_PASSED, vc.ELITE_DOOR], za, 2048)
    files[w.ZA_EVENT_FLAG] = _append_flags(files[w.ZA_EVENT_FLAG],
                                         [*vc.EXTRA_FLAGS, *GYM_FLAGS, *GOAL_FLAGS], za, w.EVENT_FLAG_BOUND)
    out = sl.encounter_tables(files, actors)
    out[flags] = files[flags]
    fallback = variants[-1]
    nemona = fallback['ids']['npc']
    assessment = [row for row in actors if not row.get('trader') and row['ids']['npc'] != nemona]
    battles = [*assessment, *variants]
    trdata = za['schema'].decode(files[b.L['trdata']])
    trdata['values'].extend(row['za_row'] for row in battles)
    out[b.L['trdata']] = b.sorted_trdata(encode(za['schema'], trdata))
    out[b.L['btl']] = w.build_btl(files[b.L['btl']], battles)

    heal = {'code': 22, 'params': ['DemoPlay', HEAL]}
    victory = w.build_result(files[b.L['result']], battles,
                             {row['ids']['btl']: vc.CHAMPION for row in battles if row['progress']})
    rows = trigger.rows(victory)[-len(battles):]
    clear_round = [SET(row['ids']['flag'], False) for row in battles if row['area'] == vc.CHAMBER]
    music_flags = dict(zip(('Rika', 'Geeta', 'Nemona'), vc.MUSIC, strict=True))
    loss = []
    for actor, row in zip(battles, rows, strict=True):
        cmds = row['branches'][0]['cmds'][0]
        if flag := music_flags.get(actor['name']):
            cmds.append(SET(flag))
        if actor['name'] in ('Hassel', 'Nemona'):
            cmds.append(heal)
        if actor['ids']['flag'] == vc.ELITE_CLEAR:
            cmds.append(SET(vc.ELITE_DOOR))
        if actor['name'] == 'Geeta':
            cmds.extend(geeta_return or [warp(routes['league-interview'][0])])
        if actor['area'] == vc.CHAMBER or actor['name'] == 'Geeta':
            restart = [*clear_round, SET(vc.ELITE_DOOR, False)] if actor['area'] == vc.CHAMBER else []
            loss.append(dict(kind=13, params=row['params'], branches=[
                branch(row['branches'][0]['conds'], *restart, heal, warp(routes['league-interview'][0]),
                       {'code': 27, 'params': ['BATTLE_LOSE_STAY']})
            ]))
    original = files[b.L['result']]
    wildcard = next((i for i, row in enumerate(trigger.rows(original))
                     if row['kind'] in (12, 13) and not row['params']), None)
    out[b.L['result']] = trigger.append(original, [*rows, *loss], before=wildcard)

    prebuilt = w.trainer_talk_rows(assessment)
    for actor, row in zip(assessment, prebuilt, strict=True):
        active = [*(on(flag) for flag in actor['requires']), off(actor['ids']['flag'])]
        cmds = [BATTLE(actor['ids']['btl'])]
        if actor['name'] in ('Rika', 'Geeta'):
            cmds.insert(0, heal)
        row['branches'] = [branch(active, *cmds)]
    gates = [on(vc.CHAMPION), off(vc.NEMONA_WON)]

    def work(row):
        return [{'name': 'work_condition', 'op': 1, 'params': [b.STARTER_WORK, row['starter_work']]}]

    nemona_branches = [
        branch([*gates, work(row)], BATTLE(row['ids']['btl'])) for row in variants[:-1]
    ] + [branch(gates, BATTLE(fallback['ids']['btl']))]
    prebuilt.append(dict(kind=1, params=[nemona], branches=nemona_branches))
    interview, menus, results = script(routes)
    interviews = interview if isinstance(interview, list) else [interview]
    out.update(b.talk_tables(b.wrap_prebattle([*prebuilt, *interviews]), files))
    contact, = b.wrap_prebattle([dict(kind=5, params=[NEMONA_CONTACT], branches=nemona_branches)])
    out[b.MAP_TRIGGER] = trigger.append(out[b.MAP_TRIGGER], [contact, *results])
    out[REG] = position_boxes(files[REG], [contact_box(sites[NEMONA_CONTACT])], area=vc.AREA)

    raw = out[menu.EVENT]
    if HEAL not in load(raw)['protos'][PROTO]['k']:
        raw = patch_heal(raw)
    out[menu.EVENT] = menu.patch(raw, menus, extend=True)

    # Set the local spawner binding in both placement groups. Nemona keeps one
    # physical spawner and swaps the trainer metadata with the same starter work.
    logical = b.L['placement'] + '.bin'
    schema = b.Schema(b._za(b.L['placement'] + '.bfbs'))
    document = schema.decode(out[logical])
    interior = {row['ids']['npc'] for row in actors if row['area'] != vc.AREA}
    for group in document['values']:
        for row in group['root']:
            conditions = row['appearingConditionList']
            if row['id'] in interior:
                for cond in conditions:
                    for spawner in cond['spawnerObjectInfoList']:
                        spawner['createScenePath'] = './'
            if row['id'] == nemona and conditions[0]['spawnerObjectInfoList'][0]['placementNpcInfo']:
                elements = conditions[0]['element']
                row['appearingConditionList'] = b.with_trainer_info(
                    row, [(elements + [{'param': work(team)}] if team is not fallback else elements,
                           team['ids']['trid'], team['court']) for team in variants])['appearingConditionList']
    out[logical] = encode(schema, document)
    return out
