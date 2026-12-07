"""Project only the typed owner and template pointer of the original Academy FieldNpc node."""

from argparse import ArgumentParser
from collections import Counter
from functools import partial
import json
import re
import struct

from violet_scene_academy_event_probe import SCRIPT as SCRIPT_RESOURCE
from violet_scene_academy_parent_probe import sealed
from violet_scene_academy_return_anchor import EVENT_META, EVENT_PATH, EVENT_RECEIPT, EVENT_SHA, read_exact_academy_event
from violet_scene_bedroom_mother_actor import (ACTOR_TYPES, MAX_FIELDS, OBJECT_TEMPLATE, SCRIPT,
                                               catalogue_path, direct_strings, lineage, nested_reader)
from violet_scene_compose import OBJECT_LIMIT, object_graph
from violet_scene_dependencies import _Reader
from violet_scene_enrollment_attribution import require
from za_native_hotel_pose import storage_widths


FIELD_NPC = 'FieldNpc.hx'
CLASS = re.compile(r'C[0-9A-F]{16}')
OBJECT_ID = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,95}')


def field_npc(value):
    return value.rsplit('/', 1)[-1] == FIELD_NPC and SCRIPT_RESOURCE.fullmatch(value) is not None


def accepted_script():
    prior = sealed('violet-academy-progression-witness-01.json', EVENT_RECEIPT)
    require(prior['logical_path'] == EVENT_PATH and prior['member'] == dict(EVENT_META, decoded_sha256=EVENT_SHA)
            and prior['source_unchanged'] is True, 'academy_fieldnpc_exact_prior_event_changed')
    rows = [row for row in prior['event']['component_pointer_witnesses']
            if row['component_type'] == SCRIPT.decode('ascii') and row['witness_kind'] == 'script_reference'
            and field_npc(row['literal'])]
    require(len(rows) == 1 and 0 <= rows[0]['nested_slot'] < MAX_FIELDS, 'academy_fieldnpc_exact_prior_script_not_unique')
    return rows[0]


def template_pointer(node_type, table, strings):
    if node_type == OBJECT_TEMPLATE:
        fields = [(2, strings.get(2, ''))] if 2 in storage_widths(table) else []
    else:
        fields = [(slot, value) for slot, value in strings.items() if value.endswith('.trsot')]
    if len(fields) != 1:
        return ('ambiguous_direct_template_pointers' if fields else 'no_direct_template_pointer'), None
    slot, literal = fields[0]
    path = catalogue_path(EVENT_PATH, literal)
    if not path or not path.startswith('world/obj_template/') or not path.endswith('.trsot'):
        return 'direct_template_pointer_rejected', None
    return 'one_direct_template_path', {'nested_slot': slot, 'logical_path_candidate': path}


def project_owner(reader, roots, graph, witness):
    scripts = [(ordinal, at, node) for ordinal, (at, node) in enumerate(graph.items()) if node[1] == SCRIPT]
    matches, unread = [], 0
    for ordinal, at, node in scripts:
        body = nested_reader(reader, node)
        if body is None:
            unread += 1
            continue
        strings = direct_strings(body.root)
        matches.extend((ordinal, at, slot, strings) for slot, value in strings.items() if field_npc(value))
    result = {'script_node_matches': len(matches), 'unread_script_nodes': unread, 'owner': None, 'template': None}
    if unread or len(matches) != 1:
        return dict(result, status='script_node_uniqueness_withheld')
    ordinal, at, slot, strings = matches[0]
    require((ordinal, slot, strings[slot]) == (witness['component_ordinal'], witness['nested_slot'], witness['literal']),
            'academy_fieldnpc_exact_typed_witness_changed')
    try:
        branch = lineage(roots, graph, at)
    except ValueError:
        return dict(result, status='script_ancestry_ambiguous_or_over_limit')
    path = tuple(index for _, index in branch)
    class_identifier = strings.get(1, '') if slot != 1 else ''
    result['script'] = {'node_path': path, 'component_type': SCRIPT.decode('ascii'), 'nested_script_slot': slot,
                        'script_reference': witness['literal'],
                        'slot1_class_identifier': class_identifier if CLASS.fullmatch(class_identifier) else None}
    level = next((level for level in range(len(branch) - 2, -1, -1) if graph[branch[level][0]][1] in ACTOR_TYPES), None)
    if level is None:
        return dict(result, status='no_typed_object_ancestor')
    node = graph[branch[level][0]]
    kind = node[1]
    owner = {'node_path': path[:level + 1], 'component_type': kind.decode('ascii'),
             'script_is_direct_child': level == len(branch) - 2}
    result['owner'] = owner
    body = nested_reader(reader, node)
    if body is None:
        return dict(result, status='nearest_typed_object_body_withheld')
    strings = direct_strings(body.root)
    identity = strings.get(0, '')
    owner['slot0_identifier'] = identity if OBJECT_ID.fullmatch(identity) else None
    status, result['template'] = template_pointer(kind, body.root, strings)
    return dict(result, status=status)


