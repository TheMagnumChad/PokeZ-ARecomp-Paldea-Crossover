"""Trace the exact base template declared by the admitted stock sphere template."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))

from za_poco_stock_spawner_sphere import (
    HASHLIST, HASHLIST_SHA, NUMBERED as SPHERE_MEMBER, SPHERE, TEMPLATE_LIMIT, bounded_bytes, declared_template,
)
from za_poco_stock_wild_instance import governed_link, placement_schema_pins
from za_poco_stock_zone_contact_wire import schema_check
from za_poco_t1_field_activation_edges import (
    Archive, IMAGE, LOCK, THROW, _Budget, fnv, histories, index_paths, native_candidate, read_member,
    released_report, source_stamp,
)


PARENT_JOB = 'paldea-za-poco-stock-spawner-sphere-01'
PARENT_SHA = '80e2cdead3d31af02b8d45230d099b2b6c6b804a78f621cd5d8a93341e550b46'
PARENT_MEMBER_SHA = 'ebea9b4d3035092491abfff7209f4a26edad70b780351d5990ec0d44c6757620'
BASE = 'pokemon_spawner_base_object'
LITERAL = f'../{BASE}_/{BASE}.trsot'
PATH = f'world/ik_obj_template/field/pokemon_spawner/{BASE}_/{BASE}.trsot'
NUMBERED = PATH.removesuffix('.trsot') + '_0.trsot'
NUMBERED_KEY = 0x4a1ff221a9f1901b
PARENT_PATHS = {'OuterPlayerTrigger', 'SpawnRange'}


def exact_base(parent):
    template = parent['declared_template']
    if (parent['kind'] != 'za_stock_spawner_sphere_declared_template_and_components'
            or template['status'] != 'exact_declared_template_decoded' or template['logical_path'] != SPHERE_MEMBER
            or template['member']['decoded_sha256'] != PARENT_MEMBER_SHA
            or not all(template['complete_stock_encoded_member_coverage'].get(run) for run in (LOCK, THROW))):
        raise ValueError('exact_sphere_template_authority_changed')
    root, = (row for row in template['projection']['typed_nodes']
             if row['type'] == 'trinity_ObjectTemplate' and row['name'] == SPHERE and row['parent_scene_object_name'] is None)
    literal = root['declared_template_path']
    if literal != LITERAL or governed_link(SPHERE_MEMBER, literal) != PATH or fnv(NUMBERED) != NUMBERED_KEY:
        raise ValueError('exact_declared_stock_spawner_base_path_changed')
    return PATH


def both_covered(row):
    return row['status'] == 'native_member_covered' and all(
        row['complete_encoded_member_coverage'].get(run) for run in (LOCK, THROW))


def proximity_roles(projection):
    return [{'type': row['type'], 'name': row.get('name'), 'declared_parent': row['parent_scene_object_name'],
             'payload_sha256': row['payload_sha256']}
            for row in projection['typed_nodes']
            if row.get('name') in PARENT_PATHS or row['parent_scene_object_name'] in PARENT_PATHS]


def probe():
    parent = released_report(PARENT_JOB, PARENT_SHA)
    base = exact_base(parent)
    paths = base, NUMBERED
    names = bounded_bytes(HASHLIST, 16 << 20)
    if (sha256(names).hexdigest() != HASHLIST_SHA
            or f'0x{NUMBERED_KEY:016X} {NUMBERED}'.encode('ascii') not in names.splitlines()):
        raise ValueError('exact_stock_spawner_base_numbered_catalogue_changed')
    placement_schema_pins()
    schema_check()
    reads, stamp, budget = histories(), source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 25
    index, owners = index_paths(paths, stamp, budget)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        candidates = [native_candidate(path, index[fnv(path)], archive, reads) for path in paths]
        covered = [row for row in candidates if both_covered(row)]
        result = {'status': 'no_unique_base_template_covered_in_both_stock_traces', 'decoded_member': None}
        if (len(covered) == 1 and sum(row['status'] == 'native_member_covered' for row in candidates) == 1
                and all(row['status'] != 'exact_indexed_owner_exceeds_read_bound' for row in candidates)):
            row, = covered
            member, payload, refusal = read_member(archive, row['owner'], int(row['member_key'], 16), TEMPLATE_LIMIT)
            if refusal is not None:
                result['status'] = refusal
            else:
                result.update(status='exact_base_template_decoded', decoded_member=member)
                try:
                    projection = declared_template(payload, budget, parent['original_instance_components'])
                    result.update(projection=projection, proximity_component_paths=proximity_roles(projection))
                except ValueError as exc:
                    budget.check()
                    result.update(status='exact_base_template_projection_withheld', reason=str(exc))
        if set(archive.opened) - owners or source_stamp(IMAGE) != stamp:
            raise ValueError('exact_stock_spawner_base_scope_or_source_changed')
    return {'kind': 'za_stock_spawner_base_template', 'parent_sphere_receipt_sha256': PARENT_SHA,
            'declared_base_path': base, 'candidates': candidates, **result,
            'native_proximity_callback_verified': False, 'assets_emitted': False}


def self_test():
    assert governed_link(SPHERE_MEMBER, LITERAL) == PATH and fnv(NUMBERED) == NUMBERED_KEY
    assert governed_link(SPHERE_MEMBER, '../../../../../invalid.trsot') is None
    one = {'status': 'native_member_covered', 'complete_encoded_member_coverage': {LOCK: True}}
    assert not both_covered(one)
    assert both_covered(one | {'complete_encoded_member_coverage': {LOCK: True, THROW: True}})
    rows = [{'type': 'trinity_CollisionComponent', 'payload_sha256': 'fixture', 'parent_scene_object_name': 'OuterPlayerTrigger'},
            {'type': 'trinity_CollisionComponent', 'payload_sha256': 'fixture', 'parent_scene_object_name': 'Unrelated'}]
    assert [row['declared_parent'] for row in proximity_roles({'typed_nodes': rows})] == ['OuterPlayerTrigger']


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
        print('Exact relative base path, both-trace coverage and proximity ancestry checks passed.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
