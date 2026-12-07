"""Private Blueberry trial ingredients and W21's late event composition."""
import argparse
import json
from pathlib import Path

import SL_encounters as sl
from sv_source import fixture_or_selected

PENNY = 'penny-02'
BLUEBERRY = 'blueberry-02'
TRIALS = 'trials-01'
TJ_TRIALS = 'trials-02'
BANK = 'sz_blueberry'
DRAGON_ACTIVE = 'FEVT_SDC02_DRAGON_CHALLENGE'
DRAGON_ELIGIBLE = 'CROSSOVER_TJ_DRAGON_ELIGIBLE'
FLIGHT_ACTIVE = 'CROSSOVER_SZ_FLIGHT_ACTIVE'
GLIDE = 'FSYS_RIDE_GLIDE_ENABLE'
CHALLENGERS = (
    ('Craig', 'dragonchallenge_01', 'tr1610_badultm-tr1610_00_00'),
    ('Winter', 'dragonchallenge_02', 'tr1630_badultf-tr1630_00_00'),
    ('Ray', 'dragonchallenge_03', 'tr1610_badultm-tr1610_00_00'),
)
CAST = tuple(row[2] for row in (sl.PENNY, *sl.ELITE, *CHALLENGERS))
SCENE = 'world/scene/parts/event/event_scenario/main_scenario/{0}_/{0}_{1}_0.trsog'
FLIGHT_SECONDS = 30
FLIGHT_GATES = ('CROSSOVER_SZ_FLIGHT_FIRST', 'CROSSOVER_SZ_FLIGHT_SECOND')

# The topics and answer facts follow the Violet quiz. These use a text interface.
QUIZ = (
    ('Where does Pikachu store electricity?', ('Tail', 'Cheeks', 'Ears'), 1),
    ('What does Venonat use like radar?', ('Feet', 'Antennae', 'Eyes'), 2),
    ('Which cup houses Antique Form Sinistea?', ('A cup marked underneath', 'A cup with a cracked handle',
                                                'A cup with a striped rim'), 0),
    ('A pink Minior is on the right, a blue one in the middle, and a green one on the left. '
     'They will all close their shells. Remember where the pink one was.', ('Ready', 'Leave'), 0),
    ('Which closed shell belongs to the pink Minior?', ('Left', 'Right', 'Middle'), 1),
    ('Which part of Granbull would make the softest pillow?', ('Jaw', 'Paws', 'Belly'), 2),
)
SANDWICH = (
    ('A club member offers a hot pepper. Pick a trade for the trial supplies.',
     ('Trade prosciutto and oil for jalapeno', 'Keep the mild filling'), 0),
    ('The condiment trader wants your cucumber. Which condiment do you take?', ('Ketchup', 'Chili sauce'), 1),
    ('Choose the last filling for your sandwich.', ('Potato salad', 'Chorizo'), 1),
    ('Serve the sandwich made with your trial supplies?', ('Serve it', 'Start over'), 0),
)
MESSAGES = {
    'quiz_fail': 'That round is over. Talk to me to start again.',
    'sandwich_fail': 'This sandwich needs more heat. Talk to me to try another set of ingredients.',
    'pass': 'Trial complete. Talk to me again for the Elite Four battle.',
    'flight_locked': 'Unlock gliding before taking this timed route.',
    'flight_fail': 'The route is incomplete. Talk to me at the court to try again.',
    'dragon_begin': 'Defeat Craig, Winter, and Ray. Then report back here.',
    'dragon_wait': 'All three League Club trainers must be defeated before you can challenge me.',
}


def placements(source, scenario, part, keys):
    from W4_scene_write import parse
    from W6C_scene import name, pose
    from W9_archive import Game

    logical = SCENE.format(scenario, part)
    with Game('sv', source=source) as game:
        objects = {name(obj): obj for obj in parse(game.read_required(logical))['objects']}
    result = {}
    for key in keys:
        _, rot, xyz = pose(objects[key])
        result[key] = dict(xyz=list(xyz), yaw=rot[1], scene=logical)
    return result


def challenger_sites(source):
    keys = [f'event_npc_sdc02_4kings_d_02_challenge_npc_{i:02d}' for i in range(1, 4)]
    sites = placements(source, 'sdc02_4kings_d_02', 'always', keys)
    return {row[0]: sites[key] for row, key in zip(CHALLENGERS, keys, strict=True)}


