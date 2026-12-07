"""Project the exact stock and Academy Driver placement records outside shared Glue."""

from hashlib import sha256
import json
import re

from violet_scene_bedroom_mother_actor import direct_strings, lineage, nested_reader
from za_academy_driver_glue_compare import (
    ACADEMY_GLUE_SHA, ACADEMY_MEMBER_SHA, ACTOR_NUMBERED, DRIVER_SPAWNER, GARE_MEMBER_SHA, GARE_ROOT, GARE_ROOT_COUNT,
    GLUE_TYPE, OWNER_SPAN, load_pair, placement_graph,
)
from za_native_hotel_npc_control import SCRIPT_TYPE, SLOT_TEXT, TYPE_LABEL, role
from za_native_hotel_pose import storage_widths
from za_native_hotel_talk_resident_owners import sealed
from za_native_trace_packs import PRIVATE


PRIOR_SHA = 'a6b8434fa14e8e8807eede3b82e4a54181ba6f2c8bf25fbd3e2e1e68e20b4f11'
MESSAGE_LABEL = re.compile(r'msg_[A-Za-z0-9_]{1,92}\Z')
VERIFIED_LABELS = ('msg_taxi_01', 'msg_taxi_07')
FIELD_CAP = 16


def fingerprint(data):
    return sha256(data).hexdigest()


def table_shapes(table, first_slot):
    widths = storage_widths(table)
    if len(table.slots) > FIELD_CAP:
        return None
    strings = direct_strings(table)
    fields = {}
    for slot, width in sorted(widths.items()):
        if slot < first_slot:
            continue
        start = table.field(slot, required=True)
        text = strings.get(slot)
        data = text.encode('ascii') if text is not None else table.reader.data[start:start + width]
        fields[slot] = (width, fingerprint(data), text)
    return fields


def project(payload, logical, ordinal, count, budget):
    reader, root, graph = placement_graph(payload, logical, ordinal, count, budget)
    rows = {}
    for at, node in graph.items():
        path = tuple(index for _, index in lineage([root], graph, at))[1:]
        if not TYPE_LABEL.fullmatch(node[1]):
            raise ValueError('A scoped Driver child has an invalid type identifier')
        if node[1] == GLUE_TYPE:
            continue
        body = nested_reader(reader, node)
        start, size = node[2:4]
        rows[path] = {'dynamic_type': node[1].decode('ascii'), 'child_count': len(node[5]), 'payload_size': size,
                      'payload_sha256': fingerprint(reader.data[start:start + size]),
                      'outer_extra': table_shapes(reader.table(at), 3),
                      'body': table_shapes(body.root, 0) if body is not None else None}
    return rows


def named_selector(text, dynamic_type):
    if text is None or not SLOT_TEXT.fullmatch(text):
        return None
    if text in VERIFIED_LABELS:
        return 'known_taxi_talk_candidate_label'
    if MESSAGE_LABEL.fullmatch(text):
        return 'message_label_shape'
    existing = role(text)
    if existing == 'script_path' or (existing == 'identifier_candidate' and dynamic_type == SCRIPT_TYPE.decode('ascii')):
        return existing
    return None


def compare_fields(gare, academy):
    results, selectors = [], []
    for path in sorted(gare.keys() | academy.keys()):
        left, right = gare.get(path), academy.get(path)
        brief = lambda row: {k: row[k] for k in ('dynamic_type', 'payload_size', 'payload_sha256', 'child_count')} if row else None
        result = {'path_from_placement': list(path), 'gare': brief(left), 'academy': brief(right)}
        results.append(result)
        same_type = left is not None and right is not None and left['dynamic_type'] == right['dynamic_type']
        for scope in ('outer_extra', 'body'):
            a = left[scope] if left else {}
            b = right[scope] if right else {}
            changes = result[scope] = {'gare_present_widths': None if a is None else {i: row[0] for i, row in a.items()},
                                       'academy_present_widths': None if b is None else {i: row[0] for i, row in b.items()}}
            if a is None or b is None:
                continue
            changes['direct_string_slots_gare'] = [i for i, (_, _, text) in a.items() if text is not None]
            changes['direct_string_slots_academy'] = [i for i, (_, _, text) in b.items() if text is not None]
            if same_type:
                changes['differing_shared_slots'] = [i for i in sorted(a.keys() & b.keys()) if a[i] != b[i]]
            if not left:
                continue
            for slot, (_, digest, text) in a.items():
                peer = b.get(slot)
                if (same_type and peer is not None and peer[2] == text) or not (kind := named_selector(text, left['dynamic_type'])):
                    continue
                selectors.append({'path_from_placement': list(path), 'dynamic_type': left['dynamic_type'],
                                  'scope': scope, 'slot': slot, 'selector_shape': kind,
                                  'referent_sha256': digest, 'referent_bytes': len(text),
                                  **({'known_taxi_label': text} if text in VERIFIED_LABELS else {})})
    return results, selectors


def main():
    prior = json.loads(sealed(PRIVATE / 'runs/paldea-unified-za-academy-driver-glue-compare-01/child.log', PRIOR_SHA))
    if ((prior['status'], prior['stock_member_sha256'], prior['academy_member_sha256'])
            != ('same_exact_glue_bytes', GARE_MEMBER_SHA, ACADEMY_MEMBER_SHA)
            or any(prior[key]['blob_sha256'] != ACADEMY_GLUE_SHA for key in ('gare_plugin', 'academy_plugin'))):
        raise ValueError('The exact prior shared Glue comparison changed')
    gare, academy, budget, stock = load_pair()
    projected, selectors = compare_fields(project(gare, DRIVER_SPAWNER, GARE_ROOT, GARE_ROOT_COUNT, budget),
                                          project(academy, ACTOR_NUMBERED, 0, 1, budget))
    print(json.dumps({'kind': 'za_academy_driver_placement_fields_outside_glue', 'prior_glue_comparison_sha256': PRIOR_SHA,
                      'stock_member_sha256': GARE_MEMBER_SHA, 'academy_member_sha256': ACADEMY_MEMBER_SHA,
                      'stock_member_typed_parent_link_observed': stock['exact_typed_parent_link_observed'],
                      'same_canonical_generic_template': True, 'node_pairs': projected,
                      'stock_differing_named_selector_shapes': selectors,
                      'caption_or_event_assignment_verified': False, 'transform_semantics_inferred': False,
                      'archive_payload_bytes_read': OWNER_SPAN[1], 'replacement_performed': False,
                      'payload_emitted': False}), flush=True)


if __name__ == '__main__':
    main()
