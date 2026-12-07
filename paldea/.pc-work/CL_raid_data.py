"""Authored crystal sites, progression, and reward mapping for CL."""

from math import dist, isfinite


AREAS = {'paldea': 'p1_wrld', 'kitakami': 'p1_dk1b', 'terarium': 'p1_db2b'}
ANCHORS = {
    'paldea': (2544.064, 71.717, -970.433),
    'kitakami': (1052.58, 113.405, -426.87),
    'terarium': (1136.61, 175.769, -909.77),
}
# Offsets are authored from the existing travel anchors, in each world's own frame.
SITE_OFFSETS = {
    'paldea': [('cl_meadow', (0, 0, -5.5)), ('cl_ridge', (-21, 0, 16))],
    'kitakami': [('cl_mossui', (6, 0, 4))],
    'terarium': [('cl_plaza', (-6, 0, 4))],
}
TIER_CURVE = (
    (1, 0, 18, 28, None), (2, 2, 24, 36, None), (3, 4, 32, 48, 45),
    (4, 6, 40, 58, 55), (5, 8, 48, 72, 60), (6, 8, 56, 86, 65),
)


def place_sites(ground):
    sites = []
    for region, points in SITE_OFFSETS.items():
        for site_id, offset in points:
            x, y, z = (base + delta for base, delta in zip(ANCHORS[region], offset, strict=True))
            xyz = tuple(ground(AREAS[region], x, y, z))
            if len(xyz) != 3 or not all(isfinite(value) for value in xyz):
                raise ValueError(f'Invalid ground sample for {site_id}')
            sites.append({'id': site_id, 'region': region, 'area': AREAS[region],
                          'offset': offset, 'xyz': xyz})
    return sites


def nearest(sites, region, origin):
    return min((site for site in sites if site['region'] == region),
               key=lambda site: (dist((site['xyz'][0], site['xyz'][2]), (origin[0], origin[2])), site['id']))


def encounter_pool(w19, symbols):
    reward = w19['4']
    item_id = reward['za_item']
    if reward['sv_item'] != 4 or reward['state'] != 'stock_identity' or item_id not in symbols:
        raise ValueError('Fixture expects the mapped stock reward in the active Z-A item table')
    return [{'stars': stars, 'badges': badges, 'requires_clear': stars == 6, 'dev': 445, 'form': 0,
             'moves': (44, 91, 239, 337), 'level': level, 'tera_type': 'Hagane', 'hp_strengthen': hp,
             'shield_at_percent': shield, 'rewards': [{'sv_item': 4, 'za_item': item_id,
                                                        'symbol': symbols[item_id], 'amount': stars}]}
            for stars, badges, level, hp, shield in TIER_CURVE]


def eligible(pool, badges, story_clear):
    if type(badges) is not int or not 0 <= badges <= 8 or type(story_clear) is not bool:
        raise ValueError('Expected a badge count from 0 to 8 and a story-clear flag')
    return [row for row in pool if badges >= row['badges'] and (story_clear or not row['requires_clear'])]


def self_test():
    sites = place_sites(lambda area, x, y, z: (x, y + 1, z))
    assert len({site['id'] for site in sites}) == 4
    assert {site['area'] for site in sites} == set(AREAS.values())
    assert nearest(sites, 'paldea', ANCHORS['paldea'])['id'] == 'cl_meadow'
    assert sites[0]['xyz'] == (2544.064, 72.717, -975.933)
    pool = encounter_pool({'4': {'sv_item': 4, 'za_item': 4, 'state': 'stock_identity'}}, {4: 'ITEM_TEST'})
    assert [row['stars'] for row in eligible(pool, 0, False)] == [1]
    assert [row['stars'] for row in eligible(pool, 4, False)] == [1, 2, 3]
    assert [row['stars'] for row in eligible(pool, 8, False)] == [1, 2, 3, 4, 5]
    assert [row['stars'] for row in eligible(pool, 8, True)] == [1, 2, 3, 4, 5, 6]
    assert pool[-1]['rewards'] == [{'sv_item': 4, 'za_item': 4, 'symbol': 'ITEM_TEST', 'amount': 6}]


if __name__ == '__main__':
    self_test()
    print('CL authored site, reward, and progression fixtures OK')
