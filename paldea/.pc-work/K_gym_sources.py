"""Private gym, League and Team Star key crosswalk using closed source inventories."""

import json
import re

from O_closed_anchors import PRIVATE, write_private


GYMS = (
    ('Cortondo', 'mushi'), ('Artazon', 'kusa'), ('Levincia', 'denki'), ('Cascarrafa', 'mizu'),
    ('Medali', 'normal'), ('Montenevera', 'ghost'), ('Alfornada', 'esper'), ('Glaseado', 'koori'),
)
BASES = (
    ('Segin', 'aku', 'AKU'), ('Schedar', 'hono', 'HONOO'), ('Navi', 'doku', 'DOKU'),
    ('Ruchbah', 'fairy', 'FAIRY'), ('Caph', 'kakutou', 'KAKUTOU'),
)


def build():
    flags = set(json.loads((PRIVATE / 'claude2/W7-violet-flag-inventory-01.json').read_bytes())['names'])
    sources = json.loads((PRIVATE / 'chatgpt/J/trainer_projection.json').read_bytes())['groups']
    areas = json.loads((PRIVATE / 'claude2/W4-violet-area-inventory-01.json').read_bytes())['groups']
    packs = {row[0] for group in areas.values() for row in group}

    def families(regex):
        return {title: [
            {k: row[k] for k in ('id', 'ordinal', 'battle_type', 'double')}
            | {'changeGem_source': row['source_only_root_fields'].get('changeGem'),
               'gemType_source': [member['unmapped_or_pending_source'].get('gemType')
                                  for member in row['team'] if member]}
            for row in rows if re.match(regex, row['id'], re.I)]
            for title, rows in sources.items()}

    def flags_for(*names):
        if not set(names) <= flags:
            raise ValueError('A pinned clear-name literal is absent.')
        return list(names)

    entries = [
        {'kind': 'gym', 'name': name, 'trainers': families(fr'^gym_{suffix}_'),
         'clear_name_literals': flags_for(f'WEVT_GYM_{suffix.upper()}_CLEAR',
                                          f'FSYS_YMAP_SCENARIO_GYM_CLEAR_{suffix.upper()}')}
        for name, suffix in GYMS
    ] + [
        {'kind': 'team_star', 'name': name, 'trainers': families(fr'^dan_{suffix}_'),
         'clear_name_literals': flags_for(f'WEVT_DAN_{flag}_CLEAR')}
        for name, suffix, flag in BASES
    ]
    entries.extend({'kind': name, 'trainers': families(pattern), 'clear_name_literals': []}
                   for name, pattern in (
                       ('elite_four', r'^e4_'), ('champion', r'^(champ|champion|ocean)_'),
                       ('academy_ace_candidates', r'^(school|tournament|gakko|clavel)_'),
                       ('blueberry_candidates', r'^su2_')))
    for entry in entries:
        entry.update(verified_trigger=None, verified_reward=None, verified_event_scene=None)
    return {'activities': entries,
            'resource_candidates': sorted(p for p in packs if re.search(
                r'event_scenario|gym|stardust|battle_court|dan_car|champion|academy', p, re.I)),
            'classification': 'named source family only; no live event attribution'}


if __name__ == '__main__':
    result = build()
    assert sum(r['kind'] == 'gym' for r in result['activities']) == 8
    assert sum(r['kind'] == 'team_star' for r in result['activities']) == 5
    print(json.dumps({'activities': len(result['activities']),
                      'resource_candidates': len(result['resource_candidates']),
                      'sha256': write_private('K', 'gym_league_star_sources.json', result)}))
