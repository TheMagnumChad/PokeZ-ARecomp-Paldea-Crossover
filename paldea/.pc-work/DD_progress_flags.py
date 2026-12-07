"""Registered system flags used by the SV progression gates."""

from pathlib import Path

from sv_source import PRIVATE

MEMBER = 'ik_event/bin/flag/system_flag.bin'
MOD = 'w7-sv-flags'
LAYER = f'mods/{MOD}/romfs/{MEMBER}'
STAGE = PRIVATE / 'chatgpt/DD/w7-sv-flags-02'

BADGES = tuple(f'FSYS_YMAP_SCENARIO_GYM_CLEAR_{kind}' for kind in
               ('DENKI', 'ESPER', 'GHOST', 'KOORI', 'KUSA', 'MIZU', 'MUSHI', 'NORMAL'))
TITANS = {kind: f'FEVT_NUSHI_{kind}_EVENT_END' for kind in
          ('IWA', 'HAGANE', 'HIKOU', 'JIMEN', 'DRAGON')}
STAR_BASES = {kind: f'CROSSOVER_SV_DAN_{kind}_CLEAR' for kind in
              ('AKU', 'DOKU', 'FAIRY', 'HONOO', 'KAKUTOU')}
CHAMPION = 'CROSSOVER_SV_CHAMPION_CLEAR'
AREA_ZERO_OPEN = 'CROSSOVER_SV_AREA_ZERO_OPEN'
STORY = {
    'treasure_hunt': 'CROSSOVER_TREASURE_HUNT_OPEN',
    'champion': CHAMPION,
    'area_zero_open': AREA_ZERO_OPEN,
    'area_zero_clear': 'FSYS_SCENARIO_LAST_EPISODE_CLEAR',
    'paldea_clear': 'FSYS_SCENARIO_GAME_CLEAR',
    'kitakami_clear': 'FSYS_SCENARIO_GAME_CLEAR_SU1',
    'terarium_clear': 'FSYS_SCENARIO_GAME_CLEAR_SU2',
}
RIDE = {kind.lower(): f'FSYS_RIDE_{kind}_ENABLE' for kind in
        ('DASH', 'SWIM', 'HIJUMP', 'GLIDE', 'CLIMB', 'FLIGHT')}
RAID_RELEASE = {2: 'FSYS_RAID_SCENARIO_00', **{
    tier: f'FSYS_RAID_DIFFICTLTY{tier}_RELEASE' for tier in range(3, 7)}}
RAID_SURVEY = {tier: f'FSYS_RAID_DIFFICTLTY{tier}_SURVEY' for tier in (4, 6)}
DLC_REGIONS = {'kitakami': 'FSYS_DLC1_POKEDEX_ADD', 'terarium': 'FSYS_DLC2_POKEDEX_ADD'}
MART_TERA_SHARDS = 'FEVT_TAKARA_CHANGE_TUTORIAL_CLEAR'

# These milestones have no equivalent durable boolean confirmed in the SV inventory.
MIRRORS = {flag: f'WEVT_DAN_{kind}_CLEAR' for kind, flag in STAR_BASES.items()} | {
    CHAMPION: 'Victory Road Champion battle completed',
    AREA_ZERO_OPEN: 'The Way Home descent enabled',
}


def mart_gates(items):
    return {'badge_count': BADGES, 'item_flags': sorted({row['flag'] for row in items if row['flag']})}


CV_GATES = {'raid_release': RAID_RELEASE, 'region_unlock': DLC_REGIONS,
            'point_traversal': {kind: RIDE[kind] for kind in ('swim', 'climb')}}
GROUPS = {'gym_badges': BADGES, 'titans': TITANS, 'team_star': STAR_BASES, 'story': STORY,
          'ride': RIDE, 'dlc_regions': DLC_REGIONS, 'raid_release': RAID_RELEASE, 'raid_survey': RAID_SURVEY,
          'mart_tera_shards': (MART_TERA_SHARDS,)}
REQUIRED = frozenset(flag for group in GROUPS.values()
                     for flag in (group.values() if isinstance(group, dict) else group))


def raid_tier(flags):
    if RAID_RELEASE[2] not in flags:
        return 0
    return max(tier for tier, flag in RAID_RELEASE.items() if flag in flags)


def registered(path, required=REQUIRED):
    from W7_sv_registration import rows

    path = Path(path).resolve(strict=True)
    if path.drive.casefold() != 'd:':
        raise ValueError('W7 flag table must be private on D:')
    body = path.read_bytes()
    names = rows(body)[1]
    if len(names) != len(set(names)) or set(required) - set(names):
        raise ValueError(f'W7 registration missing/duplicate flags: {sorted(set(required) - set(names))}')
    return body, frozenset(names)
