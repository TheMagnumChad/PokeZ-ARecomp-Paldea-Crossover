"""Project original Vivillon form 4 and 6 spawner candidates without opening scene packs."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from za_compass_stock_form_spawner_route import (  # noqa: E402
    ANALOGUE_JOB, ANALOGUE_SHA, Archive, IMAGE, OWNER, SPAN, TOKEN, _Budget, fnv,
    ids, indexed, load_role, number, object_fields, object_type, released_report, require,
    source_stamp, spawner_locations, text, transform_locations,
)
from za_compass_stock_spawner_conditions import activation_conditions  # noqa: E402


TARGET_ROWS = {(666, 4): 1, (666, 6): 13}
CONTROL = (661, 0)
ROUTE_JOB = 'paldea-za-compass-stock-form-spawner-route-01'
ROUTE_SHA = 'ec5da9242a721a306c67d325bee4f89ec92cdbe18fdae098c21945e929c1e996'


def admission():
    analogue = released_report(ANALOGUE_JOB, ANALOGUE_SHA)
    route = released_report(ROUTE_JOB, ROUTE_SHA)
    require(analogue['stock_live_actor_form_or_parameter_lookup_verified'] is False
            and route['species_form'] == [664, 6] and route['unique_transform_joins'] == 21
            and route['selected_original_route']['declared_create_scene'] == TOKEN
            and route['source_declared_holder_area_token'] == 't1'
            and route['runtime_parameter_selection_verified'] is False,
            'The exact released stock encounter and holder controls changed')
    candidates = [row for row in analogue['stock_form_candidates'] if tuple(row['species_form']) in TARGET_ROWS]
    require(candidates == [dict(species_form=list(key), original_valid_level_rows_with_explicit_form=count,
                                native_personal_exact_key_present=True, base_flattened_pack_spelling_hash_indexed=True,
                                exact_form_flattened_pack_spelling_hash_indexed=False)
                           for key, count in TARGET_ROWS.items()], 'The exact Vivillon form controls changed')
    return route['authenticated_t1_holder_path']


def encounter_ids(fields, groups):
    name, species, form, low, high = (fields[key] for key in ('id', 'devNo', 'formNo', 'minLevel', 'maxLevel'))
    occurrences, counts = Counter(), Counter()
    selected, controls = {}, set()
    for index, row in indexed(groups):
        identifier = text(row, name)
        occurrences[identifier] += 1
        key = number(row, species, 7, 'i'), number(row, form, 7, 'i')
        if key not in TARGET_ROWS and key != CONTROL:
            continue
        minimum, maximum = (number(row, field, 7, 'i') for field in (low, high))
        if not 1 <= minimum <= maximum <= 100:
            continue
        if key == CONTROL:
            controls.add(identifier)
            continue
        require(row.field(form['id'], 4) is not None, 'The original target form is not explicitly stored')
        counts[key] += 1
        selected[identifier] = {'species_form': key, 'encounter_row_index': index,
                                'native_level_band': [minimum, maximum]}
    require(counts == TARGET_ROWS and len(controls) == 18, 'The original encounter form or stock control count changed')
    return {name: row for name, row in selected.items() if occurrences[name] == 1}, controls


def condition_metadata(schema, row, field):
    def leaf(record):
        name, operator, params = (record[key] for key in ('condition', 'op', 'param'))
        values = params.get('values')
        return {'condition': name['value'], 'operator': operator['value'], 'operator_stored': operator['stored'],
                'parameters_stored': params['stored'], 'parameters_verified': params['value_verified'],
                'parameter_count': len(values) if values is not None else None,
                'symbol_parameters': [value for value in values or () if isinstance(value, str)]}

    return {'stored': row.pointer(field['id']) is not None,
            'groups': [[[leaf(record) for record in records] for records in wrapper]
                       for wrapper in activation_conditions(schema, row, field)]}


def link_conditions(schema, fields, groups, candidates):
    vector = fields['encountDataInfoList']
    link = object_fields(schema, object_type(schema, vector, 14, 15))
    field_gate, ui_gate = (link[name] for name in ('activationCondition', 'activationConditionForUi'))
    require((field_gate['id'], ui_gate['id']) == (9, 10), 'The reflected link gates changed')
    outer_gates, link_gates = {}, {}
    for candidate in candidates:
        layer, ordinal = row_index = tuple(candidate['spawner_row_index'])
        identifier = candidate['encounter_id']
        key = row_index, identifier
        if key in link_gates:
            continue
        row = groups[layer][ordinal]
        if row_index not in outer_gates:
            outer_gates[row_index] = condition_metadata(schema, row, fields['activationCondition'])
        selected, = (record for record in ids(row, vector, 1024)
                     if text(record, link['encountDataId']) == identifier and number(record, link['weight'], 7, 'i') > 0)
        require(number(selected, link['weight'], 7, 'i') == candidate['positive_target_weight'],
                'The reflected positive link weight changed')
        link_gates[key] = {'outer_spawner_gate': outer_gates[row_index],
                           'encounter_link_gate': condition_metadata(schema, selected, field_gate),
                           'link_ui_gate_stored': selected.pointer(ui_gate['id']) is not None}
    return link_gates


def project(encounters, candidates, transforms, gates, holder):
    forms = {key: {'species_form': key, 'valid_explicit_encounter_rows': count,
                   'unique_encounter_ids': sum(row['species_form'] == key for row in encounters.values()),
                   'appearance_candidates': []} for key, count in TARGET_ROWS.items()}
    for candidate in candidates:
        choices = transforms.get(candidate['appearance_object_name'], ())
        key = tuple(candidate['spawner_row_index']), candidate['encounter_id']
        forms[candidate['species_form']]['appearance_candidates'].append(candidate | gates[key] | {
            'transform_match_count': len(choices), 'unique_named_transform': choices[0] if len(choices) == 1 else None,
            'source_holder_path': holder if candidate['declared_create_scene'] == TOKEN else None,
        })
    return list(forms.values())


def probe():
    holder = admission()
    budget = _Budget()
    budget.deadline = STARTED + 1.75
    budget.check()
    stamp = source_stamp(IMAGE)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN, 'The exact original area owner changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        _, fields, groups = load_role(archive, 'encounter', budget)
        encounters, controls = encounter_ids(fields, groups)
        spawners = load_role(archive, 'spawner', budget)
        candidates = spawner_locations(*spawners, encounters, controls)
        transforms = transform_locations(*load_role(archive, 'transform', budget),
                                         {row['appearance_object_name'] for row in candidates})
        gates = link_conditions(*spawners, candidates)
        require(set(archive.opened) == {OWNER} and archive.total_read == SPAN[1] and source_stamp(IMAGE) == stamp,
                'The original source changed or exceeded the exact one-owner bound')
    payload = json.dumps({'kind': 'za_compass_vivillon_form_spawner_route_candidates', 'original_owner': OWNER,
                          'analogue_receipt_sha256': ANALOGUE_SHA, 'holder_route_receipt_sha256': ROUTE_SHA,
                          'forms': project(encounters, candidates, transforms, gates, holder),
                          'native_arena_sector_or_traversable_route_verified': False,
                          'native_gate_outcome_live_form_or_parameter_selection_verified': False,
                          'raw_positions_emitted': False, 'payload_output_bytes': 0}, allow_nan=False, separators=(',', ':'))
    budget.check()
    print(payload, flush=True)


def self_test():
    names = dict(id=0, devNo=1, formNo=2, minLevel=3, maxLevel=4)
    fields = {name: {'id': slot, 'type': {'base_type': 13 if slot == 0 else 7}, 'default_integer': 0}
              for name, slot in names.items()}

    class Row:
        def __init__(self, identifier, species, form, minimum=1, maximum=10):
            self.reader = self
            self.values = (identifier, species, form, minimum, maximum)

        def pointer(self, slot, *, required=False):
            return slot

        def raw_string(self, slot):
            return self.values[slot].encode('ascii')

        def scalar(self, slot, fmt, default):
            return self.values[slot]

        def field(self, slot, width):
            return slot

    rows = [Row('viv4', 666, 4), *(Row(f'viv6_{i}', 666, 6) for i in range(13)),
            *(Row(f'control_{i}', 661, 0) for i in range(18)), Row('viv6_12', 1, 0)]
    encounters, controls = encounter_ids(fields, [rows])
    candidates = [encounters[name] | {'encounter_id': name, 'spawner_row_index': [0, index],
                                      'appearance_object_name': name, 'declared_create_scene': scene}
                  for index, (name, scene) in enumerate((('viv4', 'other_scene'), ('viv6_0', TOKEN)))]
    gates = {((0, i), item['encounter_id']): {'outer_spawner_gate': {}, 'encounter_link_gate': {}}
             for i, item in enumerate(candidates)}
    transform = {'transform_row_index': [0, 2], 'original_xyz_float32_sha256': '0' * 64}
    forms = project(encounters, candidates, {'viv4': [transform], 'viv6_0': [transform, transform]}, gates, 'holder')
    assert len(controls) == 18 and 'viv6_12' not in encounters
    assert [form['unique_encounter_ids'] for form in forms] == [1, 12]
    assert forms[0]['appearance_candidates'][0]['unique_named_transform'] == transform
    ambiguous = forms[1]['appearance_candidates'][0]
    assert ambiguous['unique_named_transform'] is None and ambiguous['transform_match_count'] == 2
    assert ambiguous['source_holder_path'] == 'holder'
    print('Synthetic exact forms, duplicate-ID refusal and independent appearance joins passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else probe)()
