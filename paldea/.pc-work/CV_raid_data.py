"""Read the player's layered SV raid data and plan a repeatable daily rotation."""

from collections import Counter
from datetime import date
from hashlib import sha256
from math import dist
from random import Random

from CL_raid_data import ANCHORS, AREAS
from DD_progress_flags import CV_GATES, DLC_REGIONS, RIDE, raid_tier
from V_raid_properties import SCENES, decode_properties
from W4_scene_points import points, tile_of
from W9_flat import Schema
from sv_source import compass, fixture_or_selected, read_layered

REGIONS = dict(zip(AREAS, ('', 'su1_', 'su2_'), strict=True))
RAID = 'world/data/raid'
SETTING = 'world/data/encount/setting'


def raid_table(name):
    return f'{RAID}/{name}/{name}_array'


ENEMIES = {(region, tier): raid_table(f'{prefix}raid_enemy_{tier:02d}')
           for region, prefix in REGIONS.items() for tier in range(1, 7)}
REWARDS = {kind: raid_table(f'raid_{kind}_reward_item') for kind in ('fixed', 'lottery')}
TRAINERS = {tier: raid_table(f'raid_trainer_{tier:02d}') for tier in range(1, 7)}
GEMS = {region: f'{SETTING}/raid_gem_setting/{prefix}raid_gem_setting'
        for region, prefix in REGIONS.items()}
DIFFICULTY = f'{SETTING}/raid_difficulty_lottery/raid_difficulty_lottery_array'


def grounded(region, xyz, lift=0):
    from W4D_dlc_world import tile_at
    from W4_streamed_world import ground_point

    x, y, z = xyz
    tile = tile_of(x, z) if region == 'paldea' else tile_at(AREAS[region], x, z)
    if tile is None:
        raise ValueError('Raid point lies outside the W4 world')
    return ground_point(x, z, source_y=y, lift=lift, models=False, tile=tile)


def read_sites(members):
    sites = []
    for region, prefix in REGIONS.items():
        variants = []
        for path, (count, _) in SCENES.items():
            if f'/{prefix}world_raid_point_/' not in path:
                continue
            body = members[path][1]
            checks = decode_properties(body, count)
            rows = {row['name']: row for row in points(body)}
            if len(rows) != count or rows.keys() != checks.keys():
                raise ValueError(f'Incomplete {region} point scene')
            variants.append((rows, checks))
        (rows, checks), alternate = variants
        if (rows, checks) != alternate:
            raise ValueError(f'{region} raid scenes disagree')
        for row in sorted(rows.values(), key=lambda row: row['name']):
            name, xyz = row['name'], row['xyz']
            tags = [tag for tag in row['props'] if len(tag) == 8 and tag.replace('_', '').isdigit()]
            tag, = tags
            try:
                placed = grounded(region, xyz)
                issue = None
            except ValueError as exc:
                placed, issue = None, str(exc)
            sites.append({'id': f'{region}:{name}', 'region': region, 'area': AREAS[region],
                          'source_xyz': xyz, 'xyz': placed, 'ground_issue': issue,
                          'group': tag.split('_')[0], 'tag': tag, **checks[name]})
    return sites


def reward_rows(value, schema, items):
    item_ids = {name: number for number, name in
                next(e['values'] for e in schema.enums if e['name'] == 'ItemID').items()}
    output = {}
    for row in value['values']:
        table = row['table_name']
        if table in output:
            raise ValueError(f'Duplicate raid reward table {table}')
        output[table] = []
        for key, reward in row.items():
            if not key.startswith('reward_item_') or not reward['num']:
                continue
            sv_item = item_ids[reward['itemID']]
            result = {'category': reward['category'], 'amount': reward['num'], 'sv_item': sv_item,
                      'subject': reward.get('subject_type', 'ALL'), 'rate': reward.get('rate'),
                      'rare': reward.get('rare_item_flag', False)}
            if reward['category'] == 'ITEM':
                result.update(items.get(sv_item, {'item_status': 'crosswalk_missing'}))
            output[table].append(result)
    return output


