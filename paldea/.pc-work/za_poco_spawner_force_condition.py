"""Compare the exact stock condition with other original spawner rows."""

from argparse import ArgumentParser
from collections import Counter
import json
from time import monotonic

from za_poco_spawner_activation_condition import (
    Archive, DIRECTORY_SHA, IMAGE, OWNER, PRIVATE, SPAN, SPAWNER_PATH, SPAWNER_SCHEMA, SPAWNER_SHA, _Budget,
    Schema, archive_members, exact_report, fnv, ids, members_of, object_fields, object_type, project_condition,
    reflected_member, source_stamp, text,
)
from za_poco_encounter_row import PATH as ENCOUNTER_PATH, DATA_SHA as ENCOUNTER_SHA, SCHEMA_SHA as ENCOUNTER_SCHEMA, number
from za_poco_spawner_row import STOCK_SPAWNERS, stock_encounter_ids


REPORT = PRIVATE / 'runs/paldea-za-poco-spawner-activation-condition-01/child.log'
REPORT_SHA = 'ceb0aa3210a88b6240e301799a6e2b78c4202b94cfae32f191671eda69d2951f'
TOKEN = 'force_condition'
TEMPLATE = (1, 104)


def predicate_roles(schema, condition):
    wrapper = object_type(schema, condition, 14, 15)
    fields = object_fields(schema, wrapper)
    element = fields['element']
    inner = object_fields(schema, object_type(schema, element, 14, 15))
    param = inner['param']
    leaf = object_fields(schema, object_type(schema, param, 14, 15))
    if (set(fields) != {'element'} or set(inner) != {'param'} or set(leaf) != {'condition', 'op', 'param'}
            or (element['id'], param['id'], leaf['condition']['id'], leaf['op']['id'], leaf['param']['id']) != (0, 0, 0, 1, 2)
            or (leaf['condition']['type']['base_type'], leaf['op']['type']['base_type'], leaf['op']['default_integer'],
                leaf['param']['type']['base_type']) != (13, 7, 0, 14)):
        raise ValueError('poco_force_condition_reflected_record_changed')
    return wrapper, element, param, leaf


def condition_signature(row, condition, element, param, leaf):
    wrappers = ids(row, condition, 16)
    elements = [ids(item, element, 16) for item in wrappers]
    params = [[ids(item, param, 32) for item in group] for group in elements]
    count = sum(len(lanes) for group in params for lanes in group)
    force = []
    for group in params:
        for lanes in group:
            for item in lanes:
                field = leaf['condition']
                if stored_text(item, field) == TOKEN:
                    force.append((number(item, leaf['op'], 7, 'i'), item.field(leaf['op']['id'], 4) is not None,
                                  item.field(leaf['param']['id'], 4) is not None))
    singleton = len(wrappers) == 1 and len(elements[0]) == 1 and len(params[0][0]) == 1
    return classify(count, singleton, force)


def stored_text(row, field):
    at = row.pointer(field['id'])
    if at is None:
        return None
    if row.reader.unpack('I', at):
        return text(row, field)
    if row.reader.unpack('B', at + 4) != 0:
        raise ValueError('poco_force_condition_empty_string_terminator_changed')
    return ''


def classify(count, singleton, force):
    if singleton and force == [(0, False, False)]:
        return 'exact_default_force_only'
    if singleton and force == [(0, True, False)]:
        return 'explicit_zero_force_only'
    if force:
        return 'force_with_different_structure_or_predicates'
    return 'other_predicate' if count else 'no_predicate_leaves'


def probe():
    prior = exact_report(REPORT, REPORT_SHA)
    if (prior['kind'], prior['prior_scene_token_receipt_sha256'], prior['native_activation_or_global_eligibility_verified']) != (
            'za_poco_stock_spawner_activation_condition', DIRECTORY_SHA, False):
        raise ValueError('poco_force_condition_prior_authority_changed')
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 25
    keys = {fnv(path + suffix): [OWNER] for path in (SPAWNER_PATH, ENCOUNTER_PATH) for suffix in ('.bin', '.bfbs')}
    if len(keys) != 4 or archive_members(IMAGE, before[0], keys, budget) != keys:
        raise ValueError('poco_force_condition_exact_stock_table_owners_changed')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(OWNER)) != SPAN:
            raise ValueError('poco_force_condition_exact_source_interval_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        data = reflected_member(archive, SPAWNER_PATH + '.bin', SPAWNER_SHA)
        schema = Schema(reflected_member(archive, SPAWNER_PATH + '.bfbs', SPAWNER_SCHEMA))
        encounters = reflected_member(archive, ENCOUNTER_PATH + '.bin', ENCOUNTER_SHA)
        encounter_schema = Schema(reflected_member(archive, ENCOUNTER_PATH + '.bfbs', ENCOUNTER_SCHEMA))
    birds = stock_encounter_ids(encounters, encounter_schema, budget)
    _, _, _, _, fields, _, groups = members_of(data, schema, budget)
    condition, links, objects = (fields[name] for name in ('activationCondition', 'encountDataInfoList', 'appearanceSpawnerObjectInfoList'))
    wrapper, element, param, leaf = predicate_roles(schema, condition)
    only, = ids(groups[TEMPLATE[0]][TEMPLATE[1]], condition, 1)
    if project_condition(schema, only, wrapper) != prior['stock_condition_reflected_tree']:
        raise ValueError('poco_force_condition_exact_stock_condition_changed')
    link_fields = object_fields(schema, object_type(schema, links, 14, 15))
    appearance_fields = object_fields(schema, object_type(schema, objects, 14, 15))
    overall, fletchling = Counter(), Counter()
    fletchling_types, names = set(), set()
    for group in groups:
        for row in group:
            tag = condition_signature(row, condition, element, param, leaf)
            overall[tag] += 1
            if any(text(link, link_fields['encountDataId']) in birds and number(link, link_fields['weight'], 7, 'i') > 0
                   for link in ids(row, links, 1024)):
                fletchling[tag] += 1
                for item in ids(row, objects, 64):
                    names.add(text(item, appearance_fields['objectName']))
                    path = stored_text(item, appearance_fields['createScenePath'])
                    if path:
                        fletchling_types.add(path)
    if (set(archive.opened) != {OWNER} or archive.total_read != SPAN[1] or source_stamp(IMAGE) != before
            or sum(overall.values()) != STOCK_SPAWNERS or len(names) != 132):
        raise ValueError('poco_force_condition_exact_original_counts_or_source_changed')
    return {'kind': 'za_stock_spawner_force_condition_prevalence', 'activation_receipt_sha256': REPORT_SHA,
            'original_spawner_rows': sum(overall.values()), 'all_rows_by_condition_shape': dict(overall),
            'fletchling_positive_rows': sum(fletchling.values()), 'fletchling_rows_by_condition_shape': dict(fletchling),
            'distinct_original_fletchling_object_names': len(names),
            'distinct_original_fletchling_create_scene_literals': len(fletchling_types),
            'native_predicate_truth_or_scene_registration_verified': False}


def self_test():
    assert classify(1, True, [(0, False, False)]) == 'exact_default_force_only'
    assert classify(1, True, [(0, True, False)]) == 'explicit_zero_force_only'
    assert classify(2, False, [(0, False, False)]) == 'force_with_different_structure_or_predicates'
    assert classify(1, True, [(0, False, True)]) == 'force_with_different_structure_or_predicates'
    assert classify(1, True, []) == 'other_predicate' and classify(0, False, []) == 'no_predicate_leaves'
    print('Default, explicitly stored zero, parameterized and mixed cases remained distinct.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
