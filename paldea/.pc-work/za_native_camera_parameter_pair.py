"""Read only the sealed normal and seamless camera parameter tables."""

from argparse import ArgumentParser
import json
from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from probe_world_resources import REFERENCE, _Budget, _Reader
from tools.compare_trinity_schemas import Schema
from violet_compass_trainer_compat import signatures
from violet_encounter_named_selectors import object_fields, object_type
from violet_scene_opening_bedroom_camera_parameters import named_record
from za_native_hotel_saved_pose_compare import released_report
from za_native_indoor_camera_contract import DATA, KEYS as NORMAL_KEYS, SCHEMA, read_camera_members
from za_native_indoor_camera_template import JOB, REPORT_SHA
from za_native_seamless_camera_contract import DATA as SEAMLESS, JOBS, KEYS as SEAMLESS_KEYS, SCHEMA as SEAMLESS_SCHEMA


SEAMLESS_JOB = 'paldea-za-native-seamless-camera-contract-01'
SEAMLESS_SHA = 'f2a657b86d23ef8d4d3aed67ff39409281dcadfc39ea086a1482c6624c0926e9'
OWNER = 'arc/worldik_datafieldcamerafield_camerakillCamera.bin.trpak'
KEYS = {SCHEMA: NORMAL_KEYS[SCHEMA], DATA: NORMAL_KEYS[DATA], SEAMLESS: SEAMLESS_KEYS[SEAMLESS]}
LIMITS = {SCHEMA: 8496, DATA: 772, SEAMLESS: 496}
ROOT = 'ik.camera.FieldCamera'
ROLES = {'AvailableSubComponent': (0, 'ik.camera.SubComponentTable', 13),
         'tracking': (2, 'ik.camera.FieldCameraTrackingData', 4),
         'orbit': (3, 'ik.camera.FieldCameraOrbitRotationData', 12)}


def project(schema, raw, budget):
    if schema.root_name != ROOT or (schema.file_identifier and raw[4:8] != schema.file_identifier.encode('ascii')):
        raise ValueError('The camera row no longer has the exact reflected root')
    reader = _Reader(memoryview(raw), budget)
    root = reader.root
    fields = object_fields(schema, ROOT)
    result = {}
    for name, (slot, owner, count) in ROLES.items():
        field = fields[name]
        props = object_fields(schema, owner)
        if (field['id'], object_type(schema, field, 15), len(props)) != (slot, owner, count):
            raise ValueError('The camera subtable role, field count or slot changed')
        child = root.child(slot, required=True)
        values = named_record(schema, owner, signatures(schema, reader, owner)(child.at))
        result[name] = {label: {'stored': child.field(spec['id'], 1) is not None,
                                'value': bool(values[label]) if spec['type']['base_type'] == 2 and values[label] is not None
                                else values[label]} for label, spec in props.items()}
    return result


def probe():
    normal = released_report(JOB, REPORT_SHA)['exact_member_delivery']
    seamless = released_report(SEAMLESS_JOB, SEAMLESS_SHA)['exact_member_delivery']
    source_job = 'paldea-violet-opening-bedroom-camera-parameters-01'
    source = released_report(source_job, JOBS[source_job])
    admitted = {SCHEMA: normal[SCHEMA], DATA: normal[DATA], SEAMLESS: seamless[SEAMLESS]}
    if (normal[SCHEMA]['decoded_sha256'] != seamless[SEAMLESS_SCHEMA]['decoded_sha256']
            or any(row['indexed_owners'] != [OWNER] or row['owner_extent'] != [198055168, 15264]
                   or row['decoded_bytes'] != LIMITS[path] or not all(row['encoded_member_deliveries'].values())
                   for path, row in admitted.items())):
        raise ValueError('The sealed camera ownership, shared reflection or exact decoded extent changed')
    outcomes, payloads, read_bytes, budget = read_camera_members(KEYS, LIMITS)
    if outcomes != admitted or set(payloads) != set(KEYS) or read_bytes != 15264:
        raise ValueError('The one exact camera pack or its matching native reads changed')
    schema = Schema(payloads[SCHEMA])
    before, after = (project(schema, payloads[path], budget) for path in (DATA, SEAMLESS))
    differences = {role: [name for name in before[role] if before[role][name]['value'] != after[role][name]['value']]
                   for role in ROLES}
    return {'kind': 'za_native_normal_seamless_camera_values', 'read_bytes': read_bytes,
            'shared_schema_sha256': normal[SCHEMA]['decoded_sha256'], 'normal': before, 'seamless': after,
            'different_effective_fields': differences, 'violet_preset_provenance': source['projection_source'],
            'violet_parameter_reference': source['camera_parameter_projection']['reflected_parameter_values'],
            'native_area_local_activation_verified': False, 'original_violet_field_equivalence_verified': False}


def self_test():
    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_compare_trinity_schemas import BufferBuilder, build_schema

    objects = [{'name': ROOT, 'fields': [{'name': key, 'id': slot, 'base': 15, 'object': owner}
                                        for key, (slot, owner, _) in ROLES.items()]}]
    for index, (_, owner, size) in enumerate(ROLES.values()):
        objects.append({'name': owner, 'fields': [{'name': f'field{i}', 'id': i, 'base': 2 if index == 0 else 11,
                                                   'integer': int(index == 0), 'real': .5} for i in range(size)]})
    schema = Schema(build_schema({'objects': objects, 'enums': [], 'root': ROOT}))
    info = BufferBuilder()
    root = info.table({i: ('p', None) for i in (0, 2, 3)}, 4)
    pack_into('<I', info.data, 0, root)
    component = info.table({1: ('B', 0)}, 13)
    vtable = component - unpack_from('<i', info.data, component)[0]
    pack_into('<H', info.data, vtable + 2, 5)
    info.ref(root, 0, component)
    info.ref(root, 2, info.table({0: ('f', 1.25)}, 4))
    info.ref(root, 3, info.table({1: ('f', 2.5)}, 12))
    result = project(schema, bytes(info.data), _Budget())
    assert result['AvailableSubComponent']['field1'] == {'stored': True, 'value': False}
    assert result['tracking']['field0'] == {'stored': True, 'value': 1.25}
    assert result['orbit']['field0'] == {'stored': False, 'value': .5}
    at = component + info.locations[component][1]
    info.data[at:at + 1] = pack('<B', 2)
    try:
        project(schema, bytes(info.data), _Budget())
    except ValueError as error:
        assert str(error) == 'compass_trainer_invalid_reflected_scalar'
    else:
        raise AssertionError('Accepted a nonboolean component value')
    print('Synthetic camera table values, defaults and invalid boolean guard passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--self-test', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
