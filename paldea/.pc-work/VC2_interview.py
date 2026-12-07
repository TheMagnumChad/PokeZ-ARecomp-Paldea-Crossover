"""Violet labels, choices and League gate event rows."""
from string import ascii_lowercase
from unicodedata import normalize

import VC_league as vc
from VC_interview import BANK, GOAL_FLAGS, GYM_FLAGS
from QM_text import RUBY
from VC2_fades import IN, OUT, command as fade

GATEKEEPER = 'npc_pld_vc_gate'
YESNO = ('msg_ui_btlteam_yes', 'msg_ui_btlteam_no')
PROMPTS = tuple(f'champ_0180_question_{i:02}' for i in range(1, 8)) + (
    'champ_0180_question_08c', 'champ_0180_question_09b', 'champ_0180_question_10b',
)
OPTIONS = tuple(tuple(f'champ_0180_select_{i:02}{suffix}' for suffix in ascii_lowercase[:n])
                for i, n in enumerate((3, 3, 3, 3, 8, 8, 8, 3, 3), 1)) + (YESNO,)
INTRO = tuple(f'champ_0180_ground_{i:02}' for i in range(1, 10))
LEAD_IN = ((), ('champ_0180_ground_10',), ('champ_0180_ground_11',),
           ('champ_0180_ground_12',), ('champ_0180_ground_13',), ('champ_0180_ground_14',),
           ('champ_0180_ground_15',),
           ('champ_0180_ground_16', 'champ_0180_question_08a', 'champ_0180_question_08b'),
           ('champ_0180_ground_17', 'champ_0180_question_09a'),
           ('champ_0180_ground_18', 'champ_0180_question_10a'))
FAILED = tuple(f'champ_0180_failed_{i:02}' for i in range(1, 5))
PASSED = tuple(f'champ_0200_ground_{i:02}' for i in (1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12))
GATE_PROMPT = 'champ_0170_staff_01'
ROOF_PROMPT = 'champ_0260_system_01'
LEADER_GYM = (4, 0, 1, 5, 3, 2, 6, 7)
TYPE_GYM = (2, 1, 3, 5, 0, 6, 7, 4)
TYPE_PROMPTS = tuple(f'{PROMPTS[6]}_vc_{i}' for i in range(8))
SOURCES = {
    'script/champ_0180': (*INTRO, *PROMPTS, *(p for row in LEAD_IN for p in row),
                         *(p for row in OPTIONS[:-1] for p in row), *FAILED, 'champ_0180_stopper_01'),
    'script/champ_0200': (*PASSED, 'champ_0200_ground_05a', 'champ_0200_ground_05b', 'champ_0200_stopper_01'),
    'script/champ_0220': ('champ_0220_stopper_01', 'champ_0220_stopper_02'),
    'script/champ_0260': (ROOF_PROMPT,),
    'script/champ_0170': (GATE_PROMPT, 'champ_0170_staff_02'),
    'script/champ_leaguegate': ('champ_leaguegate_02', 'champ_leaguegate_04'),
    'common/btl_team': YESNO,
}


def local_type_question(units, leader, lang):
    if lang != 'French':
        return units
    # SV resolves the French elision tag and word slot against the chosen Gym Leader.
    pair = (0x10, 3, 0x1408, 1, 1, 0x10, 2, 0x0100, 1)
    starts = [i for i in range(len(units)) if units[i:i+len(pair)] == pair]
    if len(starts) != 1 or not leader:
        raise ValueError('French League Gym Leader variable changed')
    at = starts[0]
    first = normalize('NFD', chr(leader[0])).casefold()[0]
    prefix = 'd’' if first in 'aeiouy' else 'de '
    return (*units[:at], *map(ord, prefix), *(u for u in leader if u), *units[at+len(pair):])


