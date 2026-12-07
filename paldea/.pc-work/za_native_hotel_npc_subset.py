"""Stage exactly three original Hotel placements for a private native control."""

from hashlib import sha256
import json
from struct import pack, unpack_from
from time import monotonic

from probe_world_resources import _Budget
from violet_scene_bedroom_additive_collision import metadata, publish_stage
from violet_scene_compose import object_graph
from violet_scene_enrollment_attribution import bounded
from violet_scene_stage import source_stamp
from violet_scene_station_assets import LAYER, checked_payloads, receipt, write_files
from za_native_hotel_npc_control import DECODED, HOTEL_PACK, IMAGE, KEY, PATH, read_verified_member
from za_native_hotel_npc_empty import ORIGINAL_COUNT, ORIGINAL_NODES, ORIGINAL_SHA, root_count_cell
from za_native_hotel_spawner_groups import NAME as PLACEMENT_NAME, PRIOR_SHA as JOIN_SHA, root_names
from za_native_scene_delivery import QA, ingredient
from za_native_trace_packs import PRIVATE


NAME = 'za-hotel-npc-3'
KIND = 'za_hotel_spawner_three_original_roots_qa'
GROUP_REPORT = PRIVATE / 'runs/paldea-unified-za-hotel-spawner-groups-01/child.log'
GROUP_SHA = '3a56ca8674c38b7b118a422d518d11150377530d749bedf40b14fb72da48e52b'
PREFIX = 'friend_m_main'
IDS = ('040999', '063000', '100100')
VECTOR_WORDS = '<4I'
VECTOR_EDIT_BYTES = 16
SOURCE = {'kind': KIND, 'source_member_sha256': ORIGINAL_SHA, 'source_pack': HOTEL_PACK,
          'source_member_key': f'{KEY:016x}', 'placement_group_report_sha256': GROUP_SHA,
          'original_root_count': ORIGINAL_COUNT, 'staged_root_count': len(IDS),
          'placement_prefix': PREFIX, 'retained_id_set': list(IDS), 'edited_vector_span_bytes': VECTOR_EDIT_BYTES,
          'native_actor_identity_or_activation_verified': False}


def accepted_group():
    raw, _ = bounded(GROUP_REPORT, 32 * 1024)
    if sha256(raw).hexdigest() != GROUP_SHA:
        raise ValueError('Use the exact verified Hotel placement-group report')
    report = json.loads(raw)
    group, = [row for row in report['prefix_count_samples'] if row['prefix'] == PREFIX]
    if ((report['spawner_path'], report['spawner_sha256'], report['prior_join_sha256'], report['root_name_slots_inspected'])
            != (PATH, ORIGINAL_SHA, JOIN_SHA, ORIGINAL_COUNT)
            or (group['roots'], group['distinct_numeric_ids']) != (len(IDS), len(IDS))
            or {row['id']: row['roots'] for row in group['numeric_id_count_samples']} != dict.fromkeys(IDS, 1)):
        raise ValueError('The admitted placement-prefix and three exact IDs changed')


def relocate_root_vector(payload, reader, at, retained, budget):
    if not 0 < len(retained) <= ORIGINAL_COUNT:
        raise ValueError('Expected a bounded nonempty list of original retained roots')
    kept_nodes = object_graph(reader, retained)
    if len(kept_nodes) != 4 * len(retained):
        raise ValueError('The retained placement descendant topology changed')

    pointer_words = [root - (at + 4 + 4 * index) for index, root in enumerate(retained)]
    if any(not 0 < word < 2**32 for word in pointer_words):
        raise ValueError('A retained root cannot be referenced by an original vector entry')
    words = f'<{len(retained) + 1}I'
    original_words = unpack_from(words, payload, at)
    replacement = pack(words, len(retained), *pointer_words)
    end = at + len(replacement)
    modified = payload[:at] + replacement + payload[end:]
    actual, actual_roots, actual_at = root_count_cell(modified, len(retained), budget)
    if (actual_at != at or list(actual_roots) != list(retained) or object_graph(actual, actual_roots) != kept_nodes
            or modified[:at] != payload[:at] or modified[end:] != payload[end:] or len(modified) != len(payload)):
        raise ValueError('The subset did not preserve the exact ordered retained roots and descendants')
    for node_at, (kind_at, kind, start, width, _, children) in kept_nodes.items():
        table = reader.table(node_at)
        vtable = node_at - reader.unpack('i', node_at)
        spans = [(node_at, table.byte_size), (vtable, reader.unpack('H', vtable)),
                 (kind_at, 5 + len(kind)), (start - 4, 4 + width)]
        if children:
            spans.append((table.pointer(2, required=True), 4 + 4 * len(children)))
        if any(begin < end and at < begin + length for begin, length in spans):
            raise ValueError('The edited vector span overlaps a retained actor record or condition payload')
    proof = {'root_vector_offset': at, 'original_vector_words': list(original_words),
             'retained_unchanged_nodes': len(kept_nodes),
             'changed_payload_bytes': sum(before != after for before, after in zip(payload[at:end], replacement, strict=True))}
    return modified, proof


