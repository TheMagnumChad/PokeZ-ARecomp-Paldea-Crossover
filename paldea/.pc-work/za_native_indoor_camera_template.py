"""Inspect the exact stock camera template pair and native area-owned interior-camera policy."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from time import monotonic

from probe_world_resources import _Budget, _Reader
from tools.compare_trinity_schemas import Schema
from violet_encounter_named_selectors import field_value, object_fields, object_type
from violet_scene_dependencies import Archive, archive_members, fnv
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_academy_area_registry import DATA_SHA, HOTEL_ID, SCHEMA_SHA, info_name, original_registry
from za_native_driver_reference import HASHLIST, HASHLIST_SHA
from za_native_hotel_saved_pose_compare import released_report
from za_native_indoor_camera_contract import DATA, SCHEMA, STEM, TEMPLATE, histories, template
from za_native_station_asset_identity import member_coverage
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import INPUT


JOB = 'paldea-za-native-indoor-camera-contract-01'
REPORT_SHA = '6c59a322ee8fa2618186dc54e22b7c4fff4b33cba927faf97590c880efca30cf'
PEER = 'world/ik_obj_template/field/seamless_event_camera_/seamless_event_camera_0.trsot'
PEER_KEY = 0xe7e2c8dc00240048
OWNER = 'arc/worldik_obj_templatefieldseamless_event_camera_seamless_event_camera_0.trsot.trpak'
OWNER_EXTENT = (390_578_992, 9_280)
FIELD_RANGE = (390_583_764, 4_479)
CAP = 64 << 10
ROLE_PATHS = (SCHEMA, DATA, *(STEM.rsplit('/', 1)[0] + '/' + stem + suffix
                             for stem in ('seamless_event_cam', 'eventCamera') for suffix in ('.bfbs', '.bin')))


def peer_key():
    source = bounded_bytes(HASHLIST, 16 << 20)
    exact = f'0x{PEER_KEY:016X} {PEER}'.encode('ascii')
    if sha256(source).hexdigest() != HASHLIST_SHA or fnv(PEER) != PEER_KEY or exact not in source.splitlines():
        raise ValueError('The one exact seamless event camera peer is absent from the cached pathname list')


def admission():
    peer_key()
    earlier = released_report(JOB, REPORT_SHA)
    source = earlier['exact_member_delivery'][TEMPLATE]
    coverage = source['encoded_member_deliveries']
    if (earlier['kind'] != 'za_exact_field_camera_contract'
            or earlier['typed_native_camera_parameters']['root_type'] != 'ik.camera.FieldCamera'
            or earlier['typed_native_template'] is not None
            or (source['indexed_owners'], tuple(source['owner_extent']), source['refusal']) !=
            ([OWNER], OWNER_EXTENT, 'decoded_member_or_total_byte_limit')
            or any((row['archive_offset'], row['encoded_size']) != FIELD_RANGE for row in coverage.values())
            or source['full_camera_replay_owner_reads'] != {'p1-home-camera-01': [622], 'supplied-hotel-scene-identity-01': [621]}):
        raise ValueError('The exact retained native FieldCamera template metadata changed')
    return coverage


def interior_policy():
    content, reflection = original_registry()
    if (sha256(content).hexdigest(), sha256(reflection).hexdigest()) != (DATA_SHA, SCHEMA_SHA):
        raise ValueError('The original stock scene registry changed')
    schema = Schema(reflection)
    values = object_fields(schema, schema.root_name)['values']
    area = object_fields(schema, object_type(schema, values, 14, 15))['areaInfo']
    info = object_fields(schema, object_type(schema, area, 15))
    camera = info['isInteriorCamera']
    if (schema.root_name, values['id'], area['id'], camera['id'], camera['type']['base_type'],
            camera['default_integer'], camera['optional']) != ('ik.FieldSceneAreaArray', 0, 0, 4, 2, 0, False):
        raise ValueError('The native area-owner interior-camera flag field changed')
    reader = _Reader(memoryview(content), _Budget())
    rows = reader.root.vector(0, 125, required=True)
    if len(rows) != 125 or len(set(rows)) != 125:
        raise ValueError('The original area records are missing or aliased')
    enabled, stock, matches = [], None, 0
    for ordinal, at in enumerate(rows):
        row = reader.table(at).child(0, required=True)
        value = field_value(row, camera)
        if not value['value_verified']:
            raise ValueError('A native area interior-camera value could not be proven')
        if value['value'] or ordinal == 37:
            name = info_name(row, info['areaName']['id'])
            if name == HOTEL_ID:
                stock = value
            elif value['value']:
                matches += 1
                if len(enabled) < 16:
                    enabled.append({'ordinal': ordinal, 'area_name': name,
                                    'native_area_type': field_value(row, info['areaType'])['value'],
                                    'native_is_room': field_value(row, info['isRoom'])['value']})
    if stock is None or stock['stored'] or stock['value'] is not False:
        raise ValueError('The exact p1_home donor is no longer the Hotel default-off row')
    return {'field_name': 'isInteriorCamera', 'slot': 4, 'default': False, 'original_rows_checked': len(rows),
            'native_true_count': matches, 'native_true_samples': enabled,
            'hotel_donor_absent_means_false': True, 'native_pose_or_interior_policy_behavior_verified': False}


def probe():
    expected = admission()
    reads = histories()
    image = INPUT / 'za/romfs.bin'
    stamp, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 25
    paths = (TEMPLATE, PEER)
    if archive_members(image, stamp[0], set(map(fnv, paths)), budget) != {fnv(path): [OWNER] for path in paths}:
        raise ValueError('An exact native FieldCamera or seamless peer no longer belongs to its proven owner')
    outcomes = {}
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        if archive.packs.get(fnv(OWNER)) != OWNER_EXTENT:
            raise ValueError('The exact native camera template owner extent changed')
        archive.read_pack(OWNER, maximum_width=OWNER_EXTENT[1])
        for path in paths:
            coverage = {run: member_coverage(archive, OWNER, path, ranges) for run, ranges in reads.items()}
            if not all(coverage.values()) or path == TEMPLATE and coverage != expected:
                raise ValueError('The exact native camera template encoded coverage changed')
            entry, _ = archive.member(OWNER, fnv(path), decode=False)
            if (entry is None or not 0 < entry['encoded_bytes'] < OWNER_EXTENT[1]
                    or any(row['encoded_size'] != entry['encoded_bytes'] for row in coverage.values())):
                raise ValueError('An exact camera template member escaped its closed envelope')
            row = {'member': entry.copy(), 'member_coverage': coverage}
            outcomes[path] = row
            if not 0 < entry['decoded_size_declared'] <= CAP:
                row['status'] = 'declared_size_exceeds_bounded_exact_scope'
                continue
            meta, raw, refusal = read_member(archive, OWNER, fnv(path), entry['decoded_size_declared'])
            if refusal or raw is None or len(raw) != entry['decoded_size_declared']:
                row['status'] = 'verified_owner_member_codec_refused'
                continue
            row['member'] = meta
            try:
                row['typed_role'] = template(raw, budget, reflected_paths=ROLE_PATHS, node_cap=96)
            except ValueError:
                budget.check()
                row['status'] = 'exact_content_decoded_template_layout_withheld'
            else:
                row['status'] = 'exact_native_template_typed'
        if set(archive.opened) != {OWNER} or archive.total_read != OWNER_EXTENT[1] or source_stamp(image) != stamp:
            raise ValueError('The one exact native template archive scope changed')
    registry = interior_policy()
    return {'kind': 'za_native_room_camera_template_and_policy', 'field_camera_contract_sha256': REPORT_SHA,
            'native_template_owner': OWNER, 'template_owner_bytes_read': OWNER_EXTENT[1], 'exact_camera_templates': outcomes,
            'original_area_scene_camera_flag': registry, 'native_area_scoped_fixed_pose_consumer_verified': False,
            'raw_template_or_runtime_values_emitted': False}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--receipts-only', action='store_true')
    if parser.parse_args().receipts_only:
        assert len(admission()) == 2 and len(ROLE_PATHS) == len(set(ROLE_PATHS)) == 6
        print('Sealed FieldCamera span, same-owner peer, and exact role-path controls passed.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
