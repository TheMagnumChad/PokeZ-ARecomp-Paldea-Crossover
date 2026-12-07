"""Read only the existing collision components of the authenticated 2F scene child."""

from argparse import ArgumentParser
import json
import sys

from violet_scene_bedroom_mother_actor import catalogue_path, direct_strings, lineage, nested_reader
from za_native_hotel_2f_collision_append import (
    AREA, COLLISION, HOST_CHILD_SHA, PATH, _Reader, checked_host, object_graph, require,
)
from za_native_hotel_pose import storage_widths


def resource_fields(table):
    widths = storage_widths(table)
    refs = [{'nested_slot': slot, 'literal': value, 'logical_path_candidate': logical}
            for slot, value in direct_strings(table).items() if value.endswith('.trcol')
            and (logical := catalogue_path(PATH, value)) is not None]
    identified = {ref['nested_slot'] for ref in refs}
    return refs, {slot: width for slot, width in widths.items() if slot not in identified}


def role_hint(path, ancestors, door_owners, siblings):
    if any(path[:len(owner)] == owner for owner in door_owners):
        return 'map_change_door_associated_candidate'
    if ancestors and ancestors[-1] == 'trinity_SceneObject' and 'trinity_ModelComponent' in siblings:
        return 'model_associated_support_candidate'
    return 'static_role_unresolved'


def inspect_colliders(payload, roles, budget):
    reader = _Reader(memoryview(payload), budget)
    roots = reader.root.vector(4, 8, required=True)
    graph = object_graph(reader, roots)
    candidates = [at for at, node in graph.items() if node[1] == COLLISION]
    require(len(roots) == 5 and 1 <= len(candidates) <= 8,
            'Expected a bounded set of existing collision components under five stock roots')
    door_owners = tuple(tuple(row['node_path'][:-1]) for row in roles['direct_typed_component_classes']
                        if row['class_witness'] == 'MapChangeDoor')
    result = []
    for at in candidates:
        node = graph[at]
        witness = lineage(roots, graph, at)
        path = tuple(ordinal for _, ordinal in witness)
        ancestors = [graph[parent][1].decode('ascii') for parent, _ in witness[:-1]]
        siblings = [graph[child][1].decode('ascii') for child in graph[witness[-2][0]][5] if child != at] if ancestors else []
        nested = nested_reader(reader, node)
        refs, unknown = resource_fields(nested.root) if nested is not None else ([], None)
        result.append({'node_path': path, 'ancestor_types': ancestors, 'direct_sibling_types': siblings,
                       'own_child_types': [graph[child][1].decode('ascii') for child in node[5]],
                       'typed_component': COLLISION.decode('ascii'), 'nested_bytes': node[3],
                       'outer_non_envelope_slot_widths': {slot: width for slot, width in storage_widths(reader.table(at)).items()
                                                          if slot >= 3},
                       'unclassified_nested_slot_widths': unknown, 'direct_collision_resources': refs,
                       'static_role_hint': role_hint(path, ancestors, door_owners, siblings)})
    return sorted(result, key=lambda row: row['node_path'])


def main():
    payload, roles, mounted, budget = checked_host()
    rows = inspect_colliders(payload, roles, budget)
    print(json.dumps({'native_area': AREA, 'scene_child': PATH, 'scene_sha256': HOST_CHILD_SHA,
                      'native_scene_full_range_ordinal': mounted['first_read']['ordinal'],
                      'existing_collision_components': rows, 'native_resource_owner_or_trigger_verified': False,
                      'native_support_or_contact_verified': False, 'archive_payloads_opened': 0, 'bytes_staged': 0},
                     allow_nan=False), flush=True)


def self_test():
    from probe_world_resources import REFERENCE, _Budget

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    builder = Builder()
    root = builder.table({0: ('p', 0), 1: ('I', 7)}, 2)
    literal = 'field/model/known_col.trcol'
    builder.ref(root, 0, builder.raw_string(literal.encode('ascii')))
    parsed = _Reader(memoryview(builder.finish(root)), _Budget()).root
    assert resource_fields(parsed) == ([{'nested_slot': 0, 'literal': literal, 'logical_path_candidate': literal}], {1: 4})
    assert role_hint((2, 4), ['trinity_ObjectTemplate'], ((2,),), []) == 'map_change_door_associated_candidate'
    assert role_hint((3, 4), ['trinity_ObjectTemplate'], ((2,),), []) == 'static_role_unresolved'
    print('Synthetic exact collision-path and door-ancestor classification passed', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    self_test() if parser.parse_args().self_test else main()