def subset_scene(payload, budget):
    if len(payload) != DECODED or sha256(payload).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Use the byte-exact 108-root stock Hotel spawner')
    reader, roots, at = root_count_cell(payload, ORIGINAL_COUNT, budget)
    records = []
    for ordinal, name in enumerate(root_names(payload, budget)):
        match = PLACEMENT_NAME.fullmatch(name)
        if match and match[1] == PREFIX:
            records.append({'original_root_ordinal': ordinal, 'numeric_id': match[2], 'instance_suffix': match[3]})
    if sorted(row['numeric_id'] for row in records) != list(IDS):
        raise ValueError('Expected exactly one original root for each of the three admitted placement IDs')
    if len(object_graph(reader, roots)) != ORIGINAL_NODES:
        raise ValueError('The original placement descendant topology changed')
    retained = [roots[row['original_root_ordinal']] for row in records]
    modified, proof = relocate_root_vector(payload, reader, at, retained, budget)
    return modified, {**proof, 'retained_roots': records}


def verify_staged(payload, proof, budget):
    _, _, at = root_count_cell(payload, len(IDS), budget)
    words = proof['original_vector_words']
    if (at != proof['root_vector_offset'] or len(words) != 4 or words[0] != ORIGINAL_COUNT
            or any(type(word) is not int or not 0 < word < 2**32 for word in words)):
        raise ValueError('The staged original vector-word witness changed')
    restored = payload[:at] + pack(VECTOR_WORDS, *words) + payload[at + VECTOR_EDIT_BYTES:]
    expected, expected_proof = subset_scene(restored, budget)
    if expected != payload or expected_proof != proof:
        raise ValueError('Restoring the stock hash and recomputing the exact three-root stage disagreed')


def mount_subset_spawner(root, data):
    if root != ingredient(NAME) or data.name != 'data' or data.parent.parent != QA or data.resolve(strict=True) != data:
        raise ValueError('Use the fixed private Hotel placement subset and isolated QA data')
    manifest = receipt(root / 'receipt.json')
    row, = manifest['files']
    if (any(manifest[key] != value for key, value in SOURCE.items()) or row['logical_path'] != PATH
            or row['size'] != DECODED or manifest['host_stamp'] != list(source_stamp(IMAGE))):
        raise ValueError('The sealed Hotel placement subset manifest changed')
    additions = checked_payloads(root, [row], LAYER)
    verify_staged(additions[0][1], manifest['vector_edit'], _Budget())
    write_files(data, additions)


def main():
    target = ingredient(NAME)
    if target.exists():
        raise ValueError('Use a fresh private three-placement stage')
    accepted_group()
    budget = _Budget()
    budget.deadline = monotonic() + 12
    member, original, _, stamp = read_verified_member(budget)
    if member['decoded_sha256'] != ORIGINAL_SHA:
        raise ValueError('The original covered member digest changed')
    payload, proof = subset_scene(original, budget)
    row = metadata(PATH, payload)
    manifest = {**SOURCE, 'files': [row], 'vector_edit': proof, 'host_stamp': list(stamp)}
    publish_stage(target, manifest, (payload,), stamp, readback=True)
    print(json.dumps({'ingredient': NAME, **manifest}), flush=True)


if __name__ == '__main__':
    main()
