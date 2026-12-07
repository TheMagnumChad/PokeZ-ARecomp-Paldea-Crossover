"""Read the selected edition's DLC event teams, release table and field placements."""

from math import isfinite
from struct import iter_unpack, unpack_from

import BJ_fixed_gifts as bj
import W9_boss_build as boss
from BZ_transitions import inspect_scene
from CV_raid_data import grounded
from W4_scene_write import parse
from W9_archive import Game
from W9_flat import Schema
from sv_source import compass


MAPS = {'kitakami': 'p1_dk1v', 'terarium': 'p1_db2v', 'paldea': 'p1_wrlv',
        'a_w23_field': 'p1_az0b'}
PERSONAL = 'avalon/data/personal_array.bin'
ENTRY = ('world/scene/parts/field/main/field_2/field_main/resident_event/'
         'resident_map_change_/resident_map_change')


def learnsets(body):
    table = bj.root(body)
    output = {}
    for address in table.vector(0, 8192, required=True):
        row = table.reader.table(address)
        species = unpack_from('<HH', body, row.field(0, 24, required=True))
        start = row.pointer(27)
        if start is not None:
            count = row.reader.unpack('I', start)
            output[species] = list(iter_unpack('<HH', body[start + 4:start + 4 + 4 * count]))
    return output


def loadout(poke, personal, active):
    dev, form, level = (poke[k] for k in ('devId', 'formId', 'level'))
    if poke['wazaType'] == 1:
        moves = [poke[f'waza{i}']['wazaId'] for i in range(1, 5)]
        moves = [i for i in moves if i]
    elif poke['wazaType'] == 0:
        moves = []
        for move, at in personal[dev, form]:
            if 0 < at <= level and move and move not in moves:
                moves.append(move)
        moves = moves[-4:]
    else:
        raise ValueError(f'Unexpected event move selector: {poke["wazaType"]}')
    usable = [move for move in moves if move in active]
    if not usable:
        raise ValueError(f'No moves-03b attacks for {dev}/{form} at level {level}: {moves}')
    return moves, usable


