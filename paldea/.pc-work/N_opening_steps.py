"""Evidence-bounded W7 step list from the retained Violet opening."""

from hashlib import sha256
import json

from O_closed_anchors import PRIVATE, write_private


BANKS = {
    'estate': ('estate-cinematic-message-01', '585ac65cfe87104a1684cc9bc4c115fac38b13f3db6333697b4a8a0a09c5bc5e'),
    'gate': ('estate-reminder-message-03', '897e04cab37790f86d054443eee9a49771fa460dd803d1b2bec0ca5300f3fb81'),
    'nemona': ('estate-nemona-message-01', 'a32add23dc97520b9a03d242299f6fdf0b39b6782995b44471f431813ea7bf74'),
}


def receipt(name, digest):
    raw = (PRIVATE / 'world-integration-inputs-01' / name).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f'Retained opening receipt changed: {name}')
    return json.loads(raw)


def talk(source):
    suffix, digest = BANKS[source]
    raw = (PRIVATE / f'runs/paldea-violet-{suffix}/child.log').read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Retained dialogue authority changed.')
    row = json.loads(raw.splitlines()[-1])
    return {'op': 'talk', 'bank_candidate': row['table_path'], 'row': None,
            'dat_ordinal_candidate': row.get('exact_dat_ordinal'), 'receipt': digest,
            'status': row['status']}


def step(op, **values):
    return dict(op=op, **values)


def build():
    flags = set(json.loads((PRIVATE / 'claude2/W7-violet-flag-inventory-01.json').read_bytes())['names'])
    keys = ['FSYS_RIDE_ENABLE', 'FEVT_TAKARA_CHANGE_TUTORIAL_CLEAR',
            'FSYS_TIPS_DISP_TREASUREHUNT_01', 'FSYS_TIPS_NEW_TREASUREHUNT_01']
    if not set(keys) <= flags:
        raise ValueError('Closed story-name inventory changed.')
    door_digest = 'c4ea10baa2f7c152a6f5fd2f6a41d6645a8bb3c27993592751e9cedfb7bf0bf1'
    door = receipt('violet-native-front-door-director-owners-01.json', door_digest)
    owners = [row for row in door['movement_route_new_exact_range_owners']
              if row['exact_whole_named_owner_read'] and row['candidate_role_from_owner_name'] == 'english_message_resource']
    if (len(owners) != 1 or owners[0]['ordinal'] != 343 or door['additional_confirm_inputs_after_continue'] != 0
            or not {'5280', '5880'} <= door['reviewed_entry_capture_sha256'].keys()):
        raise ValueError('Front-door movement and dialogue witness changed.')
    mother_digest = 'ebd3920cee950e0f28601e36aaf9ee5ba037951dc5db1182ab11d1ab02c9c8a0'
    mother = receipt('violet-native-bedroom-mother-placement-01.json', mother_digest)['actor_root_label_slots']
    message_digest = '5a12a9076b9d71d91166f1a5739048943098fc5f20f053416d74820e16884fda'
    message = receipt('violet-mother-message-table-01.json', message_digest)
    return {
        'format': 'W7 ordered planning steps; unresolved arguments are null',
        'state_names_verified_as_literals_only': keys,
        'events': [
            dict(stage='bedroom_wake', steps=[
                step('fade'), step('camera_preset', preset=None), step('choice', rows=None)]),
            dict(stage='mother', steps=[step('move_npc', actor_id=mother['0'], appearance=mother['1'],
                    receipt=mother_digest),
                step('face', actor_id=mother['0']),
                step('talk', bank_candidate=message['logical_path'], row=None, receipt=message_digest)]),
            dict(stage='director', steps=[step('face', actor='Clavell', actor_id=None),
                step('talk', bank_owner_candidate=owners[0]['contained_owner'], row=None,
                    read_ordinal=owners[0]['ordinal'], trigger='home front-door proximity', receipt=door_digest),
                step('give_item', item=None, admission='Exact reward operand needed')]),
            dict(stage='cabo_poco_estate', steps=[step('warp', area=None, point=None, admission='Natural walk or typed scene activation'),
                talk('estate'), talk('gate')]),
            dict(stage='starter_choice', steps=[step('choice', rows=None),
                step('give_pokemon', source_key=None, observed_branch='Quaxly'),
                step('choice', rows=None, role='nickname')]),
            dict(stage='nemona_private_beach', steps=[talk('nemona'), step('move_npc', actor='Nemona', actor_id=None),
                step('battle', trainer_id=None, candidate='rival_01_mizu', gate=None)]),
            dict(stage='poco_path_lighthouse', steps=[step('warp', area=None, point=None), step('talk', bank=None, row=None)]),
            dict(stage='inlet_grotto_and_legend', steps=[step('fade'), step('warp', area=None, point=None),
                step('move_npc', actor='version legend', actor_id=None), step('talk', bank=None, row=None),
                step('set_flag', name=None, related_literal=keys[0])]),
            dict(stage='los_platos', steps=[step('warp', area=None, point=None), step('talk', bank=None, row=None)]),
            dict(stage='mesagoza_arrival', steps=[step('warp', area=None, point=None), step('talk', bank=None, row=None)]),
            dict(stage='academy_entrance', steps=[step('warp', area='p1_acad', point=None),
                step('talk', bank=None, row=None)]),
            dict(stage='treasure_hunt', steps=[step('talk', bank=None, row=None),
                step('if_flag', name=None, related_literals=keys[1:]),
                step('set_work', name=None, value=None),
                step('set_flag', name='CROSSOVER_TREASURE_HUNT_OPEN',
                     admission='Verified original ceremony and unrestricted departure; port-owned gate')]),
        ],
    }


if __name__ == '__main__':
    result = build()
    assert len({event['stage'] for event in result['events']}) == len(result['events']) == 12
    print(json.dumps({'events': len(result['events']), 'sha256': write_private('N', 'opening_steps_02.json', result)}))
