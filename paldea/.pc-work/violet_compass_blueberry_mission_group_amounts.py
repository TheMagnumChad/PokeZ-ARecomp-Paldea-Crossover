"""Compare exact Compass MissionInfo reward and reload BP by admitted structural identity."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from collections import Counter
import json

import violet_compass_blueberry_board_typed_retry as base


original, source, reflected, envelopes, v2 = base.original, base.source, base.reflected, base.envelopes, base.v2
JOB = 'paldea-violet-compass-blueberry-mission-nested-typed-01'
RECEIPT = 'd5da76cb5d9ef0ae938e9a10f505ec0d84a1fa146b94e8aef612c407736aab82'
PROFILE = 'eb44b7cf11adadf596dabcfbe3e866cf91aa4c846a304162c85cc5d5492c6c6d'
AMOUNTS = ('reward_bp', 'reload_bp')
CANDIDATES = (('mission_id',),
              ('mission_id', 'mission_category', 'mission_type'),
              ('mission_id', 'mission_category', 'mission_type', 'mission_grade', 'difficulty', 'mission_release_type'))
FIELDS = {
    'mission_category': (0, 3, 0, 'Byte', 'MissionCategory'),
    'mission_type': (1, 7, 4, 'Int', 'MissionType'),
    'mission_id': (2, 7, 8, 'Int', None),
    'reward_bp': (4, 7, 16, 'Int', None),
    'reload_bp': (5, 7, 20, 'Int', None),
    'mission_release_type': (6, 7, 24, 'Int', 'MissionReleaseType'),
    'mission_grade': (7, 3, 28, 'Byte', 'MissionGrade'),
    'difficulty': (8, 3, 29, 'Byte', 'MissionDifficulty'),
}


def check_shape(shape):
    source.require((shape['object_type'], shape['object_ordinal'], shape['storage'], shape['inline_byte_width'],
                    shape['inline_alignment']) == ('MissionInfo', 0, 'inline_struct', 36, 4),
                   'The exact inline MissionInfo struct declaration changed')
    for name, (slot, _, offset, scalar, enum) in FIELDS.items():
        field = shape['fields'][name]
        source.require((field['slot'], shape['struct_member_offsets'][name], field['type'], field['reflected_type'],
                        field['active'], field['optional'], field['key']) == (slot, offset, scalar, enum, True, False, False),
                       'An exact structural identity or amount field declaration changed')


def admission():
    extent, tables = base.admission()
    job = source.PRIVATE / 'runs' / JOB
    source.metadata(job / 'profile.json', PROFILE)
    report = reflected.released(JOB, RECEIPT)
    source.require((report['kind'], report['table'], report['prior_typed_receipt_sha256'],
                    report['stock_rows'], report['compass_rows'], report['selected_key_fields'],
                    report['keyed_amount_comparison']) ==
                   ('violet_compass_blueberry_board_independent_typed', v2.MISSION, v2.RECEIPT, 64, 64, None, None)
                   and report['candidate_key_coverage'] == [{'fields': ['mission_id'], 'stock_present_rows': 64,
                       'compass_present_rows': 64, 'stock_unique_keys': 9, 'compass_unique_keys': 9,
                       'shared_keys': 9, 'stock_only_keys': 0, 'compass_only_keys': 0}],
                   'The exact released MissionInfo identity coverage changed')
    shape = report['reflected_shape']
    check_shape(shape)
    return extent, tables[v2.MISSION], shape


def selection(schema, wrapper, prior_shape):
    shape, _ = base.mission_layout(schema, wrapper)
    source.require(shape == prior_shape, 'The current reflected MissionInfo structure disagrees with the released proof')
    fields = reflected.object_fields(schema, 'MissionInfo')
    selected = {}
    for name, (slot, scalar, offset, _, _) in FIELDS.items():
        field = v2.require_field(fields, name, slot, scalar)
        source.require(field['offset'] == offset, 'A selected exact inline MissionInfo offset changed')
        selected[name] = field
    return 0, {name: selected[name] for name in CANDIDATES[-1]}, CANDIDATES, {name: (None, selected[name]) for name in AMOUNTS}


def amount_groups(stock, compass, left, right, shared, name):
    unchanged = stock_unmatched = compass_unmatched = 0
    for key in shared:
        old = Counter(stock[index][1][name] for index in left[key])
        new = Counter(compass[index][1][name] for index in right[key])
        unchanged += old == new
        stock_unmatched += (old - new).total()
        compass_unmatched += (new - old).total()
    return {'unchanged_shared_groups': unchanged, 'changed_shared_groups': len(shared) - unchanged,
            'unmatched_stock_amount_occurrences_in_shared_groups': stock_unmatched,
            'unmatched_compass_amount_occurrences_in_shared_groups': compass_unmatched}


def compare(stock, compass):
    source.require(all(type(values[name]) is int for rows in (stock, compass) for _, values in rows for name in AMOUNTS),
                   'An exact inline MissionInfo amount is absent or noninteger')
    coverage, grouped, paired_fields, pairs = [], [], None, None
    for columns in CANDIDATES:
        left, right = v2.groups(stock, columns), v2.groups(compass, columns)
        shared = left.keys() & right.keys()
        coverage.append({'fields': list(columns), 'stock_present_rows': sum(map(len, left.values())),
                         'compass_present_rows': sum(map(len, right.values())), 'stock_distinct_keys': len(left),
                         'compass_distinct_keys': len(right), 'shared_keys': len(shared),
                         'stock_only_keys': len(left.keys() - right.keys()), 'compass_only_keys': len(right.keys() - left.keys()),
                         'stock_multirow_groups': sum(len(rows) > 1 for rows in left.values()),
                         'compass_multirow_groups': sum(len(rows) > 1 for rows in right.values()),
                         'shared_singleton_groups': sum(len(left[key]) == len(right[key]) == 1 for key in shared)})
        grouped.append({'fields': list(columns), 'shared_groups': len(shared),
                        'shared_groups_with_changed_row_count': sum(len(left[key]) != len(right[key]) for key in shared),
                        'amount_multisets': {name: amount_groups(stock, compass, left, right, shared, name) for name in AMOUNTS}})
        if paired_fields is None and len(shared) == len(left) == len(right) == len(stock) == len(compass) and shared:
            paired_fields = list(columns)
            pairs = [(stock[left[key][0]][1], compass[right[key][0]][1]) for key in shared]
    row_counts = None
    if pairs is not None:
        row_counts = {name: {'decreased': sum(new[name] < old[name] for old, new in pairs),
                             'unchanged': sum(new[name] == old[name] for old, new in pairs),
                             'increased': sum(new[name] > old[name] for old, new in pairs)} for name in AMOUNTS}
    return {'candidate_key_coverage': coverage, 'shared_group_amount_multisets': grouped,
            'selected_full_unique_identity': paired_fields, 'row_paired_amount_counts': row_counts}


def probe():
    deadline = STARTED + source.TIME_LIMIT
    extent, prior, prior_shape = admission()
    stem = original.ROOTS[v2.MISSION]
    data, schema_path = stem + '.bin', stem + '.bfbs'
    before, zip_before = source.stamp(source.IMAGE), source.stamp(source.ZIP)
    source.require(before[0] == source.ROMFS_SIZE and zip_before[0] == source.ZIP_SIZE and monotonic() < deadline,
                   'The exact staged original inputs or one-second deadline changed')
    budget = source._Budget()
    budget.deadline = deadline
    compass = base.donor(data, prior['compass_data_sha256'])
    with source.IMAGE.open('rb') as stream:
        parts = base.stock(envelopes.Archive(source.IMAGE, stream, budget), extent, (data, schema_path), prior)
    schema = reflected.Schema(parts[schema_path])
    selected = selection(schema, prior['reflected_shape'], prior_shape)
    stock_rows, compass_rows = (base.mission_rows(raw, schema, prior_shape, selected, budget) for raw in (parts[data], compass))
    result = compare(stock_rows, compass_rows)
    source.require(source.stamp(source.IMAGE) == before and source.stamp(source.ZIP) == zip_before and monotonic() < deadline,
                   'An exact source changed or the one-second MissionInfo proof expired')
    return {'kind': 'violet_compass_blueberry_mission_group_amounts', 'prior_nested_receipt_sha256': RECEIPT,
            'stock_rows': len(stock_rows), 'compass_rows': len(compass_rows), **result,
            'runtime_mission_selection_or_bp_verified': False, 'raw_records_keys_or_amounts_emitted': False}


def self_test():
    def row(mission, grade, reward, reload):
        identity = dict.fromkeys(CANDIDATES[-1], 0)
        identity.update(mission_id=mission, mission_grade=grade)
        return identity, {'reward_bp': reward, 'reload_bp': reload}

    stock = [row(1, 0, 10, 1), row(1, 0, 20, 2), row(2, 0, 30, 3)]
    compass = [row(1, 0, 20, 1), row(1, 0, 10, 5), row(2, 0, 40, 3)]
    duplicate = compare(stock, compass)
    assert duplicate['selected_full_unique_identity'] is None and duplicate['row_paired_amount_counts'] is None
    assert duplicate['candidate_key_coverage'][-1]['stock_multirow_groups'] == 1
    groups = duplicate['shared_group_amount_multisets'][-1]['amount_multisets']
    assert groups['reward_bp'] == groups['reload_bp'] == {'unchanged_shared_groups': 1, 'changed_shared_groups': 1,
        'unmatched_stock_amount_occurrences_in_shared_groups': 1, 'unmatched_compass_amount_occurrences_in_shared_groups': 1}

    stock[1] = row(1, 1, 20, 2)
    compass[0] = row(1, 1, 20, 1)
    paired = compare(stock, compass)
    assert paired['selected_full_unique_identity'] == list(CANDIDATES[-1])
    assert paired['row_paired_amount_counts'] == {'reward_bp': {'decreased': 0, 'unchanged': 2, 'increased': 1},
                                                 'reload_bp': {'decreased': 1, 'unchanged': 1, 'increased': 1}}
    compass[2] = row(3, 0, 40, 3)
    partial = compare(stock, compass)
    assert partial['selected_full_unique_identity'] is None and partial['candidate_key_coverage'][-1]['stock_only_keys'] == 1
    print('MissionInfo duplicate multisets, exact unique pairing, and partial-key coverage passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--check-inputs', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe()), flush=True)
    elif args.check_inputs:
        admission()
        print(json.dumps({'prior_nested_receipt_sha256': RECEIPT, 'released_profile_sha256': PROFILE}), flush=True)
    else:
        self_test()
