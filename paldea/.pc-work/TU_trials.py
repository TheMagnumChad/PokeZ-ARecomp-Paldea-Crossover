"""Compose the Blueberry trial upgrades on SZ and TJ's late event mount."""
import argparse
from functools import lru_cache
import json
from math import degrees
from pathlib import Path

import SL_encounters as sl
import SZ_trials as sz
from TU_source import (BLUEBERRY, STAGE, FIRE_ACTIVE, FLIGHT_ACTIVE, FLIGHT_HOST, FLIGHT_LIVE,
                       FLIGHT_HIT, FOODS, flight, fire_actors, fire_rules, ring_assets, Game)
from sv_source import fixture_or_selected

BANK = 'tu_blueberry'
VISUAL = 'world/ik_scene/system/field_system/tu_amarys_/tu_amarys'
RECIPES = (
    ('HARAPEENYO', 'YAKICHORISOO', 'MASUTAADO', 'CHIRISOOSU'),
    ('HARAPEENYO', 'TAMANEGISURAISU', 'MASUTAADO', 'CHIRISOOSU'),
    ('HARAPEENYO', 'YAKICHORISOO', 'CHIRISOOSU'),
    ('POTETOSARADA', 'MAYONEEZU'),
)
FOOD_FLAGS = {food: f'CROSSOVER_TU_FIRE_ITEM_{i:02}' for i, food in enumerate(FOODS)}


def claimed(index):
    return f'CROSSOVER_TU_FIRE_CLAIM_{index:02}'


def hit(index):
    return f'CROSSOVER_TU_FLIGHT_RING_{index:02}'


@lru_cache(maxsize=4)
def club(source):
    with Game('sv', source=source) as game:
        return fire_actors(game)


def names(items):
    return ', '.join(FOODS[item][1] for item in items)


def message_files(members):
    from W17_dex import ZA_LANGS
    from W17_msg import write_dat, write_tbl

    text = dict(
        intro='Collect trial ingredients from the League Club members, then bring a sandwich recipe back to me.',
        start='Start the trial', later='Come back later', stop='End the trial', trade='Accept',
        recipe='Choose one of these combinations. Ingredients only count if you collected them for this trial.',
        missing='You still need ingredients for that combination.',
        cool='That sandwich needs more heat. Collect more ingredients and try a different combination.',
        pass_fire='That sandwich has enough heat. You passed the Fire trial.',
        flight='Glide through rings for extra time and reach the goal. You start with 30 seconds.',
        start_flight='Start the flight course', pass_flight='You reached the goal in time. The Steel trial is complete.',
        flight_end='The flight attempt ended. Speak to me to try again.',
        collected='You already collected my trial ingredients.',
    )
    text.update({f'recipe_{i}': names(recipe) for i, recipe in enumerate(RECIPES)})
    for i, member in enumerate(members, 1):
        get = names(member['get'])
        text[f'got_{i}'] = f'Added to your trial ingredients: {get}.'
        text[f'trade_{i}'] = f'Trade {names(member["give"])} for {get}?' if member['give'] else f'Take {get}?'
    dat = write_dat([(tuple(map(ord, value)) + (0,), 0) for value in text.values()])
    tbl = write_tbl([*(f'msg_tu_{key}' for key in text), f'msg_{BANK}_max'])
    return {f'ik_message/dat/{lang}/script/{BANK}.{ext}': raw for lang in ZA_LANGS
            for ext, raw in (('dat', dat), ('tbl', tbl))}


def stage_data(source):
    import W4_scene_write as scene

    record, files = sz.stage_data(source, dragon_eligibility=True)
    with Game('sv', source=source) as game:
        course, visuals, models = flight(game)
        rules = fire_rules(game)
        files.update(ring_assets(game, models))
    members = club(source)
    files.update(message_files(members))
    visual_scene = dict(label='tu_amarys', objects=visuals, deps=models)
    body = scene.write(visual_scene)
    if scene.parse(body)['objects'] != visuals:
        raise ValueError('Amarys visuals did not round-trip')
    files.update({VISUAL + suffix: body for suffix in ('.trscn', '_0.trscn')})
    record.update(stage=STAGE, course=course, fire=rules, club=members, visual=VISUAL + '.trscn',
                  files={name: {'sha256': sl.digest(body)} for name, body in files.items()})
    return json.loads(json.dumps(record)), files


