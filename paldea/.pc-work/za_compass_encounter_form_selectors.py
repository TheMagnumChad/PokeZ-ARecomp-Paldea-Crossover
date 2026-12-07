"""Compare typed native encounter selector observations across exact form and stock cohorts."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_za_wild_spawn_tables import Archive, IMAGE, OWNER, SPAN, _Budget, fnv, number, records, source_stamp
from violet_encounter_named_selectors import SCALAR, declaration, field_value
from violet_poco_encounter_policy import read_state_filter
from violet_scene_enrollment_attribution import require
from za_compass_encounter_field_portability import CANONICAL, DATA_SHA, PATH, SCHEMA_SHA, STOCK_COUNTS
from za_native_hotel_saved_pose_compare import released_report


AUDIT_JOB = 'paldea-za-compass-encounter-field-portability-01'
AUDIT_SHA = '1782a38d8b93fc007c1be2ae35a4bb7ab43f629361d0a8507194910a7b12a137'
COUNTS = {661: 18, 664: 12, 666: 14}
GROUPS = ('661_0', '664_18', '666_18', '664_other', '666_other')


def observe(row, schema, field, declared_default):
    kind = field['type']['base_type']
    if kind in SCALAR:
        result = field_value(row, field)
        return {'stored': result['stored'], 'value': result['value'] if result['stored'] else declared_default,
                'exact_typed_value': result['value_verified']}
    if row.field(field['id'], 1) is None:
        return {'stored': False, 'value': None, 'exact_typed_value': True}
    if kind == 15:
        result = read_state_filter(row, field, schema)
        values = result['value']
        typed = result['value_verified'] and not any(isinstance(item, dict) and item['value'] is None
                                                    for item in values.values())
        return {'stored': True, 'value': values, 'exact_typed_value': typed}
    if kind == 14:
        at = row.pointer(field['id'], required=True)
        count = row.reader.unpack('I', at)
        require(count <= 128, 'compass_form_selector_vector_count_outside_scope')
        return {'stored': True, 'declared_vector_count': count, 'exact_typed_value': False}
    return {'stored': True, 'value': None, 'exact_typed_value': False}


def aggregate(observations):
    counts = Counter(json.dumps(row, sort_keys=True, allow_nan=False) for row in observations)
    return [{'observation': json.loads(key), 'count': count} for key, count in sorted(counts.items())]


def shared_exact_value(groups):
    controls = [groups[key] for key in GROUPS[:3]]
    return (all(len(group) == 1 and group[0]['observation']['exact_typed_value'] for group in controls)
            and len({json.dumps(group[0]['observation'], sort_keys=True) for group in controls}) == 1)


def project(schema, fields, rows, prior):
    groups = {key: [] for key in GROUPS}
    counts = Counter()
    for row in rows:
        species = number(row, fields['devNo'], 7, 'i')
        if species not in COUNTS:
            continue
        counts[species] += 1
        form = number(row, fields['formNo'], 7, 'i')
        group = f'{species}_{form}'
        if group not in groups:
            require(species != 661, 'compass_form_selector_positive_fletchling_form_changed')
            group = f'{species}_other'
        groups[group].append(row)
    require(counts == COUNTS, 'compass_form_selector_stock_cohort_counts_changed')
    past = {row['name']: row for row in prior['fields']}
    desc = prior['native_row_type']
    descriptors = {field['field']: field for field in declaration(schema, desc)['fields']}
    require(fields.keys() == past.keys() == descriptors.keys()
            and all(descriptors[name]['slot'] == past[name]['slot'] == field['id'] for name, field in fields.items()),
            'compass_form_selector_schema_authorities_changed')
    results = []
    for name, field in fields.items():
        if name in CANONICAL:
            continue
        declared_default = past[name]['declared_scalar_default']
        observations = {group: aggregate(observe(row, schema, field, declared_default) for row in candidates)
                        for group, candidates in groups.items()}
        descriptor = dict(descriptors[name], declared_scalar_default=declared_default,
                          required=field['required'], optional=field['optional'])
        target = descriptor['referenced_type']
        if target in schema.objects:
            descriptor['direct_object_fields'] = declaration(schema, target)['fields']
            descriptor['object_is_inline_struct'] = schema.objects[target]['is_struct']
        results.append({'descriptor': descriptor, 'observations_by_cohort': observations,
                        'same_single_verified_observation_in_exact_forms_and_fletchling': shared_exact_value(observations)})
    return {'cohort_rows': {group: len(candidates) for group, candidates in groups.items()}, 'fields': results,
            'boot_requirements_or_portability_verified': False, 'native_candidate_written': False}


def main():
    budget = _Budget()
    budget.deadline = monotonic() + 0.85
    prior = released_report(AUDIT_JOB, AUDIT_SHA)
    require(prior['kind'] == 'za_compass_native_encounter_field_portability_audit'
            and (prior['data_sha256'], prior['reflection_sha256'], prior['stock_rows']) == (DATA_SHA, SCHEMA_SHA, STOCK_COUNTS[1])
            and all(prior['cohorts'][str(key)] == {'stock_rows': count, 'field_samples': count} for key, count in COUNTS.items())
            and prior['noncanonical_fields_proven_portable_to_665_18'] is False,
            'compass_form_selector_released_authority_changed')
    stamp = source_stamp(IMAGE)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN, 'compass_form_selector_exact_owner_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        schema, fields, rows = records(archive, PATH, DATA_SHA, SCHEMA_SHA, budget)
        require(set(archive.opened) == {OWNER} and archive.total_read == SPAN[1] and len(rows) == STOCK_COUNTS[1],
                'compass_form_selector_exact_data_scope_changed')
    report = project(schema, fields, rows, prior)
    require(source_stamp(IMAGE) == stamp, 'compass_form_selector_stock_source_changed')
    budget.check()
    print(json.dumps({'kind': 'za_compass_native_encounter_form_selector_audit', 'prior_field_receipt_sha256': AUDIT_SHA,
                      'encounter_data_sha256': DATA_SHA, 'encounter_reflection_sha256': SCHEMA_SHA,
                      **report, 'payload_output_bytes': 0}, allow_nan=False), flush=True)


def self_test():
    from probe_world_resources import REFERENCE, _Reader

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_trinity_resource_metadata import Builder

    builder = Builder()
    root = builder.table({0: ('i', -1), 2: ('p', 0)}, 3)
    builder.ref(root, 2, builder.vector(1))
    row = _Reader(memoryview(builder.finish(root)), _Budget()).root
    selector = {'id': 0, 'type': {'base_type': 7}, 'optional': False, 'default_integer': 0}
    common = [observe(row, None, selector, 0)]
    assert common == [{'stored': True, 'value': -1, 'exact_typed_value': True}]
    absent = observe(row, None, selector | {'id': 1, 'default_integer': 4}, 4)
    assert absent == {'stored': False, 'value': 4, 'exact_typed_value': True}
    opaque = observe(row, None, {'id': 2, 'type': {'base_type': 14}}, None)
    assert opaque == {'stored': True, 'declared_vector_count': 1, 'exact_typed_value': False}
    assert shared_exact_value(dict.fromkeys(GROUPS, aggregate(common)))
    assert not shared_exact_value(dict.fromkeys(GROUPS, aggregate(common)) | {'666_18': []})
    assert not shared_exact_value(dict.fromkeys(GROUPS, aggregate([opaque])))
    assert not shared_exact_value(dict.fromkeys(GROUPS, aggregate(common)) | {'664_18': aggregate([absent])})
    print('Synthetic explicit selector, declared default, opaque vector, and incomplete-cohort comparison passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
