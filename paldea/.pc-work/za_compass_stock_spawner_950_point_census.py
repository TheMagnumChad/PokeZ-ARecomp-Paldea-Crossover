"""Census two exact three-digit point names in the already-proved numbered scene."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from types import FunctionType

sys.path.insert(0, str(Path(__file__).resolve().parent))
import za_compass_stock_spawner_950_scene as stock


JOB = 'paldea-za-compass-stock-spawner-950-scene-01'
RECEIPT = '24f6d4c40fa860b3b31fe70b86c7da9de81c55883c9c064594f1109fe90008d7'
SOURCE = 'e7f0e3dd4b58b9a3e00886b4afdb7b897181cc2229db328b1827dac4dbc09589'
ROOT = 52
POINTS = tuple(f'{stock.TARGET_NAME}_pt{index:03d}' for index in (1, 2))
EXACT_POINTS = re.compile('|'.join(map(re.escape, POINTS)))
POINT_KEY = 'target_named_point_candidates_across_scene'


def admission():
    raw = stock.bounded_bytes(Path(stock.__file__).resolve(), 32 << 10)
    stock.require(sha256(raw).hexdigest() == SOURCE, 'The released full typed scene projector changed')
    prior = stock.released(JOB, RECEIPT)
    control, types = stock.admission()
    details = prior['target_template']['typed_descendant_records']
    by_path = {tuple(row['child_path']): row for row in details}
    peers = [by_path[(2, index)] for index in (1, 2)]
    stock.require(prior['kind'] == 'za_compass_stock_spawner_950_numbered_scene_join'
                  and prior['exact_numbered_scene'] == stock.MEMBER_PATH
                  and prior['exact_member_sha256'] == stock.MEMBER['decoded_sha256']
                  and prior['original_direct_roots'] == stock.ROOT_COUNT and prior['original_root_types'] == types
                  and prior['rooted_node_visits'] == 6234 and prior['unreadable_typed_name_records'] == 0
                  and prior['exact_target_typed_name_witnesses'] ==
                      [{'root_ordinal': ROOT, 'is_scene_root': True, 'type': stock.TEMPLATE}]
                  and prior['unique_exact_target_root_template'] is prior['control_root33_and_children_reproduced'] is True
                  and not prior[POINT_KEY] and all(stock.POINT.fullmatch(name) is None for name in POINTS)
                  and by_path[(2,)]['typed_local_record']['name'] == 'SpawnRange'
                  and tuple(row['typed_local_record']['name'] for row in peers) == POINTS
                  and all(row['type'] == stock.SCENE_OBJECT and row['direct_child_count'] == 0 for row in peers),
                  'The exact typed nested point or prior narrower census evidence changed')
    return prior, control, types, peers


def census_projectors():
    # Keep the released graph and parsing checks, with exact literals in this child's local namespace.
    scope = dict(vars(stock), POINT=EXACT_POINTS)
    for key in ('named_nodes', 'project'):
        scope[key] = FunctionType(scope[key].__code__, scope)
    return scope


def probe():
    prior, control, types, peers = admission()
    helpers, census = stock.control_helpers(), census_projectors()
    budget = stock._Budget()
    budget.deadline = STARTED + .85
    budget.check()
    stamp = stock.source_stamp(stock.IMAGE)
    with stock.IMAGE.open('rb') as stream:
        archive = stock.Archive(stock.IMAGE, stream, budget)
        stock.require(archive.packs.get(stock.fnv(stock.OWNER)) == stock.EXTENT, 'The exact numbered owner changed')
        archive.read_pack(stock.OWNER, maximum_width=stock.EXTENT[1])
        record, payload, reason = stock.read_member(archive, stock.OWNER, stock.KEY, stock.MEMBER['decoded_size_declared'])
        stock.require(not reason and record == stock.MEMBER and len(payload) == stock.MEMBER['decoded_size_declared'],
                      'The exact numbered scene member changed')
        report = census['project'](payload, budget, helpers, control, types)
        stock.require(set(archive.opened) == {stock.OWNER} and archive.total_read == stock.EXTENT[1]
                      and stock.source_stamp(stock.IMAGE) == stamp, 'The bounded original scene owner scope changed')
    occurrences = report.pop(POINT_KEY)
    stock.require(all(value == prior[key] for key, value in json.loads(json.dumps(report)).items()),
                  'An unrelated field from the exact original scene graph changed')
    findings = {}
    for name, peer in zip(POINTS, peers, strict=True):
        rows = [row for row in occurrences if row['name'] == name]
        matched = rows == [{'name': name, 'root_ordinal': ROOT, 'type': stock.SCENE_OBJECT, 'is_scene_root': False,
                            'scene_object_translation': peer['typed_local_record']['stored_srt']['translation']}]
        findings[name] = {'census_count': len(rows), 'root_ordinals': sorted({row['root_ordinal'] for row in rows}),
                          'unique_exact_bound_descendant': matched,
                          'verified_child_path': peer['child_path'] if matched else None}
    budget.check()
    return {'kind': 'za_compass_stock_spawner_950_exact_three_digit_point_census',
            'prior_scene_child_sha256': RECEIPT, 'exact_member_sha256': stock.MEMBER['decoded_sha256'],
            'original_roots': report['original_direct_roots'], 'rooted_node_visits': report['rooted_node_visits'],
            'exact_450_root_control_reproduced': report['control_root33_and_children_reproduced'],
            'prior_two_digit_filter_covers_exact_names': False, 'exact_point_name_census': findings,
            'native_instchild_or_group_source_owner_verified': False, 'game_payload_output_bytes': 0}


def self_test():
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    admission()
    names = (*POINTS, stock.TARGET_NAME + '_pt01', stock.TARGET_NAME + '_pt003', POINTS[0])
    builder = Builder()
    root = builder.table({4: ('p', 0)}, 5)
    roots = builder.vector(len(names))
    builder.ref(root, 4, roots)
    for index, name in enumerate(names):
        node = builder.table({0: ('p', 0), 1: ('p', 0)}, 3)
        builder.entry(roots, index, node)
        builder.ref(node, 0, builder.raw_string(stock.SCENE_OBJECT.encode()))
        body = Builder()
        item = body.table({0: ('p', 0)}, 1)
        body.ref(item, 0, body.raw_string(name.encode()))
        builder.ref(node, 1, builder.blob(body.finish(item)))
    reader = stock._Reader(memoryview(builder.finish(root)), stock._Budget())
    roots = reader.root.vector(4, len(names), required=True)
    _, _, points, visits, unreadable = census_projectors()['named_nodes'](reader, roots, stock.control_helpers())
    stock.require([row['name'] for row in points] == [*POINTS, POINTS[0]] and visits == len(names) and not unreadable,
                  'Exact three-digit selection, exclusion or duplicate retention failed')
    print('Released pins, exact three-digit matching, unrelated names and duplicate retention passed.', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
