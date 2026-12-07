"""Record retained Starmobile battle IDs and candidate real-time moves."""

from hashlib import sha256
import json
import re

from G_species_asset_census import violet_owners
from O_closed_anchors import write_private
from W9_boss_build import ROOT, STARMOBILES, SV, SV_DAN, SV_PACKS, SV_TR, T, Schema, enum_numbers


# The original effects describe port intent. Only the source ID and boss row are checked here.
TORQUES = {
    'Dark': (897, 'Wicked Torque', 'sleep', 44, 'Bite'),
    'Fire': (896, 'Blazing Torque', 'burn', 7, 'Fire Punch'),
    'Poison': (898, 'Noxious Torque', 'poison', 398, 'Poison Jab'),
    'Fairy': (900, 'Magical Torque', 'confusion', 583, 'Play Rough'),
    'Fighting': (899, 'Combat Torque', 'paralysis', 280, 'Brick Break'),
}

CONTACT_TYPES = {'Dark': 16, 'Fire': 9, 'Poison': 3, 'Fairy': 17, 'Fighting': 1}


def build():
    source = SV / SV_DAN / 'd699ec03833ded07.json'
    raw = source.read_bytes()
    cars = [item['danBossCarBattleStruct'] for item in json.loads(raw)['values']]
    if len(cars) != 5 or {car['typeEnum'] for car in cars} != TORQUES.keys():
        raise ValueError('The retained source must resolve one Starmobile per crew.')
    enum = enum_numbers(Schema((SV_PACKS / (SV_TR + '.bfbs')).read_bytes()), 'WazaID')
    decoded = ROOT / 'za' / 'decoded'
    timing = json.loads((decoded / (T['waza'] + '.json')).read_bytes())['values']
    stats = json.loads((decoded / 'param_ai/data/battle/personal_waza_param/personal_waza_param_array.json').read_bytes())['values']
    timing_rows = [row for entry in timing for row in entry['root']]
    personal_rows = [row for entry in stats for row in entry['root']]
    native_ids = {row['wazaId'] for row in timing_rows}
    personal_ids = {row['wazaID'] for row in personal_rows}
    signatures = []
    for car in sorted(cars, key=lambda row: STARMOBILES[row['typeEnum']]['form']):
        crew = car['typeEnum']
        number, name, effect, donor, donor_name = TORQUES[crew]
        if enum[car['waza1']] != number or number in native_ids or number in personal_ids:
            raise ValueError('Source move enum or native absence check changed.')
        [row] = [row for row in timing_rows if row['wazaId'] == donor]
        [stat] = [row for row in personal_rows if row['wazaID'] == donor and row['extentionType'] == 0]
        if row['playWazaMoveType'] != 1 or not stat['isTouch'] or stat['type'] != CONTACT_TYPES[crew]:
            raise ValueError('A proposed base contact-move archetype did not qualify.')
        signatures.append({
            'crew': crew, 'event_id': car['eventId'], 'level': car['level'],
            'w9_boss_key': STARMOBILES[crew]['key'],
            'battle_move_id': number, 'battle_move_enum': car['waza1'], 'name': name,
            'design_target_effect': effect, 'source_effect_parameters_verified': False,
            'stock_move_donor': {'id': donor, 'name': donor_name,
                'timing': {key: row[key] for key in ('chargeFrame', 'wazaRangeMax', 'wazaRecastTime')},
                'attack': {key: stat[key] for key in ('type', 'category', 'power', 'sickParam_sickID',
                    'sickParam_per', 'rankEffect_0_type', 'rankEffect_0_per')}},
        })
    candidates = []
    names = json.loads((ROOT / 'W9-violet-pack-names-01.json').read_bytes())
    tags = re.compile(r'^arc/chara(?P<kind>model|motion)_ob(?P<folder>(?P<id>ob00(?:09|1[0-9]|2[01]))_'
                      r'[a-z0-9_]+)(?P<leaf>(?P=id)_[a-z0-9_]+\.[a-z0-9]+)\.trpak$')
    for name, offset, size in names:
        if match := tags.match(name):
            path = f"chara/{match['kind']}_ob/{match['folder']}/{match['leaf']}"
        elif name == 'arc/effectbattle_etcdandan_boss_car_roardan_boss_car_roar_0.trsot.trpak':
            path = 'effect/battle_etc/dan/dan_boss_car_roar/dan_boss_car_roar_0.trsot'
        else:
            continue
        candidates.append({'pack': name, 'logical_path': path, 'offset': offset, 'bytes': size})
    owners = violet_owners({row['logical_path'] for row in candidates})
    if len(candidates) != 29 or any(owners.get(row['logical_path']) != [row['pack']] for row in candidates):
        raise ValueError('One or more linked vehicle part or motion paths did not qualify.')
    assert any('_dbase' in row['pack'] and '.trmdl.' in row['pack'] for row in candidates)
    assert any('_dbase' in row['pack'] and row['pack'].startswith('arc/charamotion') for row in candidates)
    return {'source': source.name, 'source_sha256': sha256(raw).hexdigest(),
            'signatures': signatures, 'vehicle_owner_candidates': candidates,
            'admission': 'Exact member keys and archive owners. Crew-to-model and motion selector links are open.'}


if __name__ == '__main__':
    plan = build()
    print(json.dumps({'signatures': len(plan['signatures']), 'owner_candidates': len(plan['vehicle_owner_candidates']),
                      'sha256': write_private('H', 'starmobile_sources_03.json', plan)}))
