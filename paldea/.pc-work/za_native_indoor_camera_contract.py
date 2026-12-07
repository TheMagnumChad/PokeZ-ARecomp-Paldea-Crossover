"""Verify the exact native FieldCamera resource, typed template and parameter fields."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from struct import calcsize
from time import monotonic

from probe_world_resources import _Budget, _Reader
from story_avatar_uniform_trace import pinned
from tools.compare_trinity_schemas import Schema
from violet_encounter_named_selectors import SCALAR, declaration, object_fields, object_type
from violet_scene_bedroom_mother_actor import direct_strings, nested_reader
from violet_scene_compose import object_graph
from violet_scene_dependencies import Archive, archive_members, fnv
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_driver_reference import HASHLIST, HASHLIST_SHA
from za_native_hotel_pose import storage_widths
from za_native_scene_delivery import QA
from za_native_station_asset_identity import member_coverage
from za_native_station_profile_diff import bounded_bytes
from za_native_station_third_consent_trace import archive_ranges
from za_native_trace_packs import INPUT, trace_rows


STEM = 'world/ik_data/field/camera/field_camera/data'
TEMPLATE = 'world/ik_obj_template/field/field_camera_/field_camera_0.trsot'
SCHEMA, DATA = STEM + '.bfbs', STEM + '.bin'
KEYS = {TEMPLATE: 0x4d31815f8b5a76bc, SCHEMA: 0x026517bf36c7eb0d, DATA: 0xccbf18f66f7b901b}
LIMITS = {TEMPLATE: 16 << 10, SCHEMA: 48 << 10, DATA: 128 << 10}
OWNER_CAP = 2 << 20
CONTROL = {
    'p1-home-camera-01': ('1c6290586f14ba780955de2f7b0cba619b785382af292e3926460bff3615dcb1',
                          '2c585151f77bb220d2d7a880789edc0dd41a787e824b6ad648c352f9bdbd9b71', 1421),
    'supplied-hotel-scene-identity-01': ('f2c2511756e0df4945db561721e7fea6c86fa258bc6699f5b14b55ccfe9e84e9',
                                         '3dafb95df47052c9b361faa1ba63d036ab3a9d61dcfd6116a1ddc8b30595a6de', 2346),
}


def catalogue(keys=KEYS):
    source = bounded_bytes(HASHLIST, 16 << 20)
    lines = set(source.splitlines())
    if (sha256(source).hexdigest() != HASHLIST_SHA or any(
            fnv(path) != key or f'0x{key:016X} {path}'.encode('ascii') not in lines for path, key in keys.items())):
        raise ValueError('An exact cached Z-A camera path key changed')


def histories():
    results = {}
    for label, (receipt_sha, trace_sha, count) in CONTROL.items():
        native = pinned(QA / label / 'receipt.json', receipt_sha)
        raw = bounded_bytes(QA / label / 'romfs-reads.log', 192 << 10)
        if (sha256(raw).hexdigest() != trace_sha or native['exit_code'] != 0
                or native['game_render_series_complete'] is not True or native['source_romfs_unchanged'] is not True
                or native['global_input_or_desktop_switch'] is not False):
            raise ValueError('The exact retained stock Hotel or p1_home camera control changed')
        rows = list(trace_rows(BytesIO(raw)))
        if len(rows) != count:
            raise ValueError('The exact original scene trace row count changed')
        results[label] = archive_ranges(rows)
    return results


def template_graph(payload, budget, *, node_cap=48):
    reader = _Reader(memoryview(payload), budget)
    root_label = direct_strings(reader.root).get(0)
    roots = ([reader.root.at] if root_label in ('trinity_ObjectTemplate', 'trinity_SceneObject')
             else reader.root.vector(4, 16, required=True))
    graph = object_graph(reader, roots)
    if not roots or len(graph) > node_cap:
        raise ValueError('The exact native controller graph exceeds the bounded template shape')
    return reader, roots, graph


def template(payload, budget, *, reflected_paths=(SCHEMA, DATA), node_cap=48):
    reader, roots, graph = template_graph(payload, budget, node_cap=node_cap)
    nodes = []
    for node in graph.values():
        view = nested_reader(reader, node)
        labels = direct_strings(view.root) if view is not None else {}
        nodes.append({'type': node[1].decode('ascii'), 'direct_children': len(node[5]),
                      'payload_slots': storage_widths(view.root) if view is not None else None,
                      'exact_reflected_data_paths': {slot: value for slot, value in labels.items() if value in reflected_paths},
                      'direct_camera_role_slots': [slot for slot, value in labels.items() if 'camera' in value.casefold()]})
    return {'root_types': [graph[at][1].decode('ascii') for at in roots],
            'node_types': dict(Counter(row['type'] for row in nodes)), 'typed_nodes': nodes}


def data_contract(reflection, payload, budget):
    schema = Schema(reflection)
    reader = _Reader(memoryview(payload), budget)
    root = reader.root
    fields = object_fields(schema, schema.root_name)
    if {i for i, at in enumerate(root.slots) if at} - {spec['id'] for spec in fields.values()}:
        raise ValueError('The exact native camera data contains unreflected root storage')
    report = {'root_type': schema.root_name, 'root_fields': declaration(schema, schema.root_name)['fields'],
              'directly_populated_root_fields': [], 'direct_nested_objects': []}
    for name, spec in fields.items():
        slot, base = spec['id'], spec['type']['base_type']
        if root.field(slot, calcsize(SCALAR[base]) if base in SCALAR else 1) is None:
            continue
        report['directly_populated_root_fields'].append(name)
        if (base, spec['type']['element_type']) not in ((15, 0), (14, 15)):
            continue
        target = spec['type']['index_reference']['name_sha256']
        owner, = (name for name, desc in schema.objects.items() if desc['name_sha256'] == target)
        nested = declaration(schema, owner)
        nested['inline_struct'] = schema.objects[owner]['is_struct']
        if not nested['inline_struct']:
            nested['resolved_table_type'] = object_type(schema, spec, base, spec['type']['element_type'])
        report['direct_nested_objects'].append(nested)
    return report


def read_camera_members(keys, limits):
    catalogue(keys)
    reads = histories()
    image = INPUT / 'za/romfs.bin'
    stamp, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 25
    directory = archive_members(image, stamp[0], set(keys.values()), budget)
    outcomes, payloads = {}, {}
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        for path, key in keys.items():
            owners = directory[key]
            view = {'role': path, 'key': f'{key:016x}', 'indexed_owners': owners}
            outcomes[path] = view
            if len(owners) != 1 or fnv(owners[0]) not in archive.packs:
                view['status'] = 'no_unique_archive_owner'
                continue
            owner, = owners
            start, width = archive.packs[fnv(owner)]
            full = {run: [ordinal for ordinal, lo, hi, _ in ranges if (lo, hi) == (start, start + width)]
                    for run, ranges in reads.items()}
            view.update(owner_extent=[start, width], full_camera_replay_owner_reads=full)
            if not 0 < width <= OWNER_CAP or not any(full.values()):
                view['status'] = 'no_complete_retained_native_read_or_owner_outside_bound'
                continue
            archive.read_pack(owner, maximum_width=OWNER_CAP)
            view['encoded_member_deliveries'] = {run: member_coverage(archive, owner, path, ranges)
                                                 for run, ranges in reads.items()}
            if not any(view['encoded_member_deliveries'].values()):
                view['status'] = 'native_member_coverage_withheld'
                continue
            meta, data, refusal = read_member(archive, owner, key, limits[path])
            if refusal or data is None or len(data) != meta['decoded_size_declared']:
                view.update(status='exact_bounded_member_decode_withheld', refusal=refusal)
                continue
            payloads[path] = data
            view.update(status='exact_member_decoded', decoded_bytes=len(data), decoded_sha256=meta['decoded_sha256'])
        if len(archive.opened) > len(keys) or archive.total_read > len(keys) * OWNER_CAP or source_stamp(image) != stamp:
            raise ValueError('The exact native camera source changed or read scope grew')
        total = archive.total_read
    return outcomes, payloads, total, budget


def probe():
    outcomes, payloads, total, budget = read_camera_members(KEYS, LIMITS)
    return {'kind': 'za_exact_field_camera_contract', 'retained_control_receipts': {name: pins[0] for name, pins in CONTROL.items()},
            'exact_member_delivery': outcomes, 'typed_native_template': template(payloads[TEMPLATE], budget) if TEMPLATE in payloads else None,
            'typed_native_camera_parameters': data_contract(payloads[SCHEMA], payloads[DATA], budget)
            if payloads.keys() >= {SCHEMA, DATA} else None,
            'archive_payload_bytes_read': total, 'area_scoped_fixed_camera_consumer_verified': False,
            'source_body_or_coordinates_emitted': False}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue-only', action='store_true')
    if parser.parse_args().catalogue_only:
        catalogue()
        assert {run: len(rows) > 0 for run, rows in histories().items()} == dict.fromkeys(CONTROL, True)
        print('The exact camera catalogue entries and both retained trace pins passed.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