def read_source(profile, items, ctx, active_moves, *, typed_trainer_qa=False):
    source = fixture_or_selected()
    layer = compass(source, allow_partial=True) if profile == 'compass' else None
    stems = [*ENEMIES.values(), *REWARDS.values(), *TRAINERS.values(), *GEMS.values(), DIFFICULTY]
    members = read_layered([*SCENES, *(p + ext for p in stems for ext in ('.bin', '.bfbs'))], layer)
    from W9_boss_build import RAID_ROM_VER

    def decoded(path, *, optional=False):
        body, schema = (members[path + ext][1] for ext in ('.bin', '.bfbs'))
        if optional and body is None and schema is None:
            return None, None
        if body is None or schema is None:
            raise ValueError(f'Missing paired SV raid member {path}')
        reflection = Schema(schema)
        return reflection.decode(body), reflection

    rewards = {kind: reward_rows(*decoded(path), items) for kind, path in REWARDS.items()}
    gem_types = None
    encounters = {}
    for (region, tier), path in ENEMIES.items():
        values, schema = decoded(path)
        if gem_types is None:
            gem_types = next(e['values'] for e in schema.enums
                             if {'RANDOM', 'HAGANE'} <= set(e['values'].values()))
        for wrap in values['values']:
            row = wrap['raidEnemyInfo']
            boss, desc = row['bossPokePara'], row['bossDesc']
            if boss['devId'] == 'DEV_NULL' or row['romVer'] not in RAID_ROM_VER[source.edition] or not row['rate']:
                continue
            if row['deliveryGroupID']:
                continue
            key = f'{region}:{tier}:{row["no"]}'
            if key in encounters:
                raise ValueError(f'Duplicate raid encounter {key}')
            species = ctx.species(boss['devId'], boss['formId'])
            moves = [ctx.waza[boss[f'waza{i}']['wazaId']] for i in range(1, 5)
                     if boss[f'waza{i}']['wazaId'] != 'WAZA_NULL']
            missing = sorted(set(moves) - active_moves)
            fixed, lottery = (row['dropTableFix'], row['dropTableRandom'])
            if fixed not in rewards['fixed'] or lottery not in rewards['lottery']:
                raise ValueError(f'Unresolved raid reward tables for {key}')
            encounters[key] = {'region': region, 'stars': tier, 'edition': row['romVer'], 'weight': row['rate'],
                               'source_no': row['no'], 'difficulty': row['difficulty'], 'capture_level': row['captureLv'],
                               'capture_rate': row['captureRate'], 'level': boss['level'], 'tera_type': boss['gemType'],
                               'moves': moves, 'missing_moves': missing, 'desc': desc, 'species': species,
                               'hp_strengthen': max(60, min(400, desc['hpCoef'] // 10)),
                               'rewards': {'fixed': fixed, 'lottery': lottery}}

    trainers = {tier: value['values'] for tier, path in TRAINERS.items()
                if (value := decoded(path, optional=True)[0]) is not None}
    typed = False
    if typed_trainer_qa:
        if layer is None or source.game or source.edition != 'violet':
            raise ValueError('The private trainer schema oracle is for the retained Violet Compass fixture')
        from W13_compass_delta import open_oracle

        oracle, _, _ = open_oracle()
        with oracle:
            for tier in (4, 5):
                path = 'romfs/' + TRAINERS[tier]
                value = Schema(oracle.read(path + '.bfbs')).decode(oracle.read(path + '.bin'))
                for row in value['values']:
                    if set(row) != {'raidTrainerInfo', 'npcPresetIndex', 'nameTextLabel'}:
                        raise ValueError(f'Unexpected Compass raid trainer schema for tier {tier}')
                trainers[tier] = value['values']
        typed = True
    difficulty = [[(item['difficulty'], item['rate']) for item in row.values() if item['rate']]
                  for row in decoded(DIFFICULTY)[0]['values']]
    return {'edition': source.edition, 'fixture': source.game is None, 'compass': layer.identity() if layer else None,
            'inputs': {name: sha256(body).hexdigest() for name, (_, body, _) in members.items() if body is not None},
            'sites': read_sites(members), 'encounters': encounters, 'rewards': rewards, 'trainers': trainers,
            'typed_compass_trainers_qa': typed, 'gem_types': gem_types, 'difficulty': difficulty,
            'gate_map': CV_GATES,
            'gem_settings': {region: decoded(path)[0]['gem'] for region, path in GEMS.items()}}


def daily_rotation(data, day, seed, flags):
    """Stable for one local day, profile and set of released SV progression flags."""
    day = date.fromisoformat(day).isoformat()
    tier_limit = raid_tier(flags)
    if tier_limit == 0:
        return []
    stage = tier_limit - 2
    unlocked = {'paldea', *(region for region, flag in DLC_REGIONS.items() if flag in flags)}
    swim, climb = (RIDE[kind] in flags for kind in ('swim', 'climb'))
    identity = (day, seed, data['edition'], bool(data['compass']))
    rng = Random(repr(identity))
    pool = {}
    for key, row in data['encounters'].items():
        pool.setdefault((row['region'], row['stars']), []).append((key, row['weight']))
    from W9_tera_stage import TYPES

    active = []
    for region in REGIONS:
        if region not in unlocked:
            continue
        elig = [s for s in data['sites'] if s['region'] == region and s['xyz'] is not None
                and (swim or not s['swim_check']) and (climb or not s['climb_check'])]
        rng.shuffle(elig)
        settings = data['gem_settings'][region]
        groups = Counter()
        limit = min(settings['gem_max'], settings['max_num_unexplored'])
        for s in elig:
            if groups.total() >= limit:
                break
            if groups[s['group']] >= settings['max_num_an_area_unexplored']:
                continue
            tiers = [(tier, weight) for tier, weight in data['difficulty'][stage]
                     if tier <= tier_limit and (region, tier) in pool]
            if tier_limit == 6 and not groups and (region, 6) in pool:
                tiers = [(6, 1)]
            if not tiers:
                break
            values, weights = zip(*tiers, strict=True)
            tier = rng.choices(values, weights)[0]
            values, weights = zip(*pool[region, tier], strict=True)
            key = rng.choices(values, weights)[0]
            gem = data['encounters'][key]['tera_type']
            active.append({'site': s['id'], 'encounter': key,
                           'tera_type': gem if gem not in ('DEFAULT', 'RANDOM') else rng.choice(TYPES)})
            groups[s['group']] += 1
    return active


def poco_site(data):
    anchor = ANCHORS['paldea']
    return min((s for s in data['sites'] if s['region'] == 'paldea' and s['xyz'] is not None
                and not s['swim_check'] and not s['climb_check']),
               key=lambda s: (dist(s['xyz'][::2], anchor[::2]), s['id']))