def write_stage(root, source, check=False):
    record, files = stage_data(source)
    root = sl.long(root)
    if check or root.exists():
        if json.loads((root / 'manifest.json').read_bytes()) != record:
            raise ValueError('TU stage receipt changed')
        for name, receipt in record['files'].items():
            if sl.digest((root / 'romfs' / name).read_bytes()) != receipt['sha256']:
                raise ValueError(f'TU resource changed: {name}')
        return
    pending = root.with_name(root.name + '.pending')
    pending.mkdir(parents=True)
    for name, body in files.items():
        p = pending / 'romfs' / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
    (pending / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    pending.rename(root)


def events(actors, record):
    from W25C_menu import HOST, key
    from W25_gym_tests import SET, branch, off, on

    tables = sz.trial_events(actors, record['flight_start'], dragon_eligibility=True)
    by_name = {a['name']: a['ids'] for a in actors}
    talk, menus, results = (tables[name] for name in ('talk', 'menus', 'results'))
    steel = by_name['Amarys']['npc']
    for row in talk[steel]:
        row['conds'].append(off(FLIGHT_HOST))

    next_base = 32800

    def menu(label, prompt, choices, npc, conditions, answers):
        nonlocal next_base
        name = key('tu_' + label)
        base = next_base
        next_base += 10
        spec = dict(prompt=f'msg_tu_{prompt}', bank=BANK, speaker=npc, base=base, wide=True,
                    options=[f'msg_tu_{choice}' for choice in choices])
        menus[name] = spec
        for index, answer in enumerate(answers):
            param = [HOST, str(base + index)]
            if answer and isinstance(answer[0], dict):
                answer = [branch(conditions, *answer)]
            elif answer:
                answer = [branch(conditions + cond, *commands) for cond, commands in answer]
            if answer:
                results.append(dict(kind=10, params=param, branches=answer))
        return sz.command(22, HOST, name)

    def notice(label):
        return sz.command(32, BANK, f'msg_tu_{label}', 'TRUE', 'chara_001_ob_n', '3')

    fire = by_name['Crispin']['npc']
    legacy_menus = {name for name in menus if menus[name]['prompt'].startswith('msg_sz_sandwich')}
    legacy_bases = {str(menus[name]['base'] + i) for name in legacy_menus
                    for i in range(len(menus[name]['options']))}
    for name in legacy_menus:
        del menus[name]
    results[:] = [row for row in results if row['params'][1] not in legacy_bases]
    fire_gate = sl.trial('A')
    pending = [on(sl.ARRIVAL), off(fire_gate)]
    active = pending + [on(FIRE_ACTIVE)]
    inactive = pending + [off(FIRE_ACTIVE)]
    members = record['club']
    claims = [claimed(i) for i in range(1, len(members) + 1)]
    wins = [by_name[m['name']]['flag'] for m in members if m['trainer']]
    clear = [SET(flag, False) for flag in (FIRE_ACTIVE, *claims, *FOOD_FLAGS.values(), *wins)]
    done = (SET(fire_gate), *clear, notice('pass_fire'))
    recipe_choices = []
    for recipe in RECIPES:
        enough = sum(record['fire']['heat'][food] for food in recipe) >= record['fire']['threshold']
        owned = [on(FOOD_FLAGS[food]) for food in recipe]
        outcome = done if enough else (*[SET(FOOD_FLAGS[food], False) for food in recipe], notice('cool'))
        recipe_choices.append([(owned, outcome), ([], (notice('missing'),))])
    intro = menu('fire_begin', 'intro', ('start', 'later'), fire, inactive, [(*clear, SET(FIRE_ACTIVE)), ()])
    recipes = menu('fire_recipe', 'recipe', (*[f'recipe_{i}' for i in range(len(RECIPES))], 'stop', 'later'),
                   fire, active, [*recipe_choices, tuple(clear), ()])
    talk[fire] = [branch(inactive, intro), branch(active, recipes)]
    for i, member in enumerate(members, 1):
        ids = by_name[member['name']]
        npc = ids['npc']
        available = active + [off(claimed(i))]
        give = [FOOD_FLAGS[name] for name in member['give']]
        award = (SET(claimed(i)), *[SET(flag, False) for flag in give],
                 *[SET(FOOD_FLAGS[name]) for name in member['get']], notice(f'got_{i}'))
        if member['trainer']:
            action = branch(available + [on(ids['flag'])], *award)
        else:
            tradable = [on(flag) for flag in give]
            trade = menu(f'trade_{i}', f'trade_{i}', ('trade', 'later'), npc, available + tradable, [award, ()])
            action = branch(available + tradable, trade)
        talk[npc] = [action]
        if give:
            talk[npc].append(branch(available, notice(f'trade_{i}')))
        talk[npc].append(branch(active + [on(claimed(i))], notice('collected')))

    gate = sl.trial('B')
    pending = [on(sl.ARRIVAL), off(gate), on(FLIGHT_HOST)]
    active = pending + [on(FLIGHT_ACTIVE)]
    course = record['course']
    ring_flags = [hit(i) for i, point in enumerate(course['points']) if point['size'] != 'goal']
    reset = [SET(flag, False) for flag in (FLIGHT_ACTIVE, *FLIGHT_HIT.values(), *ring_flags)]
    start = sz.command(61, *(f'{v:.6f}' for v in (*course['start'], degrees(course['yaw']))))
    begin = menu('flight', 'flight', ('start_flight', 'later'), steel,
                 pending + [on(sz.GLIDE), off(FLIGHT_ACTIVE)],
                 [(*reset, start, SET(FLIGHT_ACTIVE), sz.command(108, str(course['ceiling']), FLIGHT_ACTIVE)), ()])
    end = (sz.command(109), *reset, notice('flight_end'))
    talk[steel].extend([branch(active, *end), branch(pending + [off(sz.GLIDE)], sz.say('flight_locked')),
                        branch(pending + [on(sz.GLIDE), off(FLIGHT_ACTIVE)], begin)])

    def dispatch(kind, params, conditions, *commands):
        return dict(kind=kind, params=params, branches=[branch(conditions, *commands)])

    live = active + [on(FLIGHT_LIVE)]
    race = []
    for i, point in enumerate(course['points']):
        size = point['size']
        if size == 'goal':
            row = dispatch(5, [point['name']], live, sz.command(109), *reset, SET(gate), notice('pass_flight'))
        else:
            row = dispatch(5, [point['name']], live + [off(hit(i))],
                           SET(hit(i)), SET(FLIGHT_HIT[size]), SET(FLIGHT_HIT[size], False))
        race.append(row)
    race.extend(dispatch(72, [str(seconds)], active + [off(FLIGHT_LIVE)], *end)
                for seconds in range(1, course['ceiling']))
    race.extend([dispatch(71, None, active, *reset, notice('flight_end')),
                 dispatch(75, None, active, sz.command(110), *reset, notice('flight_end'))])
    tables['race'].extend(race)
    tables.update(tu_points=course['points'], tu_registry=FLIGHT_ACTIVE,
                  added_flags=[FIRE_ACTIVE, *claims, *FOOD_FLAGS.values(), FLIGHT_HOST, FLIGHT_LIVE,
                               FLIGHT_ACTIVE, *FLIGHT_HIT.values(), *ring_flags],
                  visual=record['visual'])
    return tables


def read_stage(root, actors, source):
    root = sl.long(root)
    record = json.loads((root / 'manifest.json').read_bytes())
    if record['sv_identity'] != source.identity() or record['stage'] != STAGE:
        raise ValueError('TU stage is from a different SV donor')
    files = {}
    for name, receipt in record['files'].items():
        body = (root / 'romfs' / name).read_bytes()
        if sl.digest(body) != receipt['sha256']:
            raise ValueError(f'TU resource changed: {name}')
        files[name] = body
    text = {name: raw for name, raw in files.items() if name.startswith('ik_message/')}
    assets = {name: raw for name, raw in files.items() if name not in text}
    return dict(events(actors, record), text=text, visuals=assets)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('stage', 'check'))
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--packs', type=Path, required=True)
    args = parser.parse_args()
    check = args.action == 'check'
    sl.stage('penny', args.packs, check=check, root=args.root / sz.PENNY)
    sl.stage('blueberry', args.packs, check=check, root=args.root / BLUEBERRY, trials=True, tu=True)
    write_stage(args.root / STAGE, fixture_or_selected(), check)


if __name__ == '__main__':
    main()
