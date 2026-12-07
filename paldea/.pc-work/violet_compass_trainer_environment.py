"""Check exact stock and Compass TrainerEnvironment data without opening scene files."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import _Budget, _Reader
from tools.compare_trinity_schemas import BASE_TYPES, Schema
from violet_compass_trainer_compat import (DATA_PATH as TRAINER_DATA, ID_NAMES, ROW_LIMIT, SCHEMA_PATH as TRAINER_SCHEMA,
                                           ZIP_SHA, donor, keyed_rows, original, reason, row_vector, signatures,
                                           trainer_layout)
from violet_scene_enrollment_attribution import PRIVATE, bounded, require


DATA_PATH = 'world/data/trainer/trenv/trenv_array.bin'
SCHEMA_PATH = DATA_PATH.removesuffix('.bin') + '.bfbs'
KEYS = {DATA_PATH: 0xfe34f6df1c110e7b, SCHEMA_PATH: 0xa691ca1c7bb13ded}
ZIP_MEMBER = 'romfs/' + DATA_PATH
ZIP_WIDTH, ZIP_CRC = 92_740, 0xc2933ef7
TRAINER_REPORT = PRIVATE / 'runs/paldea-violet-compass-trainer-compat-02/child.log'
TRAINER_REPORT_SHA = 'bec499955053c9de4904dd5ef3be9fa4763308362fe01f5fd7527b3f2e41ed00'
ROLE_WORDS = {
    'location_or_coordinate_name': ('position', 'placement', 'coordinate', 'location', 'map', 'area', 'spawn', 'point'),
    'trigger_or_condition_name': ('trigger', 'condition', 'event', 'script', 'flag', 'request', 'enable'),
    'presentation_name': ('environment', 'battlefield', 'bgm', 'music', 'background', 'camera', 'lighting',
                          'weather', 'motion', 'effect'),
}


def columns(fields):
    output, refs = [], []
    for name, field in fields.items():
        require(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}', name), 'compass_trenv_reflection_field_name_shape')
        token = name.casefold().replace('_', '')
        roles = [role for role, words in ROLE_WORDS.items() if any(word in token for word in words)]
        base, element = (field['type'][key] for key in ('base_type', 'element_type'))
        if token in (ID_NAMES - {'id'}) and base in (*range(3, 11), 13) and not field['deprecated'] and not field['offset64']:
            refs.append(field)
            roles.append('direct_trainer_id_name')
        output.append({'field': name, 'slot': field['id'], 'base_type': BASE_TYPES[base], 'element_type': BASE_TYPES[element],
                       'candidate_roles_by_name': roles})
    return output, refs


def env_rows(payload, schema, layout, budget):
    require(not schema.file_identifier or payload[4:8] == schema.file_identifier.encode('ascii'),
            'compass_trenv_file_identifier_mismatch')
    reader = _Reader(memoryview(payload), budget)
    locations = reader.root.vector(layout[0], ROW_LIMIT, required=True)
    require(0 < len(locations) == len(set(locations)), 'compass_trenv_empty_or_aliased_rows')
    rows = [reader.table(at) for at in locations]
    known = {field['id'] for field in layout[2].values()}
    require(all(not offset or slot in known for row in rows for slot, offset in enumerate(row.slots)),
            'compass_trenv_unknown_row_fields')
    present = Counter(slot for row in rows for slot, offset in enumerate(row.slots) if offset)
    return reader, locations, present


def inspect_environment(stock, supplied, schema, budget):
    layout = row_vector(schema)
    stock_reader, stock_rows, stock_presence = env_rows(stock, schema, layout, budget)
    supplied_reader, supplied_rows, supplied_presence = env_rows(supplied, schema, layout, budget)
    metadata, candidates = columns(layout[2])
    for column in metadata:
        slot = column['slot']
        column.update(stock_present_rows=stock_presence[slot], compass_present_rows=supplied_presence[slot])
    output = {'reflected_row_type': layout[1], 'vector_slot': layout[0], 'columns': metadata,
              'stock_rows': len(stock_rows), 'compass_rows': len(supplied_rows),
              'direct_trainer_id_role_candidate_count': len(candidates),
              'world_location_or_trigger_ownership_verified': False}
    try:
        left = signatures(schema, stock_reader, layout[1])
        right = signatures(schema, supplied_reader, layout[1])
        before = Counter(left(at) for at in stock_rows)
        after = Counter(right(at) for at in supplied_rows)
    except ValueError as error:
        output.update(status='reflected_row_inventory_only', refusal=reason(error))
    else:
        output.update(status='complete_reflected_environment_multisets_compared', identical_rows=(before & after).total(),
                      stock_only_rows=(before - after).total(), compass_only_rows=(after - before).total())
    return output, layout, candidates


def membership(refs, missing, trainers):
    matched = refs.keys() & trainers.keys()
    return {'distinct_id_references': len(refs), 'distinct_ids_present_in_trainer_data': len(matched),
            'reference_rows_matching_a_trainer_data_id': sum(len(refs[key]) for key in matched),
            'distinct_unmatched_id_references': len(refs) - len(matched), 'rows_without_reference': missing}


def join_trainers(stock_env, zip_env, schema, layout, field, budget):
    raw, _ = bounded(TRAINER_REPORT, 16 * 1024)
    require(sha256(raw).hexdigest() == TRAINER_REPORT_SHA, 'compass_trenv_trainer_id_receipt_digest_changed')
    proof = json.loads(raw)
    require(proof['comparison_status'] == 'shared_id_groups_compared_as_reflected_record_multisets'
            and proof['zip_sha256'] == ZIP_SHA and proof['payload_output_bytes'] == 0,
            'compass_trenv_prior_trainer_proof_changed')
    _, payloads = original(budget, proof['stock_member_provenance'])
    require(payloads is not None, 'compass_trenv_sealed_trainer_pair_unavailable')
    trainer_schema = Schema(payloads[TRAINER_SCHEMA])
    trainer = trainer_layout(trainer_schema)
    require((trainer[2]['id'], trainer[3]) == (proof['identity_slot'], proof['identity_evidence']),
            'compass_trenv_trainer_identity_field_changed')
    if any(field['type'][key] != trainer[2]['type'][key] for key in ('base_type', 'index_reference')):
        return {'status': 'direct_trainer_id_name_has_different_reflected_type'}
    result = {'status': 'same_typed_named_id_membership_checked', 'reference_slot': field['id'],
              'trainer_compatibility_receipt_sha256': TRAINER_REPORT_SHA}
    env_layout = layout[0], layout[1], field, 'named_trainer_id_reference'
    for role, tr_payload, env_payload in (('stock', payloads[TRAINER_DATA], stock_env), ('compass', donor(), zip_env)):
        _, keys, unkeyed = keyed_rows(tr_payload, trainer_schema, trainer, budget, grouped=True)
        require((len(keys), unkeyed) == (proof[f'{role}_distinct_ids'], proof[f'{role}_missing_id_rows']),
                'compass_trenv_trainer_id_population_changed')
        _, refs, missing = keyed_rows(env_payload, schema, env_layout, budget, grouped=True)
        result[role] = membership(refs, missing, keys)
    return result


def main():
    result = {'kind': 'compass_trainer_environment_compatibility', 'zip_sha256': ZIP_SHA, 'zip_member': ZIP_MEMBER,
              'runtime_delivery_or_placement_verified': False, 'payload_output_bytes': 0}
    budget = _Budget()
    budget.deadline = monotonic() + 45
    try:
        origin, stock = original(budget, keys=KEYS, data_limit=1 << 20)
        result['stock_member_provenance'] = origin
        if stock is None:
            result['status'] = 'exact_packed_trainer_environment_schema_or_member_unresolved'
        else:
            supplied = donor(ZIP_MEMBER, ZIP_WIDTH, ZIP_CRC)
            schema = Schema(stock[SCHEMA_PATH])
            report, layout, candidates = inspect_environment(stock[DATA_PATH], supplied, schema, budget)
            result.update(report)
            linked = {'status': 'no_unique_direct_trainer_id_named_field'}
            if len(candidates) == 1:
                try:
                    linked = join_trainers(stock[DATA_PATH], supplied, schema, layout, candidates[0], budget)
                except ValueError as error:
                    linked = {'status': 'trainer_id_join_withheld', 'reason': reason(error)}
            result['direct_trainer_id_reference'] = linked
    except (IndexError, KeyError, OSError, TypeError, ValueError) as error:
        result.update(status='withheld', reason=reason(error))
    print(json.dumps(result, allow_nan=False), flush=True)


def self_test():
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_compare_trinity_schemas import build_schema
    from test_trinity_resource_metadata import Builder

    schema = Schema(build_schema({'root': 'FixtureArray', 'enums': [], 'objects': [
        {'name': 'FixtureArray', 'fields': [{'name': 'values', 'id': 0, 'base': 14, 'element': 15, 'object': 'FixtureEnv'}]},
        {'name': 'FixtureEnv', 'fields': [{'name': 'id', 'id': 0, 'base': 7}, {'name': 'tr_id', 'id': 1, 'base': 7},
                                         {'name': 'battle_camera', 'id': 2, 'base': 5, 'integer': 3}]}]}))

    def fixture(camera):
        builder = Builder()
        root = builder.table({0: ('p', 0)}, 1)
        vector = builder.vector(1)
        builder.ref(root, 0, vector)
        item = builder.table({0: ('i', 99), 1: ('i', 7), 2: ('h', camera)}, 3)
        builder.entry(vector, 0, item)
        return builder.finish(root)

    result, layout, candidates = inspect_environment(fixture(3), fixture(4), schema, _Budget())
    assert result['identical_rows'] == 0 and result['stock_only_rows'] == result['compass_only_rows'] == 1
    field, = candidates
    assert field['id'] == 1 and result['columns'][0]['candidate_roles_by_name'] == []
    assert result['columns'][2]['candidate_roles_by_name'] == ['presentation_name']
    _, refs, missing = keyed_rows(fixture(3), schema, (layout[0], layout[1], field, 'fixture'), _Budget(), grouped=True)
    assert membership(refs, missing, {7: [10]})['reference_rows_matching_a_trainer_data_id'] == 1
    assert membership(refs, missing, {8: [10]})['distinct_unmatched_id_references'] == 1
    print('Synthetic environment counts, direct trainer-role choice, local presentation, and exact membership passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
