"""Join closed TrainerData rosters to Battle plan families without selecting event targets."""

from collections import Counter
from hashlib import sha256
import json

from O_catalogue import read_pinned
from O_closed_anchors import PRIVATE


J = 'dfac190d6f49eb6418dd10393d6c66ddfcc7f975a878a56f708f85fd20f6f79f'
K = '1909de323ce938df93b63bca8d48177af93be8beadd210233fc51822cd31bb63'
W9 = 'e65ec5959af00b4dd5b6596d46341619f32ec3e5fa24c2f3394a2f0a3a2717c5'
GYM_NAMES = dict(zip(
    ('Cortondo', 'Artazon', 'Levincia', 'Cascarrafa', 'Medali', 'Montenevera', 'Alfornada', 'Glaseado'),
    ('Katy', 'Brassius', 'Iono', 'Kofu', 'Larry', 'Ryme', 'Tulip', 'Grusha'), strict=True))
STAR_NAMES = dict(zip(('Segin', 'Schedar', 'Navi', 'Ruchbah', 'Caph'),
                      ('Giacomo', 'Mela', 'Atticus', 'Ortega', 'Eri'), strict=True))
LEAGUE = {'jimen': 'Rika', 'hikou': 'Larry', 'hagane': 'Poppy', 'dragon': 'Hassel'}
RIVALS = {'rival': 'Nemona', 'pepper': 'Arven', 'botan': 'Penny'}
OUTPUT = PRIVATE / 'chatgpt/AA/boss_rosters.json'


def plan(row, kind, name, site, flags, rogue=None):
    members = []
    if len(row['team']) != 6:
        raise ValueError('The J projection lost one or more team slots')
    for slot, member in enumerate(row['team'], 1):
        if member is not None:
            candidate, notes = member['candidate'], member['unmapped_or_pending_source']
            if not {'devId', 'formId', 'item', 'level'} <= candidate.keys() or 'gemType' not in notes:
                raise ValueError('Expected explicit TrainerData member and Tera fields')
            members.append({'slot': slot, 'species_symbol': candidate['devId'], 'form': candidate['formId'],
                            'level': candidate['level'], 'item': candidate['item'], 'stored_tera_type': notes['gemType']})
    if not members:
        raise ValueError('A selected TrainerData row is empty')
    profile = row['source_only_root_fields']
    if not isinstance(profile['changeGem'], bool):
        raise ValueError('Expected recorded trainer Tera policy')
    return {
        'kind': kind, 'style': 'trainer_battle', 'key': f"{row['source']}:{row['ordinal']}:{row['id']}",
        'name': name, 'site': site, 'edition': row['source'], 'archetype': None,
        'ally_npc': None, 'ally_joins_from_phase': None,
        'phases': [{'id': row['id'], 'mode': row['battle_type'], 'team': members,
                    'za_trainer_projection': row}],
        'sidecar': {'source_Tera_enabled': profile['changeGem'], 'Tera_activation_and_target': None,
                    'clear_name_literals': flags, 'possible_starmobile_followup': rogue,
                    'source_event_receiver': None, 'native_begin_and_outcome': None},
        'native_admission_ready': False,
    }


def build():
    sources = read_pinned('chatgpt/J/trainer_projection.json', J)['groups']
    activities = read_pinned('chatgpt/K/gym_league_star_sources.json', K)['activities']
    bosses = read_pinned('w9/W9-boss-conversion-01.json', W9)['bosses']
    cards = {r['key']: r for r in bosses if r['kind'] == 'starmobile'}
    plans = []
    for activity in activities:
        kind = activity['kind']
        if kind not in ('gym', 'team_star', 'elite_four'):
            continue
        site = activity.get('name')
        for source, family in activity['trainers'].items():
            for record in family:
                row = sources[source][record['ordinal']]
                if row['id'] != record['id'] or row['ordinal'] != record['ordinal'] or row['source'] != source:
                    raise ValueError('Task J source/ordinal/ID does not match Task K')
                if kind == 'gym' and '_leader_' in row['id']:
                    plans.append(plan(row, kind, GYM_NAMES[site], site, activity['clear_name_literals']))
                if kind == 'team_star' and '_boss_' in row['id']:
                    native = cards['star_' + site.casefold()]
                    linked = {'plan_key': native['key'], 'phase_ids': [p['id'] for p in native['phases']],
                              'live_link': None}
                    plans.append(plan(row, kind, STAR_NAMES[site], site, activity['clear_name_literals'], linked))
                if kind == 'elite_four':
                    plans.append(plan(row, kind, LEAGUE[row['id'].split('_')[1]], 'Paldea League', []))
    for group in sources.values():
        for row in group:
            prefix = row['id'].split('_')[0]
            if prefix in RIVALS:
                plans.append(plan(row, 'story_rival', RIVALS[prefix], None, []))
            if prefix == 'chairperson':
                if row['source_only_root_fields']['trNameLabel'].casefold() != 'trname_omodaka':
                    raise ValueError('Chairperson row has a different presentation label')
                plans.append(plan(row, 'champion', 'Geeta', 'Paldea League candidate', []))

    ids = [p['key'] for p in plans]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate source and ordinal in roster plans')
    expected = {**GYM_NAMES, **STAR_NAMES}
    for site, name in expected.items():
        if not all(any(p['site'] == site and p['name'] == name and p['edition'] == source for p in plans)
                   for source in sources):
            raise ValueError(f'Missing candidate family at {site}')
    if {p['name'] for p in plans if p['kind'] == 'elite_four'} != set(LEAGUE.values()):
        raise ValueError('Incomplete Elite Four set')
    if not any(p['key'] == 'violet:359:chairperson_01' and len(p['phases'][0]['team']) == 6 for p in plans):
        raise ValueError('The stock League Champion authority changed')
    counts = {source: dict(Counter(p['kind'] for p in plans if p['edition'] == source)) for source in sources}
    return {'format': 'w9_battle_plan_envelope_trainer_phase', 'ready_to_mount': False,
            'authorities': {'J': J, 'K': K, 'W9': W9}, 'counts': counts, 'bosses': plans}


if __name__ == '__main__':
    import sys

    result = build()
    raw = (json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False) + '\n').encode()
    if sys.argv[1:] == ['--write']:
        if OUTPUT.resolve() != OUTPUT:
            raise ValueError('AA output redirected from its private directory')
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        try:
            with OUTPUT.open('xb') as stream:
                stream.write(raw)
        except FileExistsError:
            if OUTPUT.read_bytes() != raw:
                raise
    print(json.dumps({'sha256': sha256(raw).hexdigest(), 'counts': result['counts'],
                      'plans': len(result['bosses']),
                      'participants': sum(len(p['phases'][0]['team']) for p in result['bosses']),
                      'doubles': sum(p['phases'][0]['mode'] == '_2vs2' for p in result['bosses'])}))
