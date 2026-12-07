"""Join the one witnessed FieldWildZone row to an exact typed original WildZoneData key."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from time import monotonic

from probe_world_resources import _Budget, _Reader
from tools.compare_trinity_schemas import Schema
from violet_encounter_named_selectors import declaration, field_value, object_fields, object_type
from violet_poco_encounter_policy import code_label
from violet_scene_dependencies import Archive, archive_members, fnv
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_asset_identity import member_coverage
from za_poco_spawner_activation_condition import project_condition
from za_poco_native_wild_zone_selector import IMAGE, LOCK, THROW, NAME, ROW_CAP, catalogue_paths, histories
from verify_za_wild_spawn_tables import OWNER, SPAN, ids


JOB = 'paldea-za-poco-native-wild-zone-selector-01'
PRIOR_SHA = 'dacc5676e54f9b92689ec572aafb2a5001b127b46e04a28bd70e1b6f4d1d1ffa'
JOIN_JOB = 'paldea-za-poco-native-wild-zone-join-01'
JOIN_SHA = '6f77a1a25433872f9634a4d48622cf9a2c9beab3fb0dad059ebf2022f2a1e2c8'
ACTIVATION_JOB = 'paldea-za-poco-native-wild-zone-activation-01'
ACTIVATION_SHA = '902c2ee54b0ba5e2c916fdf365af41ed30afa11d7b661f3120cfa8ab7644f912'
FIELD_ROW, FIELD_COUNT = 3, 20
FIELD_DTYPE, DB_DTYPE = 'ik.FieldWildZoneArray', 'ik.fb.wild_zone.WildZoneDataDB'
NESTED_DTYPE = 'ik.fb.wild_zone.WildZoneData'
AREA_FIELDS = ('areaName', 'mainAreaName', 'scenePath', 'subAreaName', 'locationName', 'areaType', 'areaCategory',
               'subAreaReachedFlgId', 'fastTravelFlagId', 'mapId')


def admitted():
    old = released_report(JOB, PRIOR_SHA)
    pairs = old['exact_selector_pairs']
    paths = catalogue_paths()
    anchors = [{'row_ordinal': FIELD_ROW, 'exact_authoritative_anchor_fields': [['areaInfo.areaName', NAME]],
                'also_has_stock_t1_named_field': False}]
    if (old['kind'] != 'za_poco_native_wild_zone_selector' or old['owner_payload_bytes_read'] != SPAN[1]
            or old['native_zone_registration_verified'] is not False or set(paths) != set(pairs)
            or pairs['field_wild_zone']['projection']['reflection_root'] != FIELD_DTYPE
            or pairs['field_wild_zone']['projection']['row_count'] != FIELD_COUNT
            or pairs['field_wild_zone']['projection']['exact_non_area_anchor_rows'] != anchors
            or pairs['wild_zone_data']['projection']['reflection_root'] != DB_DTYPE
            or pairs['wild_zone_data']['projection']['root_fields'] !=
            [{'field': 'root', 'slot': 0, 'base_type': 'Vector', 'element_type': 'Obj', 'referenced_type': NESTED_DTYPE}]):
        raise ValueError('The exact typed original WildZone row and second reflected database authority changed')
    records = {}
    for role, view in pairs.items():
        expected = paths[role]
        members = view['members']
        if ((view['owner'], tuple(view['indexed_archive_extent'])) != (OWNER, SPAN)
                or view['exact_full_stock_archive_reads'] != {LOCK: [11], THROW: [11]}
                or tuple((row['logical_path'], int(row['key'], 16)) for row in members) != expected
                or any(row['catalogue_owners'] != [OWNER] for row in members)):
            raise ValueError('An exact typed zone member or stock owner span changed')
        records[role] = members
    return records


def verified_text(row, field):
    result = field_value(row, field)
    if result['type'] != 'String' or result['value_verified'] is not True:
        raise ValueError('Expected the exact member of a typed original zone string field')
    return result['value']


def key_field(fields):
    reflected = [name for name, field in fields.items() if field.get('key')]
    named = [name for name in fields if name in ('zoneID', 'zoneId')]
    if len(reflected) > 1 or len(named) > 1 or reflected and named and reflected != named:
        return None
    keys = reflected or named
    if len(keys) != 1 or fields[keys[0]]['type']['base_type'] != 13:
        return None
    name, = keys
    return name, fields[name], 'reflected_key' if reflected else 'explicit_typed_zone_id'


def field_record(schema, payload, budget):
    values = object_fields(schema, FIELD_DTYPE)['values']
    row_type = object_type(schema, values, 14, 15)
    fields = object_fields(schema, row_type)
    info = fields['areaInfo']
    area_type = object_type(schema, info, 15)
    area = object_fields(schema, area_type)
    if (schema.root_name, row_type, area_type, values['id'],
            [fields[name]['id'] for name in ('areaInfo', 'layer', 'zoneID')]) != (
            FIELD_DTYPE, 'ik.FieldWildZone', 'ik.FieldAreaInfo', 0, [0, 1, 2]):
        raise ValueError('The exact reflected FieldWildZone table contract changed')
    root = _Reader(memoryview(payload), budget).root
    rows = ids(root, values, FIELD_COUNT)
    if len(rows) != FIELD_COUNT or len({row.at for row in rows}) != FIELD_COUNT:
        raise ValueError('Expected the exact 20 ordered native WildZone rows')
    exact = [(ordinal, row, selected) for ordinal, row in enumerate(rows)
             if verified_text((selected := row.child(info['id'], required=True)), area['areaName']) == NAME]
    (ordinal, row, selected), = exact
    zone_id = verified_text(row, fields['zoneID'])
    if ordinal != FIELD_ROW or not zone_id:
        raise ValueError('Expected one original keyed zone row at the previous observed ordinal')
    layer = field_value(row, fields['layer'])
    if layer['value_verified'] is not True or type(layer['value']) is not int:
        raise ValueError('The original WildZone layer value could not be verified')
    view = {name: field_value(selected, area[name]) for name in AREA_FIELDS}
    if any(not item['value_verified'] for item in view.values()):
        raise ValueError('An exact stock area identity or scene field could not be parsed')
    return zone_id, {'row_ordinal': ordinal, 'row_type': row_type, 'zone_id': zone_id,
                     'layer': code_label(schema, fields['layer'], 'ik.AreaLayer', layer['value']),
                     'typed_area_fields': view}


def condition_operands(tree):
    root, = tree
    element, = root['fields']['element']['objects']
    conditions = element['fields']['param']['objects']
    kinds = tuple((node['fields']['condition']['value'], node['fields']['op']['value']) for node in conditions)
    if kinds != (('flag_condition', 1), ('phase_condition', 1)):
        raise ValueError('The exact original flag and phase condition shape changed')
    result = {}
    for (name, operator), node in zip(kinds, conditions, strict=True):
        values = node['fields']['param']
        if (values['slot'] != 2 or values['type'] != 'Vector' or values['stored'] is not True
                or values['value_verified'] is not True or not values.get('values')):
            raise ValueError('A typed original activation parameter vector is not fully supported')
        result[name] = {'original_operator_word': operator, 'reflected_parameter_element_type': values['element_type'],
                        'parameters_in_original_order': values['values']}
    return result


def db_record(schema, payload, zone_id, budget, *, activation=False, gate_parameters=False):
    root_fields = object_fields(schema, DB_DTYPE)
    cells = root_fields['root']
    row_type = object_type(schema, cells, 14, 15)
    if schema.root_name != DB_DTYPE or cells['id'] != 0 or row_type != NESTED_DTYPE or set(root_fields) != {'root'}:
        raise ValueError('The exact reflected primary WildZoneData vector changed')
    table = _Reader(memoryview(payload), budget).root
    rows = ids(table, cells, ROW_CAP)
    if not rows or len({row.at for row in rows}) != len(rows):
        raise ValueError('The exact typed nested WildZoneData vector is empty or aliased')
    fields = object_fields(schema, row_type)
    result = {'row_type': row_type, 'actual_nested_row_count': len(rows),
              'declared_fields': declaration(schema, row_type)['fields']}
    chosen = key_field(fields)
    if chosen is None:
        return result | {'status': 'no_unambiguous_typed_zone_id_key', 'matching_zone_id_count': None}
    name, spec, authority = chosen
    keys = [verified_text(row, spec) for row in rows]
    matched = [ordinal for ordinal, key in enumerate(keys) if key == zone_id]
    result.update(typed_key_field=name, typed_key_authority=authority, matching_zone_id_count=len(matched))
    if len(matched) != 1:
        return result | {'status': 'exact_stock_zone_key_absent_or_ambiguous'}
    found, = matched
    if not all(keys) or len(keys) != len(set(keys)):
        return result | {'status': 'original_typed_db_keys_not_unique_and_populated'}
    row = rows[found]
    populated = [name for name, spec in fields.items() if row.field(spec['id'], 1) is not None]
    # Inline positions and unknown scalar payloads are outside this selector projection.
    selected = {name: field_value(row, spec) for name, spec in fields.items()
                if name in ('scenePath', 'sceneName', 'mainAreaName', 'areaName', 'activateFlagId', 'zoneId', 'zoneID')}
    result.update(status='unique_exact_typed_zone_id_join', nested_row_ordinal=found,
                  declared_populated_fields=populated, same_exact_stock_zone_id=True,
                  explicit_scene_area_or_gate_fields=selected)
    if activation:
        condition = fields['activationCondition']
        type_name = object_type(schema, condition, 14, 15)
        scene = verified_text(row, fields['areaSceneName'])
        if (zone_id, len(rows), found, spec['id'], fields['areaSceneName']['id'], condition['id'], type_name) != (
                'a0201_w01', 20, 4, 0, 2, 4, 'ik.fb.wild_zone.ActivationCondition') or not scene:
            raise ValueError('The exact selected original scene-name and activation-condition fields changed')
        objects = ids(row, condition, 8)
        if not objects:
            raise ValueError('The exact stock WildZone activation-condition vector is empty')
        seen = set()
        result['exact_registration_fields'] = {
            'area_scene_name': scene, 'zone_weight': field_value(row, fields['weight']),
            'activate_flag_id': selected['activateFlagId'], 'variation_info_list_stored': 'variationInfoList' in populated,
            'stock_activation_conditions': [project_condition(schema, item, type_name, seen=seen) for item in objects],
            'condition_evaluation_or_override_verified': False,
        }
        if gate_parameters:
            seen = set()
            result['original_condition_parameters'] = condition_operands(
                [project_condition(schema, item, type_name, seen=seen, string_vectors=True) for item in objects])
    return result


def read_original():
    records = admitted()
    stock = histories()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 25
    keys = {int(row['key'], 16) for members in records.values() for row in members}
    if len(keys) != 4 or archive_members(IMAGE, stamp[0], keys, budget) != {key: [OWNER] for key in keys}:
        raise ValueError('The exact selector member set no longer has the single original stock owner')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(OWNER)) != SPAN:
            raise ValueError('The original exact stock area data owner changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        payloads = {}
        for role, members in records.items():
            selected = []
            for row in members:
                path, key = row['logical_path'], int(row['key'], 16)
                covered = {run: member_coverage(archive, OWNER, path, stock[run]) for run in (LOCK, THROW)}
                if not all(covered.values()):
                    raise ValueError('The exact zone member lost its whole native stock delivery')
                entry, raw, refusal = read_member(archive, OWNER, key, row['decoded_bytes'])
                if (refusal or raw is None or (len(raw), sha256(raw).hexdigest()) !=
                        (row['decoded_bytes'], row['decoded_sha256']) or entry['decoded_sha256'] != row['decoded_sha256']):
                    raise ValueError('An exact native zone data or reflection member changed')
                selected.append(raw)
            payloads[role] = selected
        if set(archive.opened) != {OWNER} or archive.total_read != SPAN[1] or source_stamp(IMAGE) != stamp:
            raise ValueError('The exact read-only one-owner scope changed')
    return payloads, budget


def probe(*, activation=False, gate_parameters=False):
    activation = activation or gate_parameters
    payloads, budget = read_original()
    first, data = payloads['field_wild_zone']
    second, nested = payloads['wild_zone_data']
    key, field = field_record(Schema(first), data, budget)
    database = db_record(Schema(second), nested, key, budget, activation=activation, gate_parameters=gate_parameters)
    registration = database.pop('exact_registration_fields', None)
    parameters = database.pop('original_condition_parameters', None)
    result = {'kind': 'za_native_wild_zone_exact_key_join', 'prior_selector_receipt_sha256': PRIOR_SHA,
              'stock_field_wild_zone': field, 'stock_wild_zone_data_db': database,
              'exact_zone_id_join_verified': database['status'] == 'unique_exact_typed_zone_id_join',
              'live_activation_or_original_source_population_verified': False,
              'one_original_archive_owner_bytes_read': SPAN[1], 'payload_written_or_emitted': False}
    if activation:
        if released_report(JOIN_JOB, JOIN_SHA) != result or registration is None:
            raise ValueError('The exact released original stock zone-to-zoneID join did not reproduce')
        result = {'kind': 'za_native_wild_zone_exact_activation_projection', 'source_join_sha256': JOIN_SHA,
                  'stock_field_wild_zone': field, 'exact_wild_database_row': database['nested_row_ordinal'],
                  'registration': registration, 'one_original_archive_owner_bytes_read': SPAN[1],
                  'native_area_registration_or_activation_verified': False, 'payload_written_or_emitted': False}
    if gate_parameters:
        if released_report(ACTIVATION_JOB, ACTIVATION_SHA) != result or parameters is None:
            raise ValueError('The exact released original stock zone activation tree did not reproduce')
        result = {'kind': 'za_native_wild_zone_exact_condition_parameters', 'activation_receipt_sha256': ACTIVATION_SHA,
                  'field_wild_zone_ordinal': FIELD_ROW, 'wild_zone_data_ordinal': result['exact_wild_database_row'],
                  'shared_original_zone_id': key, 'area_layer': field['layer'], 'area_scene_name': registration['area_scene_name'],
                  'weight': registration['zone_weight'], 'activate_flag_absent': not registration['activate_flag_id']['stored'],
                  'variation_info_list_absent': not registration['variation_info_list_stored'],
                  'exact_condition_parameters': parameters, 'registered_poco_zone_or_native_condition_outcome_verified': False,
                  'condition_order_and_values_for_controlled_clone_must_be_preserved': True,
                  'original_game_files_written': False}
    return result


def self_test():
    admitted()
    string = {'type': {'base_type': 13}, 'key': False}
    assert key_field({'zoneId': string}) == ('zoneId', string, 'explicit_typed_zone_id')
    declared = string | {'key': True}
    assert key_field({'id': declared}) == ('id', declared, 'reflected_key')
    assert key_field({'zoneId': string, 'id': declared}) is None
    assert key_field({'id': string}) is None
    assert key_field({'zoneID': {'type': {'base_type': 7}, 'key': False}}) is None
    print('Sealed native row authority and typed key positive/ambiguity checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--activation', action='store_true')
    mode.add_argument('--gate-parameters', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps(probe(activation=args.activation, gate_parameters=args.gate_parameters), allow_nan=False), flush=True)