def text_files():
    from W7S_convert import LIVE_VERIFIED, convert_units, za_census
    from W9_archive import Game
    from W17_dex import SV_LANG, ZA_LANGS
    from W17_msg import Msg, write_dat, write_tbl
    from sv_source import fixture_or_selected

    supported, _ = za_census()
    allowed = set(supported) | LIVE_VERIFIED
    originals = [label for bank in SOURCES.values() for label in bank]
    labels = [*originals, *TYPE_PROMPTS]
    if len(labels) != len(set(labels)):
        raise ValueError('Duplicate retail League message label')
    files = {}
    with Game('sv', source=fixture_or_selected()) as game:
        paths = [f'message/dat/{lang}/{name}{ext}' for lang in sorted(set(SV_LANG.values()))
                 for name in SOURCES for ext in ('.dat', '.tbl')]
        owners = game.owners(paths)
        localized = {}
        for lang in sorted(set(SV_LANG.values())):
            rows = {}
            for bank, requested in SOURCES.items():
                stem = f'message/dat/{lang}/{bank}'
                parts = []
                for ext in ('.dat', '.tbl'):
                    path = stem + ext
                    part = game.read(path, owners[path][0]) if owners[path] else None
                    if part is None:
                        raise ValueError(f'Missing retail League message bank: {path}')
                    parts.append(part)
                messages = Msg(*parts)
                for label in requested:
                    if label not in messages.labels:
                        raise ValueError(f'Missing retail League message label: {lang}/{label}')
                    rows[label] = messages.get(label)[0]
            for i, label in enumerate(TYPE_PROMPTS):
                rows[label] = local_type_question(rows[PROMPTS[6]], rows[OPTIONS[5][i]], lang)
            # The undecorated slot is unused. Every active question uses the localized variant.
            rows[PROMPTS[6]] = rows[TYPE_PROMPTS[0]]
            lines = []
            for label in labels:
                converted, _, dropped = convert_units(rows[label], allowed | {RUBY})
                if dropped:
                    raise ValueError(f'Unsupported League message tag in {lang}/{label}: {dropped}')
                lines.append((converted, 0))
            dat, tbl = write_dat(lines), write_tbl([*labels, f'msg_{BANK}_max'])
            back = Msg(dat, tbl)
            if back.labels != labels or back.lines != lines:
                raise ValueError(f'League message bank failed readback: {lang}')
            localized[lang] = (dat, tbl)
    for lang in ZA_LANGS:
        for ext, body in zip(('.dat', '.tbl'), localized[SV_LANG[lang]], strict=True):
            files[f'ik_message/dat/{lang}/script/{BANK}{ext}'] = body
    return files


def move(endpoint):
    from math import degrees

    return {'code': 61, 'params': [*map(str, endpoint['arrival_xyz']), str(degrees(endpoint['yaw']))]}


def transition(endpoint, *, same_area=False):
    from VC_interview import warp

    return [fade(OUT), move(endpoint) if same_area else warp(endpoint), fade(IN)]


def say(*labels, speaker=vc.INTERVIEW_NPC):
    if not speaker:
        return [{'code': 32, 'params': [BANK, label, 'TRUE', 'chara_001_ob_n', '3']} for label in labels]
    return [{'code': 3, 'params': [speaker, BANK, label, '1']} for label in labels]