def flight_start(source):
    key = 'event_npc_sdc02_4kings_b_02_poke_legend'
    return placements(source, 'sdc02_4kings_b_02', 'main', (key,))[key]['xyz']


def command(code, *params):
    return {'code': code, 'params': list(params) or None}


def say(label):
    return command(32, BANK, f'msg_sz_{label}', 'TRUE', 'chara_001_ob_n', '3')


def stage_data(source, *, dragon_eligibility=False):
    from W17_dex import ZA_LANGS
    from W17_msg import write_dat, write_tbl

    text = dict(MESSAGES)
    if dragon_eligibility:
        text['dragon_refuse'] = 'Every Pokémon in your party must be one you caught in the Terarium.'
    for route, questions in (('quiz', QUIZ), ('sandwich', SANDWICH)):
        for i, (prompt, choices, _) in enumerate(questions):
            text[f'{route}_{i}'] = prompt
            if route == 'quiz' and len(choices) == 3:
                text[f'{route}_{i}_retry'] = 'Try once more. ' + prompt
            text.update({f'{route}_{i}_{j}': choice for j, choice in enumerate(choices)})
    text.update(flight_prompt='Reach the three checkpoints straight ahead within 30 seconds.',
                flight_start='Start the timed route', flight_later='Come back later')
    labels = [f'msg_sz_{key}' for key in text]
    dat = write_dat([(tuple(ord(c) for c in line) + (0,), 0) for line in text.values()])
    tbl = write_tbl([*labels, f'msg_{BANK}_max'])
    files = {f'ik_message/dat/{lang}/script/{BANK}.{ext}': body for lang in ZA_LANGS
             for ext, body in (('dat', dat), ('tbl', tbl))}
    record = dict(stage=TJ_TRIALS if dragon_eligibility else TRIALS,
                  sv_identity=source.identity(), flight_start=flight_start(source),
                  files={name: {'sha256': sl.digest(body)} for name, body in files.items()})
    return record, files