def inspect_fieldnpc(data, budget, *, expected_types, witness):
    reader = _Reader(memoryview(data), budget)
    roots = reader.root.vector(4, OBJECT_LIMIT, required=True)
    graph = object_graph(reader, roots)
    kinds = Counter(node[1].decode('ascii') for node in graph.values())
    require((len(roots), len(graph), kinds) == expected_types, 'academy_fieldnpc_exact_graph_shape_changed')
    return project_owner(reader, roots, graph, witness)


def main():
    witness = accepted_script()
    result, entry, coverage = read_exact_academy_event(partial(inspect_fieldnpc, witness=witness))
    print(json.dumps(dict(result, kind='violet_original_academy_fieldnpc_owner', logical_path=EVENT_PATH,
                          accepted_event_receipt_sha256=EVENT_RECEIPT, event_member=entry,
                          native_event_member_residency=coverage, owner_packs_opened=1, member_payloads_decoded=1,
                          template_catalogue_owner_verified=False, live_desk_actor_or_story_trigger_verified=False,
                          native_region_registration_verified=False), allow_nan=False), flush=True)


def self_test():
    from types import SimpleNamespace
    from unittest.mock import patch
    from violet_scene_bedroom_mother_actor import SCENE_OBJECT

    def node(kind, *children):
        return (0, kind, 0, 1, (), children)

    fixture_path = 'world/obj_template/parts/test/test_actor.trsot'
    script_fields = {0: FIELD_NPC, 1: 'C0000000000000001'}

    def run(graph, owner_values, *, present=True, roots=(1,), script_ordinal=1):
        script = {'literal': FIELD_NPC, 'nested_slot': 0, 'component_ordinal': script_ordinal}
        root = SimpleNamespace(slots=(4, 0, 8 if present else 0), byte_size=12)
        script_node = SimpleNamespace(root=object())
        table = SimpleNamespace(root=root)
        with patch(f'{__name__}.nested_reader', side_effect=lambda _, n: script_node if n[1] == SCRIPT else table), \
                patch(f'{__name__}.direct_strings', side_effect=lambda t: script_fields if t is script_node.root else owner_values):
            return project_owner(None, roots, graph, script)

    graph = {1: node(OBJECT_TEMPLATE, 2), 2: node(SCRIPT)}
    accepted = run(graph, {0: 'test_actor', 2: fixture_path})
    assert accepted['status'] == 'one_direct_template_path' and accepted['owner']['node_path'] == (0,)
    assert accepted['owner']['script_is_direct_child'] and accepted['template']['logical_path_candidate'] == fixture_path
    assert run(graph, {}, present=False)['status'] == 'no_direct_template_pointer'
    assert run(graph, {})['status'] == 'direct_template_pointer_rejected'
    assert run(graph, {2: 'field_graphic/test.trsot'})['status'] == 'direct_template_pointer_rejected'
    assert run({2: node(SCRIPT)}, {}, roots=(2,), script_ordinal=0)['status'] == 'no_typed_object_ancestor'
    nested = {1: node(SCENE_OBJECT, 2), 2: node(OBJECT_TEMPLATE, 3), 3: node(SCRIPT)}
    assert run(nested, {2: fixture_path}, script_ordinal=2)['owner']['node_path'] == (0, 0)
    assert run(graph | {3: node(SCENE_OBJECT, 2)}, {}, roots=(1, 3))['status'] == 'script_ancestry_ambiguous_or_over_limit'
    assert run(graph | {3: node(SCRIPT)}, {}, roots=(1, 3))['status'] == 'script_node_uniqueness_withheld'
    print('Academy FieldNpc owner, exact template, absent/rejected pointers, and ambiguity passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    try:
        self_test() if parser.parse_args().self_test else main()
    except (IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_academy_fieldnpc_owner_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
