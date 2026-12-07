"""Inspect two stock Hotel placement candidates from the sealed 47-root prefix."""

from hashlib import sha256
import json
from struct import pack

from probe_world_resources import _Budget
from violet_scene_bedroom_mother_actor import direct_strings, nested_reader
from violet_scene_compose import object_graph
from za_native_hotel_actor_member import REPORT as ACTOR_TRACE, REPORT_SHA as ACTOR_TRACE_SHA
from za_native_hotel_actor_spawner_join import COLLISION_TYPE, GLUE_TYPE, OBJECT_TYPE, ROOT_TYPE, accepted_reports
from za_native_hotel_npc_bracket import ROOT_FIELD
from za_native_hotel_npc_control import DECODED, PATH, slots
from za_native_hotel_npc_empty import ORIGINAL_COUNT, ORIGINAL_SHA, root_count_cell
from za_native_hotel_npc_template import CANONICAL, FAMILY, GLUE
from za_native_hotel_pose import pointer_view, storage_widths
from za_native_lechonk_personal import exact_report
from za_native_scene_delivery import prepared
from za_native_trace_packs import PRIVATE


INGREDIENT = 'npc-pre-47'
STAGED_SHA = '021acda912e6a3fd04af52027f9fffb99c142a2951cad6225ae1ca6d0b2d0f08'
RETAINED = 47
LABELS = {45: 'spawner_t1_i001_friend_f_main_103000_withrival',
          46: 'spawner_t1_i001_friend_m_main_103000_withrival'}
BRACKET = PRIVATE / 'runs/paldea-unified-za-hotel-npc-bracket-01/child.log'
BRACKET_SHA = '70b37b8c8dd13b45d099d7401f66ca587091d2db510576dad5acbf314bd24301'
EXACT_ASSET_TOKENS = {'tr0007_00_friend_f', 'tr0007_00', 'tr0008_00_friend_m', 'tr0008_00'}
ROLE_SLOTS = {ROOT_TYPE: (3, 5), GLUE_TYPE: (0, 2), OBJECT_TYPE: (3,)}


def witnesses():
    bracket = exact_report(BRACKET, BRACKET_SHA)
    labels = {row['original_root_ordinal']: row['direct_placement_label'] for row in bracket['placements']
              if row['original_root_ordinal'] in LABELS}
    if labels != LABELS or bracket['original_sha256_restored'] != ORIGINAL_SHA:
        raise ValueError('Expected the exact stock placement ordinal bracket')
    _, relative_template = accepted_reports()
    actor = exact_report(ACTOR_TRACE, ACTOR_TRACE_SHA)
    assets = [row for row in actor['actor_owner_candidates'] if row['exclusive_read_ordinals'] in ([2330], [2331], [2332], [2333])]
    if len(assets) != 4 or not all(any(token in row['pack'] for token in EXACT_ASSET_TOKENS) for row in assets):
        raise ValueError('Expected the four earlier full read witnesses for the two character asset families')
    return relative_template, assets


def structural_slots(table, chosen):
    widths = storage_widths(table)
    results = []
    for slot in chosen:
        width = widths.get(slot)
        if width is None:
            continue
        field = {'slot': slot, 'storage_span_bytes': width}
        results.append(field)
        if width == 1:
            field['untyped_byte'] = table.scalar(slot, 'B')
        elif width == 4:
            kind, candidate = pointer_view(table, slot, width)
            if kind == 'table':
                field['validated_table_candidate'] = slots(candidate)
            elif kind == 'ascii_string' and candidate:
                field['strict_pointer_text'] = candidate
            elif (value := table.scalar(slot, 'I')) <= 1_000_000:
                field['untyped_word'] = value
    return results


def inspect(payload, relative_template, budget):
    if len(payload) != DECODED or sha256(payload).hexdigest() != STAGED_SHA:
        raise ValueError('Use the exact staged 47-root prefix payload')
    reader, retained, at = root_count_cell(payload, RETAINED, budget)
    restored = payload[:at] + pack('<I', ORIGINAL_COUNT) + payload[at + 4:]
    if at != ROOT_FIELD or sha256(restored).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Restoring only the vector count must reproduce the full stock SHA')
    _, original, original_at = root_count_cell(restored, ORIGINAL_COUNT, budget)
    if at != original_at or retained != original[:RETAINED]:
        raise ValueError('The staged prefix root pointers differ from the original')
    graph = object_graph(reader, [retained[ordinal] for ordinal in LABELS])
    if len(graph) != 8:
        raise ValueError('Expected exactly two original four-node subgraphs')
    records = []
    for ordinal, name in LABELS.items():
        root = retained[ordinal]
        glue, obj = graph[root][5]
        collision, = graph[obj][5]
        addresses = (root, glue, obj, collision)
        sorts = (ROOT_TYPE, GLUE_TYPE, OBJECT_TYPE, COLLISION_TYPE)
        if tuple(graph[n][1] for n in addresses) != sorts or graph[glue][5] or graph[collision][5]:
            raise ValueError('A selected original placement has an unexpected node shape')
        rows = []
        texts = []
        for addr, kind in zip(addresses, sorts):
            node = graph[addr]
            nested = nested_reader(reader, node)
            direct = direct_strings(nested.root) if nested else {}
            texts.append(direct)
            rows.append({'node_type': kind.decode('ascii'), 'payload_bytes': node[3],
                         'payload_sha256': sha256(reader.data[node[2]:node[2] + node[3]]).hexdigest(),
                         'direct_payload_slots': slots(nested.root) if nested else None,
                         'bounded_untyped_slot_candidates': structural_slots(nested.root, ROLE_SLOTS.get(kind, ())) if nested else [],
                         'direct_exact_asset_token_matches': sorted(EXACT_ASSET_TOKENS.intersection(direct.values()))})
        root_text, glue_text, trigger_text, _ = texts
        if (root_text.get(0), root_text.get(1), root_text.get(2), glue_text.get(1), trigger_text.get(0)) != (
                name, FAMILY, relative_template, GLUE, 'OuterPlayerTrigger'):
            raise ValueError('The exact original placement labels or typed template anchors changed')
        records.append({'original_root_ordinal': ordinal, 'direct_placement_label': name, 'nodes': rows})
    return records


def main():
    relative, assets = witnesses()
    meta, _, payload = prepared(INGREDIENT)
    if (meta['kind'], meta['logical_path'], meta['sha256'], meta['original_sha256'], meta['retained_roots'],
            meta['original_root_count'], meta['root_count_offset']) != (
            'za_hotel_stock_prefix_control', PATH, STAGED_SHA, ORIGINAL_SHA, RETAINED, ORIGINAL_COUNT, ROOT_FIELD):
        raise ValueError('Expected the sealed original 47-root count-only stage')
    result = inspect(payload, relative, _Budget())
    equal = [left['node_type'] for left, right in zip(*(row['nodes'] for row in result))
             if left['payload_sha256'] == right['payload_sha256']]
    print(json.dumps({'staged_control': INGREDIENT, 'ordinary_stock_spawner_path': PATH,
                      'stock_sha_restored_with_count_only': ORIGINAL_SHA, 'placements': result,
                      'identical_node_payloads_between_placements': equal,
                      'common_normalized_template_pointer': CANONICAL, 'previous_whole_actor_owner_reads': assets,
                      'conditions_interpreted': False, 'actor_identity_or_native_activation_verified': False,
                      'pack_payloads_read': 0}, indent=2), flush=True)


if __name__ == '__main__':
    main()
