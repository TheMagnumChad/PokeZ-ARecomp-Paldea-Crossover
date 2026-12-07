"""Cross-check the exact native seamless-camera template's own typed data against Violet's room camera."""

import json
from argparse import ArgumentParser

from za_native_hotel_saved_pose_compare import released_report
from za_native_indoor_camera_contract import STEM, catalogue, data_contract, read_camera_members


JOBS = {
    'paldea-za-native-indoor-camera-template-01': '0478dd287d7f92dfe706b9c50b5d88e4b31d3455c8b957a110922de80e7b5c11',
    'paldea-violet-opening-bedroom-camera-parameters-01': 'cc2cefa8623696e1c2c6676223c6df2052f0b772ffd732e806945bd502e4e404',
    'paldea-violet-opening-bedroom-camera-triggers-01': 'c96f211b240fc9562ab78f34c2eab1a4ecb6cbf37067d00f58cb4a626e4feff9',
}
TEMPLATE = 'world/ik_obj_template/field/seamless_event_camera_/seamless_event_camera_0.trsot'
BASE = STEM.rsplit('/', 1)[0] + '/seamless_event_cam'
SCHEMA, DATA = BASE + '.bfbs', BASE + '.bin'
KEYS = {SCHEMA: 0x4af60d99a7576039, DATA: 0xc161f155afca9dff}
LIMITS = {SCHEMA: 48 << 10, DATA: 128 << 10}
SOURCE_FIELDS = ('Yaw', 'Pitch', 'Distance', 'DelayFactor', 'Offset')


def admitted():
    template_report, source, triggers = [released_report(job, digest) for job, digest in JOBS.items()]
    template = template_report['exact_camera_templates'][TEMPLATE]
    nodes = template['typed_role']['typed_nodes']
    params = source['camera_parameter_projection']
    if (template_report['original_area_scene_camera_flag']['native_true_count'] != 0
            or template['member']['decoded_sha256'] != '5ec8b389a35805581e17adc0bada1708f5f1c354ffaa38373b8058d60656db9d'
            or [node['type'] for node in nodes] != ['trinity_SceneObject', 'trinity_CameraEntity', 'pe_FlatbuffersDataComponent']
            or nodes[2]['exact_reflected_data_paths'] != {'0': SCHEMA}
            or params['root_type'] != 'FieldInteriorCamera' or tuple(params['reflected_parameter_values']) != SOURCE_FIELDS
            or triggers['trigger_count'] != 7 or triggers['distinct_property_set_count'] != 2
            or triggers['per_floor_camera_order_or_native_priority_verified'] is not False
            or triggers['camera_member_sha256'] != source['camera_scene_sha256']):
        raise ValueError('Expected the pinned native camera template and the original Violet preset and stop scope')


def probe():
    admitted()
    outcomes, payloads, total, budget = read_camera_members(KEYS, LIMITS)
    if len(payloads) != 2:
        return {'kind': 'za_exact_seamless_camera_parameter_contract', 'source_proof_sha256': JOBS,
                'exact_member_delivery': outcomes, 'typed_parameter_contract': None,
                'native_area_local_camera_activation_verified': False}
    contract = data_contract(payloads[SCHEMA], payloads[DATA], budget)
    return {'kind': 'za_exact_seamless_camera_parameter_contract', 'source_proof_sha256': JOBS,
            'exact_native_template_reflection_field': 'pe_FlatbuffersDataComponent[0]',
            'exact_member_delivery': outcomes, 'typed_parameter_contract': contract,
            'original_violet_preset_fields': list(SOURCE_FIELDS), 'original_violet_stop_trigger_count': 7,
            'archive_payload_bytes_read': total, 'native_area_local_camera_activation_verified': False,
            'field_equivalence_or_original_violet_camera_behavior_verified': False, 'game_payload_emitted': False}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--receipts-only', action='store_true')
    if parser.parse_args().receipts_only:
        admitted()
        catalogue(KEYS)
        print('Native template points to the exact camera pair; original Violet preset and seven stops are sealed.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
