"""Join stock _950 to the exact numbered t1 spawner scene and its typed local roles."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
import ast
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import vector
from violet_scene_compose import OBJECT_LIMIT, object_graph
from violet_scene_room_family import read_member
from za_compass_stock_spawner_frame_short import (
    Archive, CONTROL_NAME, IMAGE, ROUTE_JOB, ROUTE_SHA, TARGET_NAME, TARGET_XYZ_SHA, XYZ,
    _Budget, _Reader, bounded_bytes, fnv, released, require, source_stamp,
)


OWNER = 'arc/worldik_scenefieldareat1sub_scenet1_gimmickt1_dim_gate_object_t1_dim_gate_object_0.trscn.trpak'
EXTENT = (1_299_611_792, 2_249_296)
LITERAL = '../../../t1_pokemon_spawner_/t1_pokemon_spawner.trscn'
BASE = 'world/ik_scene/field/area/t1/sub_scene/t1_gimmick/t1_pokemon_spawner_/t1_pokemon_spawner.trscn'
MEMBER_PATH, KEY = BASE.removesuffix('.trscn') + '_0.trscn', 0x1D23F3DE69140C56
MEMBER = {'pack': OWNER, 'member_hash': f'{KEY:016x}', 'encoded_bytes': 96_171, 'decoded_size_declared': 1_531_200,
          'encoding': 'oodle', 'decoded_sha256': 'df7978a56fcbff15b14e9dc1c5c0864988483bc64d28112a81cd99e4d513efe7'}
PATH_JOB, PATH_SHA = 'paldea-za-poco-stock-spawner-leaf-path-01', '124ea3a8a9508b5e32744378ade51eba34cbb40c191285b9fc8e12b9ac324990'
DECODE_JOB, DECODE_SHA = 'paldea-za-poco-stock-spawner-leaf-decode-01', '70489af93fe73231bff24a033cd5b7c0388cd30f905f894d2c5074268ae60e58'
CONTROL_JOB, CONTROL_SHA = 'paldea-za-poco-stock-spawner-root33-01', 'd6fd4dbe5d394018436d2eddbbd8767021f406f206e9755e3eb2a304dd1accd9'
ROOT_COUNT, CONTROL_ORDINAL, NODE_CAP = 772, 33, 16_384
TEMPLATE, SCENE_OBJECT, SCENE_POINT, GLUE = ('trinity_ObjectTemplate', 'trinity_SceneObject', 'trinity_ScenePoint', 'trinity_GluePlugin')
CHILD_TYPES = [GLUE, SCENE_OBJECT, SCENE_OBJECT]
NAME_TYPES = {name.encode() for name in (TEMPLATE, SCENE_OBJECT, SCENE_POINT)}
POINT = re.compile(rf'{re.escape(TARGET_NAME)}_pt[0-9]{{2}}\Z')
WORK = Path(__file__).resolve().parent
SCHEMA = WORK.parent.parent / ('Lumiose Online ZA Recomp/ui-refresh-game-test/gftool-research/'
                               'GFTool.Core/Flatbuffers/TR/Scene/Components')
SCHEMA_PINS = {
    TEMPLATE: 'df0952c15bc8830fb816f231960cd085b1e3e47abf9cfe436b57b2f876c862d0',
    SCENE_OBJECT: '45e5a6f3b0ed5ec4367a8b4dd16287f3cdeb393805ba1c11d2aea391a47c0cf2',
    SCENE_POINT: '5dba3c3d20f8e9be0abca7ebdacff6b80ae8747880bae7004892d6b90b501418',
}


def control_helpers():
    scope = dict(_Reader=_Reader, vector=vector, XYZ=XYZ, sha256=sha256, isfinite=isfinite, OBJECT_LIMIT=OBJECT_LIMIT,
                 ROOT_COUNT=ROOT_COUNT, ORDINAL=CONTROL_ORDINAL, TEMPLATE=TEMPLATE, SCENE_OBJECT=SCENE_OBJECT,
                 STOCK_OBJECT=CONTROL_NAME, CHILD_TYPES=CHILD_TYPES, MAX_RECORD=4_096, POINT=re.compile(rf'{CONTROL_NAME}_pt[0-9]{{2}}\Z'))
    for file, digest, names in (
            ('za_native_hotel_pose.py', 'da905c3fc3c82dfb40451a2f0736b7835a95c63bdd6c79c24f8b1f0ce8187995', {'storage_widths'}),
            ('za_poco_stock_spawner_root33.py', 'ab514218114ad6a583c7dc9fca6f2db932aa980cb0ba74cd95b58acf2320ba72',
             {'target', 'label', 'stored_bool', 'scene_object', 'record', 'project'})):
        path = WORK / file
        raw = bounded_bytes(path, 64 << 10)
        require(sha256(raw).hexdigest() == digest, 'The exact released scene projector source changed')
        chosen = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef) and node.name in names]
        require(len(chosen) == len(names), 'An exact released scene projector declaration is missing')
        exec(compile(ast.Module(body=chosen, type_ignores=[]), str(path), 'exec'), scope)
    return scope


def admission():
    path = released(PATH_JOB, PATH_SHA)
    decoded = released(DECODE_JOB, DECODE_SHA)
    control = released(CONTROL_JOB, CONTROL_SHA)
    route = released(ROUTE_JOB, ROUTE_SHA)['selected_original_route']
    roots = decoded['typed_projection']
    require(path['exact_typed_subscene_literal'] == LITERAL and path['relative_scope_path'] == BASE
            and path['exact_indexed_candidate_owners'] == {MEMBER_PATH: [OWNER]} and fnv(MEMBER_PATH) == KEY
            and decoded['path_authority_sha256'] == PATH_SHA and decoded['logical_path'] == MEMBER_PATH
            and decoded['owner_extent'] == list(EXTENT) and decoded['exact_member'] == control['exact_member'] == MEMBER
            and decoded['status'] == 'exact_member_typed_projection' and roots['direct_scene_root_count'] == ROOT_COUNT
            and roots['direct_root_types'] == {TEMPLATE: 761, SCENE_POINT: 11}
            and control['prior_scene_proof_sha256'] == DECODE_SHA and control['status'] == 'exact_template_and_three_direct_records'
            and route['appearance_object_name'] == TARGET_NAME and route['transform_row_index'] == [8, 52]
            and route['original_xyz_float32_sha256'] == TARGET_XYZ_SHA, 'The original scene, root 33 or transform proof changed')
    for name, digest in SCHEMA_PINS.items():
        require(sha256(bounded_bytes(SCHEMA / f'{name}.cs', 32 << 10)).hexdigest() == digest,
                'A cached Trinity label or transform definition changed')
    return control['projection'], roots['direct_root_types']


def point_record(table, name, scope):
    at = table.field(1, XYZ.size)
    verified = (len(table.slots) <= 3 and at is not None and at % 4 == 0
                and scope['storage_widths'](table).get(1) == XYZ.size
                and all(isfinite(value) for value in XYZ.unpack_from(table.reader.data, at)))
    return {'name': name, 'typed_local_xyz_sha256': sha256(table.reader.data[at:at + XYZ.size]).hexdigest() if verified else None,
            'attach_parent_stored': scope['stored_bool'](table, 2) if verified else None}


def named_nodes(reader, roots, scope):
    root_types, names, points = Counter(), [], []
    nodes, unreadable = 0, 0
    for ordinal, at in enumerate(roots):
        graph = object_graph(reader, [at])
        root_types[graph[at][1].decode('ascii')] += 1
        nodes += len(graph)
        require(nodes <= NODE_CAP, 'The full original scene graph exceeded its aggregate node bound')
        for address, node in graph.items():
            if node[1] not in NAME_TYPES:
                continue
            try:
                start, width = node[2:4]
                require(0 < width <= 4_096, 'Typed name storage exceeds its original bound')
                body = _Reader(reader.data[start:start + width], reader.budget).root
                name = scope['label'](body, 0)
            except ValueError:
                reader.budget.check()
                unreadable += 1
                continue
            if name in (CONTROL_NAME, TARGET_NAME):
                names.append((name, ordinal, address == at, node[1].decode('ascii')))
            if name and POINT.fullmatch(name):
                item = point_record(body, name, scope) if node[1] == SCENE_POINT.encode() else {
                    'name': name, 'scene_object_translation': scope['scene_object'](body)['stored_srt'].get('translation')
                    if node[1] == SCENE_OBJECT.encode() else None}
                points.append(dict(item, root_ordinal=ordinal, type=node[1].decode('ascii'), is_scene_root=address == at))
                require(len(points) <= 32, 'Exact target point names exceeded the original candidate bound')
    return root_types, names, points, nodes, unreadable


def target_details(reader, at, scope):
    graph = object_graph(reader, [at])
    require(len(graph) <= 24, 'The exact target subtree exceeds the scoped direct record bound')
    _, body = scope['record'](reader, at, TEMPLATE)
    table = _Reader(body, reader.budget).root
    require(len(table.slots) <= 6 and scope['label'](table, 0) == TARGET_NAME, 'The exact target template fields changed')
    entity_type = scope['label'](table, 4)
    entity = None
    if scope['target'](table, 5) is not None and entity_type == SCENE_OBJECT:
        width, start = vector(table, 5, 1, 4_096)
        if width:
            entity = scope['scene_object'](_Reader(body[start:start + width], reader.budget).root)
    translation = (entity or {}).get('stored_srt', {}).get('translation', {})
    children = []
    todo = [(child, (index,)) for index, child in reversed(list(enumerate(graph[at][5])))]
    seen = {at}
    while todo:
        address, path = todo.pop()
        require(address not in seen and len(path) <= 6, 'The exact target subtree has ambiguous ownership')
        seen.add(address)
        node = graph[address]
        kind = node[1].decode('ascii')
        start, width = node[2:4]
        child_body = reader.data[start:start + width]
        item = {'child_path': path, 'type': kind, 'payload_sha256': sha256(child_body).hexdigest(), 'direct_child_count': len(node[5])}
        if kind in (SCENE_OBJECT, SCENE_POINT):
            _, child_body = scope['record'](reader, address, kind)
            typed = _Reader(child_body, reader.budget).root
            item['typed_local_record'] = (scope['scene_object'](typed) if kind == SCENE_OBJECT
                                          else point_record(typed, scope['label'](typed, 0), scope))
        children.append(item)
        todo.extend((child, (*path, index)) for index, child in reversed(list(enumerate(node[5]))))
    return {'template_scope': scope['label'](table, 1), 'template_source_path': scope['label'](table, 2),
            'template_entity_type': entity_type, 'embedded_scene_object': entity, 'typed_descendant_records': children,
            'embedded_translation_matches_exact_transform_xyz_bits': translation.get('sha256') == TARGET_XYZ_SHA,
            'direct_child_types': [graph[child][1].decode('ascii') for child in graph[at][5]]}


def project(payload, budget, scope, control, expected_types):
    reader = _Reader(memoryview(payload), budget)
    roots = reader.root.vector(4, ROOT_COUNT, required=True)
    require(len(roots) == len(set(roots)) == ROOT_COUNT, 'The original 772-root vector changed')
    require(scope['project'](payload, budget) == control, 'The exact original root-33 control changed')
    types, names, points, nodes, unreadable = named_nodes(reader, roots, scope)
    require(types == expected_types and [item[1:] for item in names if item[0] == CONTROL_NAME]
            == [(CONTROL_ORDINAL, True, TEMPLATE)], 'The full root census or uniquely typed _450 control changed')
    target = [item[1:] for item in names if item[0] == TARGET_NAME]
    unique = len(target) == 1 and target[0][1:] == (True, TEMPLATE) and not unreadable
    return {'original_direct_roots': len(roots), 'original_root_types': dict(types), 'rooted_node_visits': nodes,
            'unreadable_typed_name_records': unreadable, 'exact_target_typed_name_witnesses': [
                {'root_ordinal': ordinal, 'is_scene_root': root, 'type': kind} for ordinal, root, kind in target],
            'unique_exact_target_root_template': unique,
            'target_template': target_details(reader, roots[target[0][0]], scope) if unique else None,
            'target_named_point_candidates_across_scene': points, 'control_root33_and_children_reproduced': True,
            'active_native_spawner_registration_or_world_frame_verified': False}


def probe():
    control, expected_types = admission()
    scope = control_helpers()
    budget = _Budget()
    budget.deadline = STARTED + .85
    budget.check()
    stamp = source_stamp(IMAGE)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == EXTENT, 'The exact original numbered scene owner changed')
        archive.read_pack(OWNER, maximum_width=EXTENT[1])
        record, payload, reason = read_member(archive, OWNER, KEY, MEMBER['decoded_size_declared'])
        require(not reason and record == MEMBER and len(payload) == MEMBER['decoded_size_declared'],
                'The exact complete numbered scene member changed')
        result = project(payload, budget, scope, control, expected_types)
        require(set(archive.opened) == {OWNER} and archive.total_read == EXTENT[1] and source_stamp(IMAGE) == stamp,
                'The bounded original scene owner scope changed')
    budget.check()
    print(json.dumps({'kind': 'za_compass_stock_spawner_950_numbered_scene_join', 'exact_numbered_scene': MEMBER_PATH,
                      'path_source_sha256': PATH_SHA, 'decode_source_sha256': DECODE_SHA, 'control_source_sha256': CONTROL_SHA,
                      'exact_member_sha256': MEMBER['decoded_sha256'], 'original_route_sha256': ROUTE_SHA,
                      'game_payload_output_bytes': 0, **result}, allow_nan=False), flush=True)


def self_test():
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    admission()
    scope = control_helpers()
    builder = Builder()
    root = builder.table({4: ('p', 0)}, 5)
    roots = builder.vector(2)
    builder.ref(root, 4, roots)
    for index, (kind, name) in enumerate(((TEMPLATE, TARGET_NAME), (SCENE_POINT, TARGET_NAME + '_pt01'))):
        node = builder.table({0: ('p', 0), 1: ('p', 0)}, 3)
        builder.entry(roots, index, node)
        builder.ref(node, 0, builder.raw_string(kind.encode()))
        body = Builder()
        pose = body.table({0: ('p', 0)} | ({1: ('12s', XYZ.pack(1., 2., 3.))} if index else {}), 3)
        body.ref(pose, 0, body.raw_string(name.encode()))
        builder.ref(node, 1, builder.blob(body.finish(pose)))
    reader = _Reader(memoryview(builder.finish(root)), _Budget())
    types, names, points, walked, unreadable = named_nodes(reader, reader.root.vector(4, 2, required=True), scope)
    assert types == {TEMPLATE: 1, SCENE_POINT: 1} and names == [(TARGET_NAME, 0, True, TEMPLATE)] and walked == 2 and not unreadable
    assert points == [{'root_ordinal': 1, 'type': SCENE_POINT, 'is_scene_root': True, 'name': TARGET_NAME + '_pt01',
                       'typed_local_xyz_sha256': sha256(XYZ.pack(1., 2., 3.)).hexdigest(), 'attach_parent_stored': None}]
    target = target_details(reader, reader.root.vector(4, 2, required=True)[0], scope)
    assert not target['typed_descendant_records'] and not target['embedded_translation_matches_exact_transform_xyz_bits']
    print('Exact released scene pins, typed root, and detached named position controls passed.', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else probe)()