def catalogue(profile, active):
    source = boss.SOURCE
    variant = {'scarlet': 0, 'violet': 1}[source.edition]
    layer = compass(source) if profile == 'compass' else None
    with Game('sv', source=source) as game:
        def read(path):
            body = layer.read(path) if layer else None
            return body if body is not None else game.read_required(path)

        def table(path):
            schema = Schema(read(path.removesuffix('.bin') + '.bfbs'))
            return schema.decode(read(path), enum_names=False)['values']

        events = {r['label']: r['pokeData'] for r in table(bj.TABLE['battle'])}
        releases = {r['ReleasePokeId']: r for r in table(bj.TABLE['release'])}
        personal = learnsets(read(PERSONAL))
        bosses = []

        def phase(label, *, form=None):
            p = dict(events[label])
            if form is not None:
                p['formId'] = form
            moves, usable = loadout(p, personal, active)
            return {'label': label, 'sv_dev': p['devId'], 'form': p['formId'], 'level': p['level'],
                    'moves': usable, 'sv_moves': moves, 'gem': p['gemType'], 'sex': p['sex'],
                    'parameters': p}

        def anchor(scenario, part, category, region, dev):
            stem = f'world/scene/parts/event/event_scenario/{category}_scenario/{scenario}_/{scenario}'
            path = f'{stem}_{part}_{variant}.trsog'
            world = {'kitakami': 'field_1', 'paldea': 'field_0'}.get(region)
            parent = (f'world/scene/parts/field/outside/{world}/field_outside/event_scenario_/event_scenario'
                      if world else f'world/scene/parts/field/room/{region}/{region}_scenario_/{region}_scenario')
            for parent_path, child in [(f'{parent}_{variant}.trscn', stem + '.trscn'),
                                       (f'{stem}_{variant}.trscn', f'{stem}_{part}.trsog')]:
                if child not in inspect_scene(parent_path, parse(read(parent_path)))[0]:
                    raise ValueError(f'SV scene does not link {child}: {parent_path}')
            matches = []
            for obj in parse(read(path))['objects']:
                models = [bj.root(c['payload']).scalar(0, 'H') for c in obj['children']
                          if c['type'] == 'ti_PokemonModelComponent']
                if obj['type'] == 'trinity_ObjectTemplate' and models == [dev]:
                    point = bj.root(obj['payload'])
                    name = bj.text_at(point, 0)
                    pose = bj.template_component(point, 'trinity_SceneObject', name).child(1, required=True)
                    matches.append((name, bj.coordinates(pose, 2)))
            (name, xyz), = matches
            return site(path, name, xyz, region)

        def add(key, labels, scenario, part, category, region, *, strong=False, release=None):
            phases = [phase(label) for label in labels]
            placed = anchor(scenario, part, category, region, phases[0]['sv_dev'])
            item = {'key': key, 'site': placed, 'phases': phases}
            if strong:
                item['strong'] = [phase(label + '_strong') for label in labels]
            if release:
                item['release'] = release
            bosses.append(item)
            return item

        for design in boss.KITAKAMI:
            mask = design.get('tera', False)
            item = add(design['key'], design['labels'], 'sdc01_0460' if mask else 'sdc01_0400',
                       'main', 'main', 'kitakami', strong=True)
            item.update(giant=design['giant'], masks=mask)
            if not mask:
                dev = item['phases'][0]['sv_dev']
                get_label, = [k for k, p in events.items() if k.startswith('SDC01_get_') and p['devId'] == dev]
                item['sv_poststory_encounter'] = phase(get_label)
        add('bloodmoon', ['S1_SIDE02_himeguma3B'], 's1_side02_0050', 'main', 'sub', 'kitakami')
        turtle = add('terapagos', ['SDC02_0310_kodaikame', 'SDC02_0330_kodaikame'],
                     'sdc02_0320', 'always', 'main', 'a_w23_d11')
        # SV's first battle row starts after Tera Shift. The introductory Normal phase
        # uses that row's level and the player's Normal-form learnset.
        turtle['phases'].insert(0, phase(turtle['phases'][0]['label'], form=0))
        path = f'{ENTRY}_{variant}.trscn'
        entry, = [r for r in inspect_scene(path, parse(read(path)))[3] if r['name'] == 'su2_biodome_enter']
        turtle['interaction'] = site(path, entry['name'], entry['xyz'], 'terarium')
        for stem, suffix in [('0010', ('Aentei', 'Bterakion')), ('0020', ('Araikou', 'Bkobaruon'))]:
            label = 'SDC02_sub_' + suffix[variant]
            add(label.lower(), [label], 's2_side02_' + stem, 'pre_start', 'sub', 'a_w23_field')
        for label, p in sorted(events.items()):
            if label.startswith('su2_legend_'):
                release = releases[p['devId']]
                add(label.lower(), [label], f's2_sub_{release["EventId"]:03}', 'pre_start',
                    'sub', 'paldea', release=release)
        if {r['release']['ReleasePokeId'] for r in bosses if 'release' in r} != releases.keys():
            raise ValueError('SV release table and legendary encounters differ')
        return bosses, layer.identity() if layer else None


def site(path, name, xyz, region):
    if not all(map(isfinite, xyz)):
        raise ValueError(f'Invalid SV position: {path}')
    placed = list(xyz)
    if region in ('kitakami', 'terarium', 'paldea'):
        size = 5000 if region == 'paldea' else 2000
        if not (0 <= xyz[0] < size and -size < xyz[2] <= 0):
            raise ValueError(f'Point outside {region}: {name}')
        placed = list(grounded(region, xyz))
    return dict(region=region, area=MAPS.get(region), source=path, actor=name, sv_xyz=list(xyz), xyz=placed)
