"""Build the dormant private Poco Fletchling spawner row in memory."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
from time import monotonic

from za_poco_encounter_row import (
    Archive, ENCOUNTER_ID, FB, FORM, Front, IMAGE, LEVELS, OWNER, SPAN, SPECIES, STOCK_IDS, TABLES,
    Schema, _Budget, _Reader, append_control, archive_members, clone, fnv, ids, name_hash, new_root, number,
    object_fields, object_type, pointer_fields, redirect, reflected_member, source_control, source_stamp, string,
    text, verify_cloned_fields, write_row_vector,
)
from violet_lechonk_model_root import exact_report
from violet_retained_field_owners import PRIVATE
from violet_scene_enrollment_attribution import bounded, json_input
from za_native_scene_delivery import QA


SPAWNER_ID = 'paldea_qa_poco_spawner_01'
OBJECT_NAME = 'paldea_qa_poco_spawner_object_01'
WEIGHT = 1
STOCK_SPAWNERS = 2_211
SPAWNER_STEM, SPAWNER_SHA, SPAWNER_SCHEMA = TABLES['spawner']
SPAWNER_PATH = 'world/ik_data/field/' + SPAWNER_STEM
MODE = 'poco-spawn-tables-boot-01'
LAYER = 'poco-spawn-tables'
LOOSE = Path('mods') / LAYER / 'romfs'
ENCOUNTER_REPORT = 'paldea-za-poco-encounter-row-01'
SPAWNER_REPORT = 'paldea-za-poco-spawner-row-01'
ENCOUNTER_REPORT_SHA = '2b1361be583a615b84e235f911bb1b58f5f832a35ff4baf87b8f6346c2e04ff5'
SPAWNER_REPORT_SHA = '91f630799e8599c19e1c321e65ad45bfca2f49a9525e563bf5fd78cea1cfc9b6'
ENCOUNTER_PATH = 'world/ik_data/field/' + TABLES['encounter'][0] + '.bin'
EXPECTED_FILES = {
    ENCOUNTER_PATH: (504420, '5140d979ae02cf27c414cea62e82879ec5a5227b7e080292c76e231a5f5b475f'),
    SPAWNER_PATH + '.bin': (1402884, 'dc6a4d6b061848d30fb467825b95a46b3194ddbaddfe3a5b2b4f9df932c55e20'),
}


def members_of(data, schema, budget):
    fields = object_fields(schema, schema.root_name)
    values = fields['values']
    layer_fields = object_fields(schema, object_type(schema, values, 14, 15))
    nested = layer_fields['root']
    rows = object_fields(schema, object_type(schema, nested, 14, 15))
    reader = _Reader(memoryview(data), budget)
    if (schema.file_identifier or values['id'] != 0 or [i for i, offset in enumerate(reader.root.slots) if offset] != [0]):
        raise ValueError('poco_native_spawner_outer_root_layout_changed')
    layers = ids(reader.root, values, 128)
    groups = [ids(layer, nested, 4096) for layer in layers]
    return reader.root, values, layer_fields, nested, rows, layers, groups


def stock_encounter_ids(data, schema, budget):
    _, _, _, _, fields, _, groups = members_of(data, schema, budget)
    names = {text(row, fields['id']) for group in groups for row in group
             if number(row, fields['devNo'], 7, 'i') == SPECIES and number(row, fields['formNo'], 7, 'i') == FORM
             and 1 <= number(row, fields['minLevel'], 7, 'i') <= number(row, fields['maxLevel'], 7, 'i') <= 100}
    if len(names) != STOCK_IDS or ENCOUNTER_ID in names:
        raise ValueError('poco_native_spawner_stock_fletchling_definition_set_changed')
    return names


def spawner_key(fields):
    declared = [name for name, field in fields.items() if field.get('key')]
    name = declared[0] if len(declared) == 1 else 'id' if not declared and 'id' in fields else None
    if name is None or fields[name]['type']['base_type'] != 13:
        raise ValueError('poco_native_spawner_unique_text_id_field_unproved')
    return name, fields[name]


def append_spawner(data, schema, budget, stock_ids, *, stock_count=STOCK_SPAWNERS):
    root, values, layer_fields, nested, fields, layers, groups = members_of(data, schema, budget)
    addresses = [row.at for group in groups for row in group]
    if (len(addresses) != stock_count or len(set(addresses)) != stock_count
            or len({layer.at for layer in layers}) != len(layers) or not stock_ids or ENCOUNTER_ID in stock_ids):
        raise ValueError('poco_native_spawner_original_rows_changed')
    key_name, key_field = spawner_key(fields)
    link_vector, appearance_vector = (fields[name] for name in ('encountDataInfoList', 'appearanceSpawnerObjectInfoList'))
    link_fields = object_fields(schema, object_type(schema, link_vector, 14, 15))
    appearance_fields = object_fields(schema, object_type(schema, appearance_vector, 14, 15))
    encounter, weight = link_fields['encountDataId'], link_fields['weight']
    object_name = appearance_fields['objectName']
    if (encounter['type']['base_type'], weight['type']['base_type'], object_name['type']['base_type']) != (13, 7, 13):
        raise ValueError('poco_native_spawner_reflected_child_field_types_changed')
    selected = None
    for group, rows in enumerate(groups):
        for ordinal, row in enumerate(rows):
            ident = text(row, key_field)
            if ident == SPAWNER_ID:
                raise ValueError('poco_native_spawner_reserved_id_already_used')
            appearances = ids(row, appearance_vector, 64)
            if any(text(item, object_name) == OBJECT_NAME for item in appearances):
                raise ValueError('poco_native_spawner_reserved_object_already_used')
            for link in ids(row, link_vector, 1024):
                target, mass = text(link, encounter), number(link, weight, 7, 'i')
                if target == ENCOUNTER_ID:
                    raise ValueError('poco_native_spawner_reserved_encounter_already_linked')
                if selected is None and target in stock_ids and mass > 0 and appearances and link.field(weight['id'], 4) is not None:
                    selected = (group, ordinal, row, link, appearances[0])
    if selected is None:
        raise ValueError('poco_native_spawner_positive_stock_template_missing')
    group, ordinal, template, link, appearance = selected
    layer = layers[group]
    layer_pointers = pointer_fields(schema, layer_fields, layer)
    spawner_pointers = pointer_fields(schema, fields, template)
    link_pointers = pointer_fields(schema, link_fields, link)
    appearance_pointers = pointer_fields(schema, appearance_fields, appearance)
    layer_slot = nested['id']
    key, links, appearances = (item['id'] for item in (key_field, link_vector, appearance_vector))
    enc, mass, obj = (item['id'] for item in (encounter, weight, object_name))
    original = FB(data)
    if (layer_slot not in layer_pointers or not {key, links, appearances} <= set(spawner_pointers)
            or enc not in link_pointers or mass in link_pointers or original.fields(link.at)[mass][1] < 4
            or obj not in appearance_pointers):
        raise ValueError('poco_native_spawner_scalar_or_pointer_storage_changed')
    front, labels = Front(data), {}
    new_root(original, front, labels, ['layer' if i == group else row.at for i, row in enumerate(layers)])
    labels['layer'] = clone(front, original, layer.at, pointers=layer_pointers)
    redirect(front, original, labels['layer'], layer.at, layer_slot, 'spawner_rows')
    write_row_vector(front, labels, 'spawner_rows', [*[row.at for row in groups[group]], 'spawner'])
    labels['spawner'] = clone(front, original, template.at, pointers=spawner_pointers)
    for slot, label in ((key, 'spawner_id'), (links, 'links'), (appearances, 'appearances')):
        redirect(front, original, labels['spawner'], template.at, slot, label)
    write_row_vector(front, labels, 'links', ['link'])
    write_row_vector(front, labels, 'appearances', ['appearance'])
    labels['link'] = clone(front, original, link.at, pointers=link_pointers, replacements={mass: pack('<i', WEIGHT)})
    labels['appearance'] = clone(front, original, appearance.at, pointers=appearance_pointers)
    redirect(front, original, labels['link'], link.at, enc, 'encounter_id')
    redirect(front, original, labels['appearance'], appearance.at, obj, 'object_name')
    for label, value in (('spawner_id', SPAWNER_ID), ('encounter_id', ENCOUNTER_ID), ('object_name', OBJECT_NAME)):
        string(front, labels, label, value)
    result = front.done(labels, 'root')
    growth = len(result) - len(data)
    updated = _Reader(memoryview(result), budget).root
    after_layers = ids(updated, values, 128)
    if (not 0 < growth <= 64 * 1024 or result[growth + 4:] != data[4:] or len(after_layers) != len(layers)
            or any(after_layers[i].at != row.at + growth for i, row in enumerate(layers) if i != group)):
        raise ValueError('poco_native_spawner_original_buffer_or_outer_layers_changed')
    after_rows = ids(after_layers[group], nested, 4096)
    if [row.at for row in after_rows[:-1]] != [row.at + growth for row in groups[group]]:
        raise ValueError('poco_native_spawner_original_row_order_changed')
    spawner = after_rows[-1]
    a_link, = ids(spawner, link_vector, 2)
    a_appearance, = ids(spawner, appearance_vector, 2)
    if (text(spawner, key_field), text(a_link, encounter), number(a_link, weight, 7, 'i'), text(a_appearance, object_name)) != (
            SPAWNER_ID, ENCOUNTER_ID, WEIGHT, OBJECT_NAME):
        raise ValueError('poco_native_spawner_exact_own_bindings_changed')
    for before, after, modified, pointers in ((root, updated, (0,), (0,)),
            (layer, after_layers[group], (layer_slot,), layer_pointers),
            (template, spawner, (key, links, appearances), spawner_pointers),
            (link, a_link, (enc, mass), link_pointers), (appearance, a_appearance, (obj,), appearance_pointers)):
        verify_cloned_fields(before, after, modified, pointers, tuple(slot for slot in pointers if slot not in modified), growth)
    return result, {'source_spawner_layer_and_row': [group, ordinal], 'spawner_id_field': key_name,
                    'spawner_id': SPAWNER_ID, 'encounter_id': ENCOUNTER_ID, 'object_name': OBJECT_NAME, 'fixture_weight': WEIGHT,
                    'stock_spawner_rows_preserved': stock_count, 'new_spawner_rows': 1,
                    'new_transform_rows': 0, 'new_weighted_entries': 1, 'new_appearance_entries': 1}


def build_pair():
    source_control()
    encounter_stem, data_digest, schema_digest = TABLES['encounter']
    encounter_path = 'world/ik_data/field/' + encounter_stem
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 35
    keys = {fnv(path + ext): [OWNER] for path in (encounter_path, SPAWNER_PATH) for ext in ('.bin', '.bfbs')}
    if len(keys) != 4 or archive_members(IMAGE, before[0], set(keys), budget) != keys:
        raise ValueError('poco_native_spawner_exact_four_member_owners_changed')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(OWNER)) != SPAN:
            raise ValueError('poco_native_spawner_exact_owner_interval_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        encounters = reflected_member(archive, encounter_path + '.bin', data_digest)
        enc_schema = Schema(reflected_member(archive, encounter_path + '.bfbs', schema_digest))
        appended_encounter, enc_report = append_control(encounters, enc_schema, budget)
        native_ids = stock_encounter_ids(encounters, enc_schema, budget)
        spawners = reflected_member(archive, SPAWNER_PATH + '.bin', SPAWNER_SHA)
        schema = Schema(reflected_member(archive, SPAWNER_PATH + '.bfbs', SPAWNER_SCHEMA))
        result, report = append_spawner(spawners, schema, budget, native_ids)
        if set(archive.opened) != {OWNER} or archive.total_read != SPAN[1] or source_stamp(IMAGE) != before:
            raise ValueError('poco_native_spawner_one_owner_scope_or_source_changed')
    if (enc_report['definition_id'], enc_report['species'], enc_report['form'], enc_report['level_bounds']) != (
            report['encounter_id'], SPECIES, FORM, LEVELS):
        raise ValueError('poco_native_spawner_in_memory_encounter_link_changed')
    proof = {'kind': 'za_private_poco_spawner_row_preflight', 'owner': OWNER, 'native_table': SPAWNER_PATH + '.bin',
            'original_spawner_table_sha256': SPAWNER_SHA, 'spawner_reflection_sha256': SPAWNER_SCHEMA,
            'encounter_candidate_sha256': sha256(appended_encounter).hexdigest(),
            'spawner_candidate_sha256': sha256(result).hexdigest(), 'spawner_candidate_bytes': len(result), **report,
            'files_staged': 0, 'scene_registration_or_ground_contact_verified': False,
            'native_activation_or_original_violet_lottery_verified': False}
    return proof, {ENCOUNTER_PATH: appended_encounter, SPAWNER_PATH + '.bin': result}


def probe():
    return build_pair()[0]


def preflight_receipts():
    reports = []
    for job, digest in ((ENCOUNTER_REPORT, ENCOUNTER_REPORT_SHA), (SPAWNER_REPORT, SPAWNER_REPORT_SHA)):
        root = PRIVATE / 'runs' / job
        profile = json_input(root / 'profile.json')
        if ((profile['label'], profile['status'], profile['exit_code']) != (job, 'passed', 0)
                or profile['lease_released'] is not True or profile['all_children_exited'] is not True):
            raise ValueError('poco_dormant_tables_prior_preflight_not_released')
        reports.append(exact_report(root / 'child.log', digest))
    encounter, spawner = reports
    size, digest = EXPECTED_FILES[ENCOUNTER_PATH]
    if (encounter['kind'] != 'za_private_poco_encounter_row_preflight' or encounter['owner'] != OWNER
            or encounter['native_table'] != ENCOUNTER_PATH or encounter['definition_id'] != ENCOUNTER_ID
            or (encounter['candidate_in_memory_bytes'], encounter['candidate_in_memory_sha256']) != (size, digest)
            or encounter['level_bounds'] != list(LEVELS) or encounter['stock_rows_preserved'] != 1_966
            or encounter['original_bytes_preserved_after_root_word'] is not True
            or spawner['kind'] != 'za_private_poco_spawner_row_preflight' or spawner['owner'] != OWNER
            or spawner['stock_spawner_rows_preserved'] != STOCK_SPAWNERS or spawner['new_transform_rows'] != 0
            or spawner['fixture_weight'] != WEIGHT or spawner['object_name'] != OBJECT_NAME
            or spawner['encounter_id'] != ENCOUNTER_ID or spawner['encounter_candidate_sha256'] != digest
            or (spawner['spawner_candidate_bytes'], spawner['spawner_candidate_sha256']) != EXPECTED_FILES[SPAWNER_PATH + '.bin']
            or encounter['files_staged'] != 0 or spawner['files_staged'] != 0):
        raise ValueError('poco_dormant_tables_exact_preflight_contract_changed')
    return spawner


def layer_records():
    return [{'logical_path': path, 'relative_file': (LOOSE / path).as_posix(), 'size': size, 'sha256': digest}
            for path, (size, digest) in EXPECTED_FILES.items()]


def write_tables(data, records, payloads):
    targets = [data / row['relative_file'] for row in records]
    if any((row['relative_file'] != (LOOSE / row['logical_path']).as_posix()
            or not target.is_relative_to(data / LOOSE) or len(str(target)) >= 260
            or target.resolve() != target or target.exists())
           for row, target in zip(records, targets, strict=True)):
        raise ValueError('poco_spawn_tables_invalid_native_loose_paths')
    for row, target in zip(records, targets, strict=True):
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(payloads[row['logical_path']])
        body, _ = bounded(target, row['size'])
        if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
            raise ValueError('poco_spawn_tables_staged_disk_readback_failed')


def mount(name, data):
    if (name != MODE or data != QA / MODE / 'data' or data.resolve(strict=True) != data
            or (data / 'mods').exists()):
        raise ValueError('poco_dormant_tables_requires_exact_fresh_boot_layer')
    expected = preflight_receipts()
    actual, payloads = build_pair()
    records = layer_records()
    if (actual != expected or set(payloads) != set(EXPECTED_FILES)
            or any((len(payloads[path]), sha256(payloads[path]).hexdigest()) != pair
                   for path, pair in EXPECTED_FILES.items())):
        raise ValueError('poco_dormant_tables_rebuilt_payload_or_receipt_changed')
    write_tables(data, records, payloads)
    return {'mode': MODE, 'files': records, 'encounter_preflight_sha256': ENCOUNTER_REPORT_SHA,
            'spawner_preflight_sha256': SPAWNER_REPORT_SHA, 'no_scene_object_or_transform_installed': True}


def readback(run, staged):
    from verify_violet_academy_walk_runtime import scoped_readback

    if (run != QA / MODE or run.resolve(strict=True) != run or staged != {
            'mode': MODE, 'files': layer_records(), 'encounter_preflight_sha256': ENCOUNTER_REPORT_SHA,
            'spawner_preflight_sha256': SPAWNER_REPORT_SHA, 'no_scene_object_or_transform_installed': True}):
        raise ValueError('poco_dormant_tables_exact_readback_state_changed')
    root = run / 'data' / 'mods'
    observed = {path.relative_to(run / 'data').as_posix() for path in root.rglob('*') if path.is_file()}
    if observed != {row['relative_file'] for row in staged['files']}:
        raise ValueError('poco_dormant_tables_unexpected_private_loose_files')
    log, _ = bounded(run / 'game.log', 16 * 1024**2)
    lines = log.decode('utf-8', errors='replace').splitlines()
    registered = (any(line.startswith(f'[fs] mod: {LAYER} (') for line in lines)
                  and any(line.startswith('[fs] arc/data.trpfd: 2 files the mods have taken out of the packs\' list')
                          for line in lines) and not any(line.startswith('[fs] ERROR:') for line in lines))
    result = scoped_readback(run, staged['files'])
    fully_hashed = all(row['matching_runtime_digest_bytes'] == row['expected_bytes'] for row in result['files'])
    return dict(result, mode=MODE, exact_two_loose_overrides_registered=registered,
                both_complete_native_reads=result['all_focused_full_native_ranges'],
                both_runtime_digests_corroborated=fully_hashed,
                dormant_delivery_passed=registered and result['all_focused_full_native_ranges'],
                no_scene_object_or_transform_installed=True, native_spawn_activation_verified=False)


def self_test():
    from types import SimpleNamespace
    from unittest.mock import patch

    def fd(i, base, target=None):
        return {'id': i, 'default_integer': 0, 'type': {'base_type': base, 'element_type': 15 if base == 14 else 0,
                'index_reference': None if target is None else {'kind': 'object', 'name_sha256': name_hash(target)}}}

    declarations = {'R': {'values': fd(0, 14, 'L')}, 'L': {'root': fd(0, 14, 'S')},
                    'S': {'id': fd(0, 13), 'encountDataInfoList': fd(1, 14, 'E'), 'appearanceSpawnerObjectInfoList': fd(2, 14, 'A')},
                    'E': {'encountDataId': fd(0, 13), 'weight': fd(1, 7)}, 'A': {'objectName': fd(0, 13)}}
    schema = SimpleNamespace(root_name='R', file_identifier=None, objects={name: {'name_sha256': name_hash(name),
                             'is_struct': False} for name in declarations})
    front, labels = Front(bytes(4)), {'root': 0}
    front.vt_new('simple'); front.ref_new('layers')
    write_row_vector(front, labels, 'layers', ['layer'])
    labels['layer'] = front.here(); front.vt_new('simple'); front.ref_new('rows')
    write_row_vector(front, labels, 'rows', ['stock'])
    labels['stock'] = front.here(); front.vt_new('stock_vt')
    for ref in ('stock_id', 'links', 'appearances'):
        front.ref_new(ref)
    write_row_vector(front, labels, 'links', ['link'])
    write_row_vector(front, labels, 'appearances', ['appearance'])
    labels['link'] = front.here(); front.vt_new('link_vt'); front.ref_new('encounter'); front.raw(pack('<i', 43))
    labels['appearance'] = front.here(); front.vt_new('simple'); front.ref_new('object')
    for label, value in (('stock_id', 's01'), ('encounter', 'f661'), ('object', 'stock_object')):
        string(front, labels, label, value)
    front.align(2)
    for label, offsets in (('simple', (6, 8, 4)), ('stock_vt', (10, 16, 4, 8, 12)), ('link_vt', (8, 12, 4, 8))):
        labels[label] = front.here(); front.raw(pack(f'<{len(offsets)}H', *offsets))
    original = front.done(labels, 'root')
    with patch(f'{__name__}.object_fields', side_effect=lambda _, name: declarations[name]):
        result, report = append_spawner(original, schema, _Budget(), {'f661'}, stock_count=1)
        assert report['stock_spawner_rows_preserved'] == report['fixture_weight'] == 1
        assert report['object_name'] == OBJECT_NAME and report['encounter_id'] == ENCOUNTER_ID
        try:
            append_spawner(result, schema, _Budget(), {'f661'}, stock_count=2)
        except ValueError as error:
            assert str(error) == 'poco_native_spawner_reserved_id_already_used'
        else:
            raise AssertionError('A second private spawner row reused the same ID')
    print('One typed spawner link and appearance, stock preservation and duplicate fixture refusal passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