def write_stage(root, source, check=False):
    record, files = stage_data(source, dragon_eligibility=root.name == TJ_TRIALS)
    if check or root.exists():
        if json.loads(sl.long(root / 'manifest.json').read_bytes()) != record or any(
                sl.digest(sl.long(root / 'romfs' / name).read_bytes()) != row['sha256']
                for name, row in record['files'].items()):
            raise ValueError(f'SZ stage differs: {root}')
        return
    pending = root.with_name(root.name + '.pending')
    pending.mkdir(parents=True)
    for name, body in files.items():
        path = sl.long(pending / 'romfs' / name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    (pending / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    pending.rename(root)


def trial_events(actors, start, *, dragon_eligibility=False):
    from W25_gym_tests import SET, branch, off, on
    from W25C_menu import HOST, key

    by_name = {a['name']: a for a in actors}
    menus, results, talk, race = {}, [], {}, []

    def dispatch(kind, params, conditions, *commands):
        return dict(kind=kind, params=params, branches=[branch(conditions, *commands)])

    def complete(flag):
        return SET(flag), say('pass')

    def define(label, prompt, options, npc, conditions, answers):
        menu = key('sz_' + label)
        base = 32000 + len(menus) * 10
        menus[menu] = dict(prompt=f'msg_sz_{prompt}', bank=BANK, speaker=npc, base=base, wide=True,
                           options=[f'msg_sz_{o}' for o in options])
        for pick, commands in enumerate(answers):
            if commands:
                results.append(dispatch(10, [HOST, str(base + pick)], conditions, *commands))
        return command(22, HOST, menu)

    def sequence(name, letter, route, questions):
        if name not in by_name:
            return
        npc = by_name[name]['ids']['npc']
        flag = sl.trial(letter)
        pending = [on(sl.ARRIVAL), off(flag)]
        advance = complete(flag)
        for i in reversed(range(len(questions))):
            _, choices, right = questions[i]
            label = f'{route}_{i}'
            options = [f'{label}_{j}' for j in range(len(choices))]
            retry = (say(f'{route}_fail'),)
            if route == 'quiz' and len(choices) == 3:
                retry = (define(label + '_retry', label + '_retry', options, npc, pending,
                                [advance if pick == right else retry for pick in range(len(choices))]),)
            advance = (define(label, label, options, npc, pending,
                              [advance if pick == right else retry for pick in range(len(choices))]),)
        talk[npc] = [branch(pending, *advance)]

    sequence('Crispin', 'A', 'sandwich', SANDWICH)
    sequence('Lacey', 'C', 'quiz', QUIZ)

    points = []
    if 'Amarys' in by_name:
        npc = by_name['Amarys']['ids']['npc']
        flag = sl.trial('B')
        pending = [on(sl.ARRIVAL), off(flag)]
        active = pending + [on(FLIGHT_ACTIVE)]
        reset = [SET(f, False) for f in (FLIGHT_ACTIVE, *FLIGHT_GATES)]
        # A short straight interim route from Violet's confirmed launch anchor, facing +Z.
        x, y, z = start
        points = [dict(name=f'pos_pld_sz_flight_{i}', xyz=[x, y, z + distance], rot=[0., 0., 0.],
                       width=14, height=12) for i, distance in enumerate((12, 24, 36), 1)]
        start_game = (command(61, *(f'{v:.6f}' for v in (*start, 0.))),
                      command(108, str(FLIGHT_SECONDS), FLIGHT_ACTIVE))
        begin = define('flight', 'flight_prompt', ('flight_start', 'flight_later'), npc,
                       pending + [on(GLIDE), off(FLIGHT_ACTIVE)], [(*reset, *start_game), ()])
        talk[npc] = [branch(active, command(109), *reset, say('flight_fail')),
                     branch(pending + [off(GLIDE)], say('flight_locked')),
                     branch(pending + [on(GLIDE), off(FLIGHT_ACTIVE)], begin)]
        for i, point in enumerate(points):
            conditions = active + ([on(FLIGHT_GATES[i - 1])] if i else [])
            actions = (SET(FLIGHT_GATES[i]),) if i < len(FLIGHT_GATES) else (
                command(109), *reset, *complete(flag))
            race.append(dispatch(5, [point['name']], conditions, *actions))
        race.extend([dispatch(71, None, active, *reset, say('flight_fail')),
                     dispatch(75, None, active, command(110), *reset, say('flight_fail'))])

    if 'Drayton' in by_name:
        npc = by_name['Drayton']['ids']['npc']
        flag = sl.trial('D')
        pending = [on(sl.ARRIVAL), off(flag)]
        wins = [on(by_name[name]['ids']['flag']) for name, *_ in CHALLENGERS]
        inactive = pending + [off(DRAGON_ACTIVE)]
        talk[npc] = [branch(pending + [on(DRAGON_ACTIVE), *wins], SET(DRAGON_ACTIVE, False), *complete(flag)),
                     branch(pending + [on(DRAGON_ACTIVE)], say('dragon_wait'))]
        if dragon_eligibility:
            talk[npc].append(branch(inactive + [off(DRAGON_ELIGIBLE)], say('dragon_refuse')))
            inactive.append(on(DRAGON_ELIGIBLE))
        talk[npc].append(branch(inactive, SET(DRAGON_ACTIVE), say('dragon_begin')))

    return dict(menus=menus, results=results, talk=talk, race=race, points=points,
                completion={sl.trial(c) for c in 'ABCD'}, flight_flags=[FLIGHT_ACTIVE, *FLIGHT_GATES],
                dragon_eligibility=dragon_eligibility)


def read_stage(root, actors, source):
    root = sl.long(root)
    record = json.loads((root / 'manifest.json').read_bytes())
    if (record['sv_identity'] != source.identity() or record['stage'] != root.name
            or root.name not in (TRIALS, TJ_TRIALS)):
        raise ValueError('SZ trials were generated for another SV source')
    text = {}
    for name, row in record['files'].items():
        text[name] = (root / 'romfs' / name).read_bytes()
        if sl.digest(text[name]) != row['sha256']:
            raise ValueError(f'SZ trial member changed: {name}')
    return dict(trial_events(actors, record['flight_start'], dragon_eligibility=root.name == TJ_TRIALS), text=text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('stage', 'check'))
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--packs', type=Path, required=True)
    parser.add_argument('--dragon-eligibility', action='store_true')
    args = parser.parse_args()
    check = args.action == 'check'
    sl.stage('penny', args.packs, check=check, root=args.root / PENNY)
    sl.stage('blueberry', args.packs, check=check, root=args.root / BLUEBERRY, trials=True)
    write_stage(args.root / (TJ_TRIALS if args.dragon_eligibility else TRIALS),
                fixture_or_selected(), check=check)


if __name__ == '__main__':
    main()