def commands(routes, sites):
    from W6C_build import STARTER_WORK
    from W25C_menu import HOST, key
    from W25_gym_tests import SET, branch, off, on

    menus, results = {}, []
    badges = [on(flag) for flag in vc.BADGES]
    allowed = [*badges, off(vc.INTERVIEW_PASSED)]
    rejected = [SET(vc.INTERVIEW_FAILED), *say(*FAILED), *transition(sites['interview_failure'])]

    def add_menu(name, base, prompt, options, speaker):
        name = key(f'vc2_{name}')
        menus[name] = dict(prompt=prompt, bank=BANK, speaker=speaker, base=base, wide=True, options=list(options))
        return {'code': 22, 'params': [HOST, name]}

    def result(base, i, branches):
        results.append(dict(kind=10, params=[HOST, str(base + i)], branches=branches))

    questions = {i: add_menu(f'q{i}', 34000 + 10*i, prompt, options, vc.INTERVIEW_NPC)
                 for i, (prompt, options) in enumerate(zip(PROMPTS, OPTIONS, strict=True)) if i != 6}
    type_questions = [add_menu(f'q6_{i}', 34060, prompt, OPTIONS[6], vc.INTERVIEW_NPC)
                      for i, prompt in enumerate(TYPE_PROMPTS)]
    for i, options in enumerate(OPTIONS):
        base = 34000 + 10*i
        for j in range(len(options)):
            next_step = ([*say(*LEAD_IN[i+1]), type_questions[j] if i == 5 else questions[i+1]]
                         if i+1 < len(OPTIONS) else [])
            condition = None
            if (i == 1 and j != 2) or (i == 2 and j != 1) or (i, j) == (9, 1):
                next_step = rejected
            elif i in (3, 4):
                flags = GOAL_FLAGS if i == 3 else GYM_FLAGS
                next_step = [*(SET(flag, n == j) for n, flag in enumerate(flags)), *next_step]
            elif i in (5, 6):
                condition = on(GYM_FLAGS[(LEADER_GYM if i == 5 else TYPE_GYM)[j]])
            elif i == 7:
                condition = [{'name': 'work_condition', 'op': 1, 'params': [STARTER_WORK, str(j)]}]
            elif i == 8:
                condition = on(GOAL_FLAGS[j])
            if condition:
                branches = [branch([*allowed, condition], *next_step), branch(allowed, *rejected)]
            elif (i, j) == (9, 0):
                branches = []
                for first in (True, False):
                    for previous in (True, False):
                        conds = [*allowed, (off if first else on)(vc.INTERVIEW_FAILED),
                                 (on if previous else off)(vc.ELITE_CLEAR)]
                        flags = ([SET(vc.FIRST_PASS)] if first else []) + ([SET(vc.ELITE_DOOR)] if previous else [])
                        lines = [*PASSED[:4], f'champ_0200_ground_05{"a" if first else "b"}', *PASSED[4:-1]]
                        branches.append(branch(conds, *flags, SET(vc.INTERVIEW_PASSED), *say(*lines)))
            else:
                branches = [branch(allowed, *next_step)]
            result(base, j, branches)

    entrance = add_menu('gate', 34120, GATE_PROMPT, YESNO, GATEKEEPER)
    roof = add_menu('roof', 34130, ROOF_PROMPT, YESNO, '')
    not_champion = [*badges, off(vc.CHAMPION)]
    result(34120, 0, [
        branch([*not_champion, off(vc.INTERVIEW_PASSED)],
               *say('champ_leaguegate_02', speaker=GATEKEEPER), *transition(routes['league-interview'][1])),
        branch([*not_champion, on(vc.INTERVIEW_PASSED), off(vc.ELITE_CLEAR)],
               *transition(routes['league-battle'][1])),
        branch([*not_champion, on(vc.INTERVIEW_PASSED), on(vc.ELITE_CLEAR)],
               *transition(sites['roof_resume'], same_area=True)),
    ])
    result(34120, 1, [branch(not_champion, *say('champ_0170_staff_02', speaker=GATEKEEPER))])
    result(34130, 0, [branch([on(vc.ELITE_CLEAR), off(vc.CHAMPION)], *transition(routes['league-roof'][1]))])
    result(34130, 1, [branch([on(vc.ELITE_CLEAR), off(vc.CHAMPION)], move(routes['league-roof'][0]))])
    talk = [
        dict(kind=1, params=[vc.INTERVIEW_NPC], branches=[
            branch(allowed, *say(*INTRO), questions[0]),
            branch([on(vc.INTERVIEW_PASSED)], *say(PASSED[-1])),
        ]),
        dict(kind=1, params=[GATEKEEPER], branches=[
            branch([on(vc.CHAMPION)], *say('champ_leaguegate_04', speaker=GATEKEEPER)),
            branch(not_champion, entrance),
        ]),
    ]
    return talk, menus, results
