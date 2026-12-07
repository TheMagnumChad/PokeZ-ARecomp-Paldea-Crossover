"""Count changes in the exact Compass Board and MissionInfo progression fields."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import isfinite

import violet_compass_blueberry_mission_group_amounts as mission


base, original, source, reflected, envelopes, v2 = (mission.base, mission.original, mission.source,
                                                    mission.reflected, mission.envelopes, mission.v2)
BOARD_JOB = 'paldea-violet-compass-blueberry-board-bp-typed-01'
BOARD_SHA = 'c5bbc3fe3b01fd4f87e6363d2ab511487aecc61fdf72d296d57afa4d9bd8f9cd'
MISSION_JOB = 'paldea-violet-compass-blueberry-mission-group-amounts-01'
MISSION_SHA = '2e9af582ab36a48c1c7fba5c554b71f95060eab0509df0843e8ae6b6050e7cbe'
BOARD_FIELDS = {'club_type': (2, 3, 'ClubType'), 'lock_type': (3, 3, 'ClubRoomBoardLockType'),
                'locked_board': (4, 3, 'ClubRoomBoardInfoType'), 'once': (9, 2, None)}
MISSION_FIELDS = {'goal': (3, 5, 12, 'Short'), 'weight': (9, 11, 32, 'Float')}
BOARD_KEY, MISSION_KEY = ('name_label',), mission.CANDIDATES[1]
MISSION_UNCHANGED = tuple(name for name in mission.CANDIDATES[-1] if name not in MISSION_KEY)


def admission():
    extent, previous = base.admission()
    board = reflected.released(BOARD_JOB, BOARD_SHA)
    prior_mission = reflected.released(MISSION_JOB, MISSION_SHA)
    nested = reflected.released(mission.JOB, mission.RECEIPT)
    source.require(board['kind'] == 'violet_compass_blueberry_board_independent_typed' and board['table'] == v2.BOARD
                   and board['prior_typed_receipt_sha256'] == v2.RECEIPT and board['selected_key_fields'] == list(BOARD_KEY)
                   and (board['stock_rows'], board['compass_rows']) == (27, 27), 'The exact Board identity receipt changed')
    covering = {'stock_present_rows': 27, 'compass_present_rows': 27, 'stock_unique_keys': 27,
                'compass_unique_keys': 27, 'shared_keys': 27, 'stock_only_keys': 0, 'compass_only_keys': 0}
    source.require(board['candidate_key_coverage'] == [{'fields': list(BOARD_KEY), **covering},
                   {'fields': [*BOARD_KEY, 'info_type'], **covering}], 'The exact Board identity and info_type coverage changed')
    source.require(prior_mission['kind'] == 'violet_compass_blueberry_mission_group_amounts'
                   and prior_mission['prior_nested_receipt_sha256'] == mission.RECEIPT
                   and prior_mission['selected_full_unique_identity'] == list(MISSION_KEY)
                   and (prior_mission['stock_rows'], prior_mission['compass_rows']) == (64, 64)
                   and nested['kind'] == 'violet_compass_blueberry_board_independent_typed' and nested['table'] == v2.MISSION,
                   'The exact MissionInfo identity or inline reflection receipt changed')
    for coverage, columns in zip(prior_mission['candidate_key_coverage'][1:], mission.CANDIDATES[1:], strict=True):
        source.require(coverage['fields'] == list(columns)
                       and all(coverage[name] == 64 for name in ('stock_present_rows', 'compass_present_rows',
                               'stock_distinct_keys', 'compass_distinct_keys', 'shared_keys', 'shared_singleton_groups')),
                       'The proven MissionInfo triplet or extended singleton cover changed')
    mission.check_shape(nested['reflected_shape'])
    return extent, previous, board['reflected_shape'], nested['reflected_shape']


def board_selection(schema, wrapper, shape):
    current, selection = v2.layout(schema, v2.BOARD, wrapper)
    source.require(current == shape, 'The released Board reflection changed')
    fields = reflected.object_fields(schema, 'ClubRoomBoardInfo')
    values = {}
    for name, (slot, scalar, enum) in BOARD_FIELDS.items():
        field = v2.require_field(fields, name, slot, scalar)
        source.require(not field['optional'] and field['default_integer'] == 0
                       and current['reflected_fields'][name]['reflected_type'] == enum, 'A Board progression field declaration changed')
        values[name] = None, field
    return None, {name: selection[1][name] for name in BOARD_KEY}, (BOARD_KEY,), values


def mission_selection(schema, wrapper, shape):
    _, keys, _, _ = mission.selection(schema, wrapper, shape)
    fields = reflected.object_fields(schema, 'MissionInfo')
    values = {}
    for name, (slot, scalar, offset, tag) in MISSION_FIELDS.items():
        field = v2.require_field(fields, name, slot, scalar)
        declaration = shape['fields'][name]
        source.require(field['offset'] == offset and not field['optional'] and declaration['type'] == tag
                       and declaration['reflected_type'] is None, 'A MissionInfo goal or weight field declaration changed')
        values[name] = None, field
    return 0, {name: keys[name] for name in MISSION_KEY}, (MISSION_KEY,), values


def compare(stock, compass, keys, fields, expected):
    left, right = v2.groups(stock, keys), v2.groups(compass, keys)
    source.require(len(stock) == len(compass) == len(left) == len(right) == expected and left.keys() == right.keys(),
                   'The authenticated complete singleton identity changed')
    pairs = [(stock[left[key][0]][1], compass[right[key][0]][1]) for key in left]
    source.require(all(type(values[name]) in (int, float) and isfinite(values[name]) for pair in pairs for values in pair for name in fields),
                   'A projected progression scalar is absent or nonfinite')
    return {'verified_identity_fields': list(keys), 'matched_rows': expected,
            'changed_rows_by_field': {name: sum(old[name] != new[name] for old, new in pairs) for name in fields}}


def probe():
    deadline = STARTED + source.TIME_LIMIT
    extent, prior, board_shape, mission_shape = admission()
    before, zip_before = source.stamp(source.IMAGE), source.stamp(source.ZIP)
    source.require(before[0] == source.ROMFS_SIZE and zip_before[0] == source.ZIP_SIZE and monotonic() < deadline,
                   'The exact staged inputs or one-second deadline changed')
    budget = source._Budget()
    budget.deadline = deadline
    compass = original.donor()
    with source.IMAGE.open('rb') as stream:
        stock, hashes = original.stock(envelopes.Archive(source.IMAGE, stream, budget), extent)
    reports = {}
    for role, stem in original.ROOTS.items():
        data, schema_path = stem + '.bin', stem + '.bfbs'
        expected = prior[role]
        source.require((hashes[data], hashes[schema_path], sha256(compass[data]).hexdigest()) ==
                       (expected['stock_data_sha256'], expected['stock_schema_sha256'], expected['compass_data_sha256']),
                       'An exact decoded Board or MissionInfo input changed')
        schema = reflected.Schema(stock[schema_path])
        if role == v2.BOARD:
            selected = board_selection(schema, expected['reflected_shape'], board_shape)
            old, new = (v2.project(payload, schema, selected, v2.COUNTS[role], budget) for payload in (stock[data], compass[data]))
            verified = {'info_type': 0}
        else:
            selected = mission_selection(schema, expected['reflected_shape'], mission_shape)
            old, new = (base.mission_rows(payload, schema, mission_shape, selected, budget) for payload in (stock[data], compass[data]))
            verified = dict.fromkeys(MISSION_UNCHANGED, 0)
        _, _, (key,), fields = selected
        reports[role] = compare(old, new, key, fields, v2.COUNTS[role])
        reports[role]['unchanged_fields_verified_by_prior_extended_identity'] = verified
    source.require(source.stamp(source.IMAGE) == before and source.stamp(source.ZIP) == zip_before and monotonic() < deadline,
                   'An exact source changed or the one-second progression field proof expired')
    return {'kind': 'violet_compass_blueberry_progression_fields', 'prior_amount_receipts_sha256': {v2.BOARD: BOARD_SHA, v2.MISSION: MISSION_SHA},
            'tables': reports, 'runtime_progression_verified': False, 'raw_keys_labels_or_values_emitted': False}


def self_test():
    old = [({'key': 5}, {'goal': 1, 'weight': 1.0}), ({'key': 9}, {'goal': 2, 'weight': 2.0})]
    new = [({'key': 9}, {'goal': 4, 'weight': 2.0}), ({'key': 5}, {'goal': 1, 'weight': 0.0})]
    assert compare(old, new, ('key',), MISSION_FIELDS, 2)['changed_rows_by_field'] == {'goal': 1, 'weight': 1}
    invalid = (new[:1] * 2, [new[0], ({'key': 5}, {'goal': 1, 'weight': float('nan')})])
    for rows in invalid:
        try:
            compare(old, rows, ('key',), MISSION_FIELDS, 2)
        except ValueError:
            continue
        raise AssertionError('A duplicate identity or nonfinite scalar was admitted')
    v2.self_test()
    print('Count-only reordered pairing, duplicate identity refusal and finite scalar checks passed.')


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
        print(json.dumps({'board_receipt_sha256': BOARD_SHA, 'mission_receipt_sha256': MISSION_SHA}), flush=True)
    else:
        self_test()
