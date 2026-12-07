"""Stage a private empty-root diagnostic for the exact stock Hotel spawner."""

from hashlib import sha256
import json
from struct import pack
from time import monotonic

from probe_world_resources import _Budget, _Reader
from violet_scene_bedroom_additive_collision import metadata, publish_stage
from violet_scene_compose import OBJECT_LIMIT, object_graph
from violet_scene_enrollment_attribution import bounded
from violet_scene_stage import source_stamp
from violet_scene_station_assets import LAYER, checked_payloads, receipt, write_files
from za_native_hotel_npc_control import DECODED, HOTEL_PACK, IMAGE, KEY, PATH, read_verified_member
from za_native_scene_delivery import QA, ingredient
from za_native_trace_packs import PRIVATE


NAME = 'za-hotel-npc-0'  # Keep the full staged scene path within the Windows path limit.
KIND = 'za_hotel_spawner_empty_root_qa'
ORIGINAL_COUNT, ORIGINAL_NODES = 108, 432
ORIGINAL_SHA = 'de2cb7c16f5db0f8719650d4a9c943d2c59727a480e62bc1e8c3e4b23ee88dbe'
STOCK_EMPTY_REPORT = PRIVATE / 'runs/paldea-unified-za-field-members-02/child.log'
STOCK_EMPTY_REPORT_SHA = 'cc269c795f7404925930e43ab2fcbb5eb4a949b9fb1779badb46d655526fa173'
STOCK_EMPTY_PATH = 'world/ik_scene/field/unity_output/t1_clod01_1_/t1_clod01_1_0.trscn'
STOCK_EMPTY_PACK = 'arc/worldik_scenefieldunity_outputt1_clod01_1_t1_clod01_1_0.trscn.trpak'
STOCK_EMPTY_SHA = 'eeeba7b2572ff416b7d55a84d4e588e221f4212d1bdb3c0f8b9865e7244d3add'
SOURCE = {'kind': KIND, 'source_scene_sha256': ORIGINAL_SHA, 'source_member_key': f'{KEY:016x}',
          'source_pack': HOTEL_PACK, 'stock_empty_schema_control': STOCK_EMPTY_PATH,
          'stock_empty_schema_control_sha256': STOCK_EMPTY_SHA, 'stock_empty_report_sha256': STOCK_EMPTY_REPORT_SHA,
          'original_root_count': ORIGINAL_COUNT, 'staged_root_count': 0, 'edited_field_bytes': 4,
          'changed_payload_bytes': 1, 'native_empty_spawner_installed': False, 'visible_actor_change_verified': False}


def verified_empty_control():
    raw, _ = bounded(STOCK_EMPTY_REPORT, 128 * 1024)
    if sha256(raw).hexdigest() != STOCK_EMPTY_REPORT_SHA:
        raise ValueError('Use the exact previously inspected stock Z-A empty scene report')
    owner, = [row for row in json.loads(raw)['member_samples'] if row['pack'] == STOCK_EMPTY_PACK]
    row, = [entry for entry in owner['members'] if entry['logical_path'] == STOCK_EMPTY_PATH]
    if (owner['canonical_hash_matches'] != 1 or owner['field_read_ms'] <= 0
            or (row['pack'], row['member_hash'], row['encoding'], row['encoded_bytes'], row['decoded_size_declared'])
            != (STOCK_EMPTY_PACK, 'ed1285ad12d22dec', 'stored', 68, 68)
            or (row['decoded_sha256'], row['root_object_count'], row['nodes_sampled']) != (STOCK_EMPTY_SHA, 0, 0)
            or row['decoded'] is not True or row['scene_envelope_parsed'] is not True):
        raise ValueError('The named stock Z-A zero-object schema witness changed')


def root_count_cell(payload, expected_count, budget):
    reader = _Reader(memoryview(payload), budget)
    table = reader.root
    roots = table.vector(4, OBJECT_LIMIT, required=True)
    at = table.pointer(4, required=True)
    vtable = table.at - reader.unpack('i', table.at)
    if (len(roots) != expected_count or payload[at:at + 4] != pack('<I', expected_count)
            or at % 4 or at < table.at + table.byte_size
            or (at < vtable + reader.unpack('H', vtable) and vtable < at + 4)):
        raise ValueError('The known root vector count is absent or overlaps the scene header')
    return reader, roots, at


def empty_roots(payload, budget):
    reader, roots, at = root_count_cell(payload, ORIGINAL_COUNT, budget)
    if len(object_graph(reader, roots)) != ORIGINAL_NODES:
        raise ValueError('The exact Hotel spawner object graph changed')
    modified = payload[:at] + pack('<I', 0) + payload[at + 4:]
    restored_at = verify_empty_payload(modified, budget)
    if restored_at != at:
        raise ValueError('The empty scene changed the original vector location')
    return modified, at


def verify_empty_payload(payload, budget):
    _, _, at = root_count_cell(payload, 0, budget)
    restored = payload[:at] + pack('<I', ORIGINAL_COUNT) + payload[at + 4:]
    if len(payload) != DECODED or sha256(restored).hexdigest() != ORIGINAL_SHA:
        raise ValueError('The one-field rewrite failed to restore the exact stock Hotel spawner')
    return at


def mount_empty_spawner(root, data):
    if root != ingredient(NAME) or data.name != 'data' or data.parent.parent != QA or data.resolve(strict=True) != data:
        raise ValueError('Use the fixed private Hotel spawner diagnostic and QA data directory')
    manifest = receipt(root / 'receipt.json')
    row, = manifest['files']
    if (any(manifest[key] != value for key, value in SOURCE.items()) or row['logical_path'] != PATH
            or row['size'] != DECODED or manifest['host_stamp'] != list(source_stamp(IMAGE))):
        raise ValueError('The privately staged Hotel spawner diagnostic changed')
    additions = checked_payloads(root, [row], LAYER)
    if verify_empty_payload(additions[0][1], _Budget()) != manifest['root_count_offset']:
        raise ValueError('The mounted spawner count field differs from the verified stage')
    write_files(data, additions)


def main():
    target = ingredient(NAME)
    if target.exists():
        raise ValueError('Use a fresh private Hotel spawner stage')
    verified_empty_control()
    budget = _Budget()
    budget.deadline = monotonic() + 12
    original, payload, _, stamp = read_verified_member(budget)
    if original['decoded_sha256'] != ORIGINAL_SHA or sha256(payload).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Use the SHA-bound 108-root stock Hotel spawner')
    modified, at = empty_roots(payload, budget)
    row = metadata(PATH, modified)
    manifest = {**SOURCE, 'root_count_offset': at, 'files': [row], 'host_stamp': list(stamp)}
    publish_stage(target, manifest, (modified,), stamp)
    print(json.dumps({'ingredient': NAME, 'files': [row], **SOURCE, 'root_count_offset': at}), flush=True)


if __name__ == '__main__':
    main()
