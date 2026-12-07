"""Build one private paired native wild-zone registration in memory, preserving stock data and conditions."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from struct import pack

import za_poco_native_wild_zone_join as stock
from za_native_hotel_saved_pose_compare import released_report
from za_poco_encounter_row import FB, Front, clone, new_root, pointer_fields, redirect, string, verify_cloned_fields, write_row_vector
from za_poco_independent_scene import AREA, SUBAREA
from za_poco_zone_gate_observer import OPERANDS, STOCK_GATE_JOB, STOCK_GATE_SHA


KEY = 'p1poco_01'
PLACEMENT = 'farea_wild_p1poco_01'
STOCK_KEY, STOCK_SCENE = 'a0201_w01', 't1'
VOLUME_JOB = 'paldea-za-poco-stock-wild-volume-entity-srt-01'
VOLUME_SHA = 'b1ef8d37a7d8c88b0899238d29c66810962038d2021a72442c3acf945438cdca'
FIELD_REPLACEMENTS = {'areaName': PLACEMENT, 'subAreaName': SUBAREA, 'fastTravelFlagId': ''}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_clone(front, fb, labels, label, row, pointers, edits):
    labels[label] = clone(front, fb, row.at, pointers=pointers)
    for slot, target in edits.items():
        redirect(front, fb, labels[label], row.at, slot, target)


def append_row(data, schema, budget, vector, *, donor_ordinal, row_fields, edits, area_info=None):
    original = stock._Reader(memoryview(data), budget).root
    rows = stock.ids(original, vector, stock.FIELD_COUNT)
    require(not schema.file_identifier and vector['id'] == 0 and [i for i, slot in enumerate(original.slots) if slot] == [0]
            and len(rows) == stock.FIELD_COUNT and len({row.at for row in rows}) == stock.FIELD_COUNT,
            'The exact original ordered native root or rows changed')
    donor = rows[donor_ordinal]
    modified = {row_fields[name]['id']: name for name in edits}
    require(all(row_fields[name]['type']['base_type'] == 13 for name in edits), 'Expected only typed string edits')
    links = pointer_fields(schema, row_fields, donor)
    if area_info is not None:
        info_field, info_fields, info_edits = area_info
        info_slot = info_field['id']
        info = donor.child(info_slot, required=True)
        info_links = pointer_fields(schema, info_fields, info)
        changed = {info_fields[name]['id']: name for name in info_edits}
        require(all(info_fields[name]['type']['base_type'] == 13 for name in info_edits) and set(changed) <= set(info_links),
                'The exact cloned area identity fields are not stored as string pointers')
        modified[info_slot] = 'zone_area'
    require(set(modified) <= set(links), 'An exact cloned registration field has no stored reference')
    fb, front, labels = FB(data), Front(data), {}
    new_root(fb, front, labels, [*[row.at for row in rows], 'zone_row'])
    write_clone(front, fb, labels, 'zone_row', donor, links, modified)
    if area_info is not None:
        write_clone(front, fb, labels, 'zone_area', info, info_links, changed)
        edits = edits | info_edits
    for label, value in edits.items():
        string(front, labels, label, value)
    output = front.done(labels, 'root')
    growth = len(output) - len(data)
    copied_root = stock._Reader(memoryview(output), budget).root
    copied = stock.ids(copied_root, vector, stock.FIELD_COUNT + 1)
    require(0 < growth <= 4096 and output[growth + 4:] == data[4:] and len(copied) == stock.FIELD_COUNT + 1
            and [row.at for row in copied[:-1]] == [row.at + growth for row in rows] and copied[-1].at < growth,
            'Registration output changed stock suffix, row order or appends more than one row')
    verify_cloned_fields(original, copied_root, (0,), (0,), (), growth)
    verify_cloned_fields(donor, copied[-1], modified, links, set(links) - modified.keys(), growth)
    if area_info is not None:
        verify_cloned_fields(info, copied[-1].child(info_slot, required=True), changed, info_links, set(info_links) - changed.keys(), growth)
    return output, copied


def field_append(schema, data, budget, gate):
    original_key, original = stock.field_record(schema, data, budget)
    require(original_key == STOCK_KEY and original['layer'] == gate['area_layer'] and original['layer']['label'] == 'WildZone'
            and original['layer']['code'] == 7 and original['typed_area_fields']['scenePath']['value'] == ''
            and original['typed_area_fields']['mainAreaName']['value'] == '', 'The exact original stock field selector changed')
    vector = stock.object_fields(schema, stock.FIELD_DTYPE)['values']
    fields = stock.object_fields(schema, stock.object_type(schema, vector, 14, 15))
    info = fields['areaInfo']
    area = stock.object_fields(schema, stock.object_type(schema, info, 15))
    output, rows = append_row(data, schema, budget, vector, donor_ordinal=stock.FIELD_ROW, row_fields=fields,
                              edits={'zoneID': KEY}, area_info=(info, area, FIELD_REPLACEMENTS))
    area_rows = [row.child(info['id'], required=True) for row in rows]
    keys = [stock.verified_text(row, fields['zoneID']) for row in rows]
    names = [stock.verified_text(row, area['areaName']) for row in area_rows]
    require(keys[-1] == KEY and keys.count(KEY) == 1 and names[-1] == PLACEMENT and names.count(PLACEMENT) == 1
            and stock.field_value(rows[-1], fields['layer'])['value'] == 7
            and all(stock.verified_text(area_rows[-1], area[name]) == value for name, value in FIELD_REPLACEMENTS.items())
            and all(stock.verified_text(area_rows[-1], area[name]) == '' for name in ('mainAreaName', 'scenePath')),
            'The private field key or place identity would be ambiguous or failed readback')
    return output


def database_append(schema, data, budget, gate):
    original = stock.db_record(schema, data, STOCK_KEY, budget, activation=True, gate_parameters=True)
    original_row = original['nested_row_ordinal']
    require(original_row == 4 and original['status'] == 'unique_exact_typed_zone_id_join'
            and original['original_condition_parameters'] == gate['exact_condition_parameters'] == OPERANDS
            and original['exact_registration_fields']['area_scene_name'] == STOCK_SCENE
            and original['exact_registration_fields']['zone_weight']['value'] == 50
            and original['declared_populated_fields'] == ['zoneId', 'weight', 'areaSceneName', 'activationCondition'],
            'The exact original registered zone row and two gate operands changed')
    vector = stock.object_fields(schema, stock.DB_DTYPE)['root']
    fields = stock.object_fields(schema, stock.object_type(schema, vector, 14, 15))
    require(stock.key_field(fields) == ('zoneId', fields['zoneId'], 'explicit_typed_zone_id'), 'The original non-keyed vector contract changed')
    output, rows = append_row(data, schema, budget, vector, donor_ordinal=original_row, row_fields=fields,
                              edits={'zoneId': KEY, 'areaSceneName': AREA})
    row, template = rows[-1], rows[original_row]
    condition = fields['activationCondition']
    condition_type = stock.object_type(schema, condition, 14, 15)
    retained, = stock.ids(row, condition, 1)
    original_condition, = stock.ids(template, condition, 1)
    observed = stock.condition_operands([stock.project_condition(schema, retained, condition_type, seen=set(), string_vectors=True)])
    identifiers = [stock.verified_text(item, fields['zoneId']) for item in rows]
    require(identifiers[-1] == KEY and len(identifiers) == len(set(identifiers))
            and stock.verified_text(row, fields['areaSceneName']) == AREA
            and stock.field_value(row, fields['weight'])['value'] == 50
            and row.field(fields['activateFlagId']['id'], 1) is None and row.field(fields['variationInfoList']['id'], 1) is None
            and row.pointer(condition['id'], required=True) == template.pointer(condition['id'], required=True)
            and retained.at == original_condition.at and observed == OPERANDS,
            'The private database identity, peers or original untouched conditions failed readback')
    return output


def candidate():
    volume = released_report(VOLUME_JOB, VOLUME_SHA)
    pose = volume['typed_local_pose']
    require(volume['kind'] == 'za_exact_stock_wild_volume_entity_srt' and volume['zone'] == stock.NAME
            and pose['direct_scene_object_name_matches_template'] is False
            and pose['entity_data_bytes'] == 140 and all(pose[key] is True for key in (
                'rotation_is_stored_identity', 'scale_is_stored_identity', 'translation_stored_nonzero'))
            and volume['world_transform_or_occupancy_verified'] is False,
            'Expected the exact static stock template authority for the private placement name')
    gate = released_report(STOCK_GATE_JOB, STOCK_GATE_SHA)
    require((gate['shared_original_zone_id'], gate['field_wild_zone_ordinal'], gate['wild_zone_data_ordinal'],
             gate['area_scene_name'], gate['weight']['value']) == (STOCK_KEY, stock.FIELD_ROW, 4, STOCK_SCENE, 50)
            and gate['exact_condition_parameters'] == OPERANDS and gate['activate_flag_absent'] is True
            and gate['variation_info_list_absent'] is True, 'The exact original paired gate receipt changed')
    originals, budget = stock.read_original()
    paths = stock.catalogue_paths()
    payloads, rows = {}, {}
    for role, append in (('field_wild_zone', field_append), ('wild_zone_data', database_append)):
        reflection, data = originals[role]
        path = paths[role][1][0]
        updated = append(stock.Schema(reflection), data, budget, gate)
        payloads[path] = updated
        rows[role] = {'logical_path': path, 'original_rows_retained': stock.FIELD_COUNT, 'private_rows_added': 1,
                      'original_sha256': sha256(data).hexdigest(), 'candidate_sha256': sha256(updated).hexdigest(),
                      'candidate_bytes': len(updated), 'copy_on_write_stock_suffix_exact': True}
    return {'kind': 'za_private_poco_wild_zone_registration_preflight', 'private_zone_id': KEY,
            'matching_private_placement_name_required': PLACEMENT, 'private_area_scene_name': AREA, 'tables': rows,
            'retained_stock_row_ordinals': {'field_wild_zone': stock.FIELD_ROW, 'wild_zone_data': 4},
            'stock_scene_object_name_equals_outer_template_name': False,
            'both_original_conditions_same_preserved_vector_and_subtree': True, 'original_gate_parameters_sha256': STOCK_GATE_SHA,
            'original_volume_pose_sha256': VOLUME_SHA, 'live_scene_registration_occupancy_and_original_roster_verified': False,
            'mounted_or_written': False}, payloads


def self_test():
    from types import SimpleNamespace

    vector = {'id': 0, 'type': {'base_type': 14, 'element_type': 15}}
    fields = {name: {'id': i, 'type': {'base_type': 13}, 'default_integer': 0}
              for i, name in enumerate(('zoneId', 'areaSceneName', 'retained'))}
    schema = SimpleNamespace(file_identifier=None, objects={})
    front, labels = Front(bytes(4)), {'root': 0}
    farm = [f'old{i}' for i in range(stock.FIELD_COUNT)]
    front.vt_new('root_vt')
    front.ref_new('stock')
    write_row_vector(front, labels, 'stock', farm)
    for label in farm:
        labels[label] = front.here()
        front.vt_new('row_vt')
        for target in (label + '_id', 'scene', 'gate'):
            front.ref_new(target)
    for label in farm:
        string(front, labels, label + '_id', label)
    string(front, labels, 'scene', STOCK_SCENE)
    string(front, labels, 'gate', 'unmodified_sentinel')
    front.align(2)
    for label, values in (('root_vt', (6, 8, 4)), ('row_vt', (10, 16, 4, 8, 12))):
        labels[label] = front.here()
        front.raw(pack(f'<{len(values)}H', *values))
    original = front.done(labels, 'root')
    edits = {'zoneId': KEY, 'areaSceneName': AREA}
    output, rows = append_row(original, schema, stock._Budget(), vector, donor_ordinal=4, row_fields=fields, edits=edits)
    assert [stock.verified_text(row, fields['zoneId']) for row in rows] == farm + [KEY]
    assert stock.verified_text(rows[-1], fields['areaSceneName']) == AREA
    assert rows[-1].pointer(2) == rows[4].pointer(2)
    assert stock.verified_text(rows[-1], fields['retained']) == 'unmodified_sentinel'
    assert output[len(output) - len(original) + 4:] == original[4:]
    try:
        append_row(output, schema, stock._Budget(), vector, donor_ordinal=4, row_fields=fields, edits=edits)
    except ValueError:
        pass
    else:
        raise AssertionError('The original row count pin accepted a second append')
    print('Twenty byte-preserved stock rows, one private key, unchanged retained pointer, and second-append refusal passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(candidate()[0], allow_nan=False), flush=True)
