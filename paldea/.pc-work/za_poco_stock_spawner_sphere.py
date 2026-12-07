"""Read the exact stock sphere template and three rooted placement components."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import posixpath
import re
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))

from probe_world_resources import _Reader, vector
from violet_scene_compose import OBJECT_LIMIT
from za_native_hotel_pose import storage_widths
from za_native_indoor_camera_contract import template_graph
from za_native_station_profile_diff import bounded_bytes
from za_poco_independent_scene import NUMBERED as POCO_SCENE
from za_poco_stock_spawner_holder import HASHLIST, HASHLIST_SHA
from za_poco_stock_spawner_root33 import (
    Archive, DECODED_BYTES, IMAGE, KEY, LOCK, ORDINAL, OWNER, OWNER_EXTENT, ROOT_COUNT, SCENE_OBJECT, TARGET, THROW,
    _Budget, archive_members, fnv, histories, label, member_coverage, placement_schema_pins, project, read_member,
    record, released_report, scene_object, source_stamp, target,
)
from za_poco_stock_wild_instance import XYZ, governed_link
from za_poco_stock_zone_contact_wire import schema_check


JOB = 'paldea-za-poco-stock-spawner-root33-01'
RECEIPT_SHA = 'd6fd4dbe5d394018436d2eddbbd8767021f406f206e9755e3eb2a304dd1accd9'
SPHERE = 'pokemon_spawner_sphere_object'
FILE_PATH = f'world/ik_obj_template/field/pokemon_spawner/{SPHERE}_/{SPHERE}.trsot'
NUMBERED = FILE_PATH.removesuffix('.trsot') + '_0.trsot'
NUMBERED_KEY = 0xc9bc71996b75edeb
OBJECTS = (('OuterPlayerTrigger', 1), ('SpawnRange', 2))
TYPE = re.compile(r'[A-Za-z][A-Za-z0-9_]{2,95}\Z')
COLLISION = 'trinity_CollisionComponent'
TEMPLATE_LIMIT = 64 << 10
PACK_LIMIT = 4 << 20


def admit(prior):
    projection = prior['projection']
    template = projection['template']
    objects = projection['direct_records'][1:]
    if (prior['kind'] != 'za_stock_spawner_root33_exact_direct_records'
            or prior['status'] != 'exact_template_and_three_direct_records'
            or projection['root_ordinal'] != ORDINAL or len(objects) != 2
            or template['scope'] != SPHERE or template['is_expanded_stored'] is not True
            or template['embedded_scene_object']['name'] != SPHERE
            or governed_link(TARGET, template['file_path']) != FILE_PATH or fnv(NUMBERED) != NUMBERED_KEY
            or any((row['name'], row['direct_child_count']) != pair or row['type'] != SCENE_OBJECT
                   or row['attach_transform_stored'] is not True or row['attach_joint_name'] != ''
                   or set(row['stored_srt']) != {'scale', 'rotation', 'translation'}
                   or not all(field['identity'] for field in row['stored_srt'].values())
                   for row, pair in zip(objects, OBJECTS, strict=True))):
        raise ValueError('exact_sphere_scope_or_attached_identity_authority_changed')


def shape_marker(table):
    body_tag = table.scalar(0, 'B', None)
    if body_tag != 1 or target(table, 1) is None:
        return {'status': 'body_collision_wire_withheld', 'collision_union_tag': body_tag}
    data = table.child(1, required=True)
    tag = data.scalar(0, 'B', None)
    if tag != 1 or target(data, 1) is None:
        return {'status': 'sphere_shape_wire_withheld', 'shape_union_tag': tag}
    sphere = data.child(1, required=True)
    slots = storage_widths(sphere)
    if set(slots) != {0, 1} or slots[0] < XYZ.size or slots[1] < 4:
        return {'status': 'sphere_shape_fields_withheld', 'stored_slot_widths': slots}
    at = sphere.field(0, XYZ.size, required=True)
    center = XYZ.unpack_from(table.reader.data, at)
    radius = sphere.scalar(1, 'f')
    if at % 4 or not all(isfinite(value) for value in center) or not isfinite(radius) or radius <= 0:
        raise ValueError('sphere_center_or_radius_outside_typed_wire')
    return {'status': 'typed_body_collision_sphere', 'collision_union_tag': body_tag, 'shape_union_tag': tag,
            'local_center_is_identity': all(value == 0. for value in center), 'radius': radius}


def component(kind, body, budget):
    result = {'type': kind, 'payload_bytes': len(body), 'payload_sha256': sha256(body).hexdigest()}
    if kind == COLLISION:
        try:
            result['collision'] = shape_marker(_Reader(body, budget).root)
        except ValueError as exc:
            budget.check()
            result['collision'] = {'status': 'typed_collision_marker_withheld', 'reason': str(exc)}
    return result


def original_components(payload, budget, expected, *, root_count=ROOT_COUNT, ordinal=ORDINAL):
    if project(payload, budget, root_count=root_count, ordinal=ordinal) != expected:
        raise ValueError('exact_sphere_root_and_three_direct_records_changed')
    reader = _Reader(memoryview(payload), budget)
    roots = reader.root.vector(4, root_count, required=True)
    root = reader.table(roots[ordinal])
    direct = root.vector(2, 3, required=True)
    seen = set(roots) | set(direct)
    out = []
    for at, (name, count) in zip(direct[1:], OBJECTS, strict=True):
        children = reader.table(at).vector(2, count, required=True)
        if len(children) != count:
            raise ValueError('exact_attached_sphere_child_count_changed')
        for ordinal, child in enumerate(children):
            kind = label(reader.table(child), 0)
            if child in seen or not TYPE.fullmatch(kind or ''):
                raise ValueError('invalid_or_aliased_sphere_grandchild')
            seen.add(child)
            table, body = record(reader, child, kind)
            descendants = vector(table, 2, 4, OBJECT_LIMIT)[0] if target(table, 2) is not None else 0
            out.append({'parent_scene_object': name, 'child_ordinal': ordinal, 'direct_child_count': descendants,
                        **component(kind, body, budget)})
    return out


def declared_template(payload, budget, instance_components):
    reader, roots, graph = template_graph(payload, budget, node_cap=24)
    edges = [(child, at) for at, node in graph.items() for child in node[5]]
    parents = dict(edges)
    if len(parents) != len(edges) or len(parents) != len(graph) - len(roots) or parents.keys() & set(roots):
        raise ValueError('sphere_template_has_aliased_or_ambiguous_ownership')
    names, rows, matches = {}, [], []
    for at, (_, tag, start, size, _, children) in graph.items():
        if not TYPE.fullmatch(tag.decode('ascii')) or size > 4096:
            raise ValueError('sphere_template_node_outside_bounded_layout')
        kind = tag.decode('ascii')
        body = reader.data[start:start + size]
        row = {'direct_child_count': len(children), **component(kind, body, budget)}
        if kind in (SCENE_OBJECT, 'trinity_ObjectTemplate'):
            inner = _Reader(body, budget).root
            row['name'] = names[at] = label(inner, 0)
            if kind == SCENE_OBJECT:
                row['scene_object'] = scene_object(inner)
            else:
                row['declared_template_path'] = label(inner, 2)
        rows.append((at, row))
    for at, row in rows:
        row['parent_scene_object_name'] = names.get(parents.get(at))
        parent = parents.get(at)
        if parent is None:
            continue
        ordinal = graph[parent][5].index(at)
        for item in instance_components:
            if (row['parent_scene_object_name'], ordinal, row['type']) == (item['parent_scene_object'],
                                                                         item['child_ordinal'], item['type']):
                matches.append({'parent_scene_object': item['parent_scene_object'], 'child_ordinal': ordinal,
                                'same_component_payload': row['payload_sha256'] == item['payload_sha256']})
    return {'root_types': [graph[at][1].decode('ascii') for at in roots], 'typed_nodes': [row for _, row in rows],
            'matching_instance_component_paths': matches}


def probe():
    prior = released_report(JOB, RECEIPT_SHA)
    admit(prior)
    placement_schema_pins()
    schema_check()
    names = bounded_bytes(HASHLIST, 16 << 20)
    if (sha256(names).hexdigest() != HASHLIST_SHA
            or f'0x{NUMBERED_KEY:016X} {NUMBERED}'.encode('ascii') not in names.splitlines()):
        raise ValueError('the_exact_stock_numbered_template_name_changed')
    traces = histories()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 35
    keys = {fnv(path): path for path in (FILE_PATH, NUMBERED)}
    indexed = archive_members(IMAGE, stamp[0], {KEY, *keys}, budget)
    if indexed[KEY] != [OWNER]:
        raise ValueError('the_exact_original_sphere_instance_owner_changed')
    candidates = [{'logical_path': path, 'key': f'{key:016x}', 'indexed_owners': indexed[key]}
                  for key, path in keys.items()]
    selected = [row for row in candidates if row['indexed_owners']]
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(OWNER)) != OWNER_EXTENT:
            raise ValueError('the_exact_original_sphere_instance_range_changed')
        coverage = {run: member_coverage(archive, OWNER, TARGET, traces[run]) for run in (LOCK, THROW)}
        entry, payload, refusal = read_member(archive, OWNER, KEY, DECODED_BYTES)
        if (refusal or payload is None or entry != prior['exact_member']
                or not all(item and item['encoded_size'] == entry['encoded_bytes'] for item in coverage.values())):
            raise ValueError('the_exact_original_sphere_instance_member_changed')
        originals = original_components(payload, budget, prior['projection'])
        template = {'status': 'missing_or_ambiguous_declared_template_member'}
        expected_packs = {OWNER}
        if len(selected) == 1 and len(selected[0]['indexed_owners']) == 1:
            row, = selected
            pack, = row['indexed_owners']
            span = archive.packs.get(fnv(pack))
            if span is not None and 0 < span[1] <= PACK_LIMIT:
                archive.read_pack(pack, maximum_width=PACK_LIMIT)
                expected_packs.add(pack)
                coverage = {run: member_coverage(archive, pack, row['logical_path'], traces[run]) for run in (LOCK, THROW)}
                member, raw, refusal = read_member(archive, pack, int(row['key'], 16), TEMPLATE_LIMIT)
                template = {'status': refusal or 'exact_declared_template_decoded', 'logical_path': row['logical_path'],
                            'owner_span': list(span), 'member': member, 'complete_stock_encoded_member_coverage': coverage}
                if raw is not None:
                    try:
                        template['projection'] = declared_template(raw, budget, originals)
                    except ValueError as exc:
                        budget.check()
                        template.update(status='exact_template_projection_withheld', reason=str(exc))
            else:
                template = {'status': 'declared_template_owner_absent_or_outside_read_bound'}
        if (set(archive.opened) != expected_packs or archive.total_read != sum(archive.packs[fnv(p)][1] for p in expected_packs)
                or source_stamp(IMAGE) != stamp):
            raise ValueError('sphere_exact_owner_scope_or_stock_source_changed')
    literal = prior['projection']['template']['file_path']
    rebase = posixpath.relpath(FILE_PATH, posixpath.dirname(POCO_SCENE))
    if governed_link(POCO_SCENE, rebase) != FILE_PATH:
        raise ValueError('sphere_poco_relative_reference_candidate_changed')
    return {'kind': 'za_stock_spawner_sphere_declared_template_and_components', 'direct_instance_receipt_sha256': RECEIPT_SHA,
            'original_instance_components': originals, 'declared_template_candidates': candidates,
            'file_path_relocation': {'original_literal_resolves_from_poco': governed_link(POCO_SCENE, literal) == FILE_PATH,
                                     'poco_relative_candidate': rebase, 'fits_in_original_string': len(rebase) <= len(literal)},
            'declared_template': template, 'native_overlap_callback_verified': False, 'assets_emitted': False}


def self_test():
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    def collision(tag):
        b = Builder()
        root = b.table({0: ('B', 1), 1: ('p', 0)}, 2)
        body = b.table({0: ('B', tag), 1: ('p', 0)}, 2)
        b.ref(root, 1, body)
        sphere = b.table({0: ('12s', XYZ.pack(0., 0., 0.)), 1: ('f', 8.)}, 2)
        b.ref(body, 1, sphere)
        budget = _Budget()
        return component(COLLISION, memoryview(b.finish(root)), budget)['collision']

    placement_schema_pins()
    schema_check()
    assert fnv(NUMBERED) == NUMBERED_KEY
    assert collision(1) == {'status': 'typed_body_collision_sphere', 'collision_union_tag': 1,
                            'shape_union_tag': 1, 'local_center_is_identity': True, 'radius': 8.}
    assert collision(2) == {'status': 'sphere_shape_wire_withheld', 'shape_union_tag': 2}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
        print('Pinned schema, exact numbered key and typed sphere or other union checks passed.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
