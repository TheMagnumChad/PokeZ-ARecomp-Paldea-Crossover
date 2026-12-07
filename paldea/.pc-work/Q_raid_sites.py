"""Collect retained Tera raid source metadata and draft search areas for reduced sites."""

from hashlib import sha256
import json
import re

from G_species_asset_census import violet_owners
from O_catalogue import read_pinned
from O_closed_anchors import PRIVATE, write_private


SEARCH_AREAS = {
    'paldea': [f'South Province Area {n}' for n in ('One', 'Two', 'Three', 'Four', 'Five', 'Six')]
    + [f'{direction} Province Area {n}' for direction in ('East', 'West', 'North') for n in ('One', 'Two')],
    'kitakami': ['Apple Hills', 'Reveler’s Road', 'Mossfell Confluence', 'Kitakami Wilds'],
    'blueberry': ['Savanna Biome', 'Coastal Biome', 'Canyon Biome', 'Polar Biome'],
}


def build():
    w9 = read_pinned('w9/W9-boss-conversion-01.json', '1b13b482521c6ad1c7cdf5cb1b34021eb25316583dbb531c19075da5189d1de3')
    terrain = read_pinned('chatgpt/O/tile_catalogue_01.json',
                          '755d54744da00360d88aa2677ee408e9b30807c77f6c5b688d2910af1b8bcbf2')
    sources = {region: {} for region in SEARCH_AREAS}
    for path in sorted((PRIVATE / 'w9/violet/decoded').rglob('*raid_enemy_*_array.json')):
        match = re.fullmatch(r'(?:(su[12])_)?raid_enemy_0([1-6])_array\.json', path.name)
        if not match:
            continue
        key, tier = match.groups()
        region = {None: 'paldea', 'su1': 'kitakami', 'su2': 'blueberry'}[key]
        raw = path.read_bytes()
        values = json.loads(raw)['values']
        if tier in sources[region]:
            raise ValueError('Duplicate regional raid tier source')
        sources[region][tier] = {'records': len(values), 'non_null_bosses': sum(
            row['raidEnemyInfo']['bossPokePara']['devId'] != 'DEV_NULL' for row in values),
            'sha256': sha256(raw).hexdigest(), 'private_source': path.relative_to(PRIVATE).as_posix()}
    if w9['raid_sites'] != 12 or not all(len(r) == 6 for r in sources.values()):
        raise ValueError('Expected W9 plan count and the complete regional tier set')

    data = 'world/data/encount/setting/'
    settings = {f'{data}raid_gem_setting/{prefix}raid_gem_setting.{ext}'
                for prefix in ('', 'su1_', 'su2_') for ext in ('bin', 'bfbs')}
    settings.update(f'{data}raid_difficulty_lottery/raid_difficulty_lottery_array.{ext}' for ext in ('bin', 'bfbs'))
    owners = violet_owners(settings)
    if not all(len(owners.get(path, [])) == 1 for path in settings if 'raid_gem_setting' in path):
        raise ValueError('Exact original raid setting ownership changed')
    prefixes = ('world', 'su1_world', 'su2_world')
    point_scenes = {f'world/scene/parts/field/streaming_event/{prefix}_raid_point_/{prefix}_raid_point_{index}.trscn'
                    for prefix in prefixes for index in (0, 1)}
    point_owners = violet_owners(point_scenes)
    if set(point_owners) != point_scenes or not all(len(matches) == 1 for matches in point_owners.values()):
        raise ValueError('Exact original regional raid point scene ownership changed')
    draft = {region: [{'search_area': area, 'limit': 1, 'source_crystal_id': None, 'xyz': None, 'tile': None,
                       'site_allowed_stars': None, 'qualified': False} for area in areas]
             for region, areas in SEARCH_AREAS.items()}
    draft['paldea'][0]['first_terrain_search_candidate'] = '05_01' if any(
        row['tile'] == '05_01' and row['region'] == 'paldea' for row in terrain['terrain']) else None
    return {'verified_placed_crystals': [], 'regional_boss_tier_sources': sources, 'raid_setting_owners': owners,
            'raid_point_scene_owners': point_owners,
            'draft_search_areas': draft, 'active_site_budget': {'paldea': 12, 'kitakami': 4, 'blueberry': 4},
            'required_site_checks': ['original field placement identity', 'validated coordinate origin and terrain tile',
                                     'large open dry collision footprint and accessible route',
                                     'no overlap with travel, quest triggers, NPCs or settlements',
                                     'exact regional story and local star-tier policy']}


if __name__ == '__main__':
    result = build()
    print(json.dumps({'source_tables': sum(map(len, result['regional_boss_tier_sources'].values())),
                      'verified_crystal_sites': len(result['verified_placed_crystals']),
                      'draft_search_areas': sum(map(len, result['draft_search_areas'].values())),
                      'sha256': write_private('Q', 'raid_sites_02.json', result)}))
