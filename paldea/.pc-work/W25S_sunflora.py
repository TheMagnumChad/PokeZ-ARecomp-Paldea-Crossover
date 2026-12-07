"""Static Artazon wild-placement and quest-state fixture for the st02 field."""
import random

from W9_archive import Game
from W9_flat import Schema
from W25b_positions import SCENES, _objects
from sv_source import fixture_or_selected


def placements(game, seed):
    path = 'world/data/gym/gym_kusa_poke/gym_kusa_poke_array'
    schema = Schema(game.read_required(path + '.bfbs'))
    rows = schema.decode(game.read_required(path + '.bin'))['values']
    coords = {name: pose[2] for name, pose, depth, _ in _objects(game, SCENES['kusa_pokes'])
              if depth == 0 and name and name.startswith('pk_') and pose}
    battle = sorted(r['objectName'] for r in rows if r['isBattle'])
    plain = sorted(r['objectName'] for r in rows if not r['isBattle'])
    if len(battle) != 5 or len(plain) != 25 or set(battle + plain) != coords.keys():
        raise ValueError('Violet hiding-spot table and scene disagree')
    # Deterministic candidate selection for QA. Save the selection for the quest lifetime.
    return {name: coords[name] for name in battle + random.Random(seed).sample(plain, 5)}


def wild_rows(name, xyz, encounter_id, zone_id):
    """Stock field spawner and transform rows for a Sunflora encounter-table entry."""
    from W5R_build import FORCE
    obj = 'hg_kusa_' + name
    return {
        'spawner': {
            'id': 'id_' + obj, 'activationCondition': FORCE,
            'appearanceSpawnerObjectInfoList': [{
                'objectName': obj, 'createScenePath': f'p1_wrlv_wild_{zone_id}_pokemon_object',
                'zoneInfo': {'zoneId': zone_id}, 'appearanceInfo': {'minCount': 1, 'maxCount': 1}}],
            'coolTimeInfo': {'condition': 2, 'time': 180.0},
            'encountDataInfoList': [{
                'encountDataId': encounter_id, 'weight': 100, 'maxCount': 1,
                'activationCondition': FORCE, 'appearedTimeCondition': 0,
                'repopProbability': {'afterCaptured': 0, 'afterDefeated': 0}}]},
        'transform': {'Name': obj, 'Position': dict(zip('XYZ', xyz)),
                      'Rotation': dict.fromkeys('XYZ', 0.0), 'AttachTransformEnable': False}}


def find(active, found, name):
    if name not in active:
        raise ValueError('Inactive hiding spot')
    if name not in found:
        found.append(name)  # Persistent discovery order also defines the escort roster.
    return len(found)


def check():
    with Game('sv', source=fixture_or_selected()) as game:
        active = placements(game, 4)
    rows = [wild_rows(name, xyz, 'hg_sunflora', 'hgs1') for name, xyz in active.items()]
    if len(rows) != 10:
        raise ValueError('Expected ten wild spawners')
    found = []
    first = next(iter(active))
    if find(active, found, first) != 1 or find(active, found, first) != 1:
        raise ValueError('First find or duplicate counter failed')
    print(f'Static fixture: {first} at {active[first]}, found {len(found)}/{len(active)}')


if __name__ == '__main__':
    check()

