"""Read the original link activation conditions independently of the spawner gates."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from za_compass_stock_spawner_conditions import (
    Archive, CONTROL_INDEX, CONTROL_NAME, IMAGE, OWNER, SPAN, STARTED, TARGET_INDEX, TARGET_NAME,
    _Budget, activation_conditions, fnv, ids, load_role, number, object_fields, object_type, projection,
    released, require, source_stamp, text,
)


REPORT = 'paldea-za-compass-stock-spawner-conditions-01'
REPORT_SHA = 'c52b470f11ee097f771d4f40b0bcfe3be205c562265aa5d14aacd1e1d352bbfd'
FLAG = 'flag_BattleZone_Active_04'


def guard(report):
    roles = report['appearance_spawner_conditions']
    target, control = (roles[name] for name in (TARGET_NAME, CONTROL_NAME))
    gate, = target['activation_conditions'][0][0]
    require((gate['condition']['value'], gate['op']['value'], gate['param']['values']) == ('flag_condition', 2, [FLAG])
            and 'enum' not in gate['op'] and control['activation_equals_released_default_force_only'] is True
            and all(role['selected_encounter_link']['activationCondition']['stored'] is True
                    for role in (target, control)), 'The exact parent activation conditions or stored original link gates changed')
    return roles


def exact_links(schema, fields, groups, roles):
    link_lane = fields['encountDataInfoList']
    link_type = object_type(schema, link_lane, 14, 15)
    link = object_fields(schema, link_type)
    gate_field, ui_field = (link[name] for name in ('activationCondition', 'activationConditionForUi'))
    require((gate_field['id'], ui_field['id']) == (9, 10), 'The reflected link activation slots changed')
    result = {}
    for name, index in ((TARGET_NAME, TARGET_INDEX), (CONTROL_NAME, CONTROL_INDEX)):
        prior = roles[name]
        row = groups[index[0]][index[1]]
        require(prior['spawner_row'] == list(index) and text(row, fields['id']) == prior['spawner_id']
                and activation_conditions(schema, row, fields['activationCondition']) == prior['activation_conditions'],
                'The exact original spawner identity or independent condition changed')
        matches = [record for record in ids(row, link_lane, 16) if number(record, link['weight'], 7, 'i') > 0]
        require(len(matches) == prior['positive_link_count'] == 1, 'The exact stock positive link is not unique')
        record, = matches
        require(projection(schema, record, link) == prior['selected_encounter_link'], 'The exact original link evidence changed')
        field_gate = activation_conditions(schema, record, gate_field)
        require(bool(field_gate) and record.pointer(ui_field['id']) is None,
                'The populated field gate or absent UI gate changed')
        result[name] = {'reflected_link_type': link_type, 'encounter_id': text(record, link['encountDataId']),
                        'outer_spawner_gate': prior['activation_conditions'], 'exact_link_gate': field_gate,
                        'link_equals_outer': field_gate == prior['activation_conditions'], 'link_ui_gate_stored': False}
    return result


def main():
    roles = guard(released(REPORT, REPORT_SHA))
    budget = _Budget()
    budget.deadline = STARTED + .85
    budget.check()
    stamp = source_stamp(IMAGE)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(OWNER)) == SPAN, 'The exact stock area owner changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        findings = exact_links(*load_role(archive, 'spawner', 2_211, budget), roles)
        require(set(archive.opened) == {OWNER} and archive.total_read == SPAN[1] and source_stamp(IMAGE) == stamp,
                'The exact one-owner read scope changed')
    budget.check()
    print(json.dumps({'kind': 'za_compass_stock_spawner_link_condition', 'stock_condition_receipt_sha256': REPORT_SHA,
                      'exact_original_links': findings, 'native_operator_polarity_or_current_flag_verified': False,
                      'payload_output_bytes': 0}, allow_nan=False), flush=True)


def self_test():
    report = released(REPORT, REPORT_SHA)
    roles = guard(report)
    roles[TARGET_NAME]['selected_encounter_link']['activationCondition']['stored'] = False
    try:
        guard(report)
    except ValueError:
        print('Exact released stock conditions and missing original link refusal passed.', flush=True)
    else:
        raise AssertionError('A missing original target link condition was accepted')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    (self_test if parser.parse_args().self_test else main)()
