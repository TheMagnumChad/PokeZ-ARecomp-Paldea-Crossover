"""Add one private Fletchling definition in memory without exposing a spawner."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from struct import pack
from time import monotonic

from add_delibird_form_data import FB, Front, clone, new_root
from build_delibird_native_assets import redirect, string
from probe_world_resources import _Budget, _Reader, fnv
from tools.compare_trinity_schemas import Schema, name_hash
from verify_za_wild_spawn_tables import IMAGE, OWNER, SPAN, TABLES, ids, number, reflected_member, text
from violet_encounter_named_selectors import object_fields, object_type
from violet_lechonk_model_root import exact_report
from violet_retained_field_owners import PRIVATE
from violet_scene_dependencies import Archive, archive_members
from violet_scene_stage import source_stamp
from za_academy_area_registry import pointer_fields


ENCOUNTER_ID = 'paldea_qa_poco_fletchling_01'
SPECIES, FORM, LEVELS = 661, 0, (3, 6)
STOCK_ROWS, STOCK_IDS = 1_966, 18
STEM, DATA_SHA, SCHEMA_SHA = TABLES['encounter']
PATH = 'world/ik_data/field/' + STEM
VIOLET_REPORT = PRIVATE / 'poco-field-levels-01/receipt.json'
VIOLET_SHA = 'eeaacaf390c3b0564d8610a208750127dc77060c6b4d32055d10468aa0b80dad'
SCENE_PATH_FIELD_PENDING = 'appearanceSpawnerObjectInfoList[].objectName'


def source_control():
    proof = exact_report(VIOLET_REPORT, VIOLET_SHA)
    if (proof['kind'] != 'violet_poco_field_level_observations' or not proof['exact_poco_trail_seed']
            or (tuple(proof['stored_source_point_level_band']), tuple(proof['fletchling_observed_level_range'])) != (LEVELS, LEVELS)
            or (proof['fletchling_observations'], proof['within_point_level_band']) != (10, 10)
            or proof['observer_restore_confirmed'] is not True or proof['private_committed_main_preserved'] is not True
            or proof['original_committed_and_working_main_preserved'] is not True
            or proof['point_selected_or_effective_lottery_or_level_rule_verified'] is not False):
        raise ValueError('poco_native_encounter_violet_source_control_changed')


def write_row_vector(front, labels, label, rows):
    front.align()
    labels[label] = front.here()
    front.u32(len(rows))
    for row in rows:
        front.ref_new(row) if isinstance(row, str) else front.ref_old(row)


def verify_cloned_fields(old, copied, allowed, old_pointers, retained_pointers, growth):
    if old.slots != copied.slots or old.byte_size != copied.byte_size:
        raise ValueError('poco_native_encounter_cloned_row_layout_changed')
    before = bytearray(old.reader.data[old.at + 4:old.at + old.byte_size])
    after = bytearray(copied.reader.data[copied.at + 4:copied.at + copied.byte_size])
    for slot in sorted(set(allowed) | set(old_pointers)):
        start = old.slots[slot] - 4
        before[start:start + 4] = after[start:start + 4]
    if before != after or any(copied.pointer(slot) != old.pointer(slot) + growth for slot in retained_pointers):
        raise ValueError('poco_native_encounter_peer_fields_or_references_changed')


def append_control(data, schema, budget, *, counts=(STOCK_ROWS, STOCK_IDS)):
    root_fields = object_fields(schema, schema.root_name)
    values = root_fields['values']
    layer_fields = object_fields(schema, object_type(schema, values, 14, 15))
    nested = layer_fields['root']
    fields = object_fields(schema, object_type(schema, nested, 14, 15))
    reader = _Reader(memoryview(data), budget)
    root = reader.root
    if (schema.file_identifier or values['id'] != 0 or [i for i, slot in enumerate(root.slots) if slot] != [0]):
        raise ValueError('poco_native_encounter_unsupported_outer_root_layout')
    layers = ids(root, values, 128)
    all_rows = [ids(layer, nested, 4_096) for layer in layers]
    addresses = [row.at for group in all_rows for row in group]
    if (len(addresses) != counts[0] or len(set(addresses)) != counts[0]
            or len({layer.at for layer in layers}) != len(layers)):
        raise ValueError('poco_native_encounter_stock_record_layout_changed')
    key, minimum, maximum = (fields[name]['id'] for name in ('id', 'minLevel', 'maxLevel'))
    matching, selectable = set(), []
    for layer, rows in enumerate(all_rows):
        for ordinal, row in enumerate(rows):
            ident = text(row, fields['id'])
            if ident == ENCOUNTER_ID:
                raise ValueError('poco_native_encounter_new_id_already_exists')
            if (number(row, fields['devNo'], 7, 'i'), number(row, fields['formNo'], 7, 'i')) != (SPECIES, FORM):
                continue
            low, high = (number(row, fields[name], 7, 'i') for name in ('minLevel', 'maxLevel'))
            if 1 <= low <= high <= 100:
                matching.add(ident)
                if all(row.field(slot, 4) is not None for slot in (minimum, maximum)):
                    selectable.append((layer, ordinal, row))
    if len(matching) != counts[1] or not selectable:
        raise ValueError('poco_native_encounter_exact_native_fletchling_templates_changed')
    group, ordinal, template = selectable[0]
    layer = layers[group]
    row_pointers = pointer_fields(schema, fields, template)
    layer_pointers = pointer_fields(schema, layer_fields, layer)
    f = FB(data)
    if (key not in row_pointers or nested['id'] not in layer_pointers
            or any(slot in row_pointers or f.fields(template.at)[slot][1] < 4 for slot in (minimum, maximum))):
        raise ValueError('poco_native_encounter_scalar_or_pointer_storage_changed')
    front, labels = Front(data), {}
    new_root(f, front, labels, ['poco_layer' if i == group else item.at for i, item in enumerate(layers)])
    labels['poco_layer'] = clone(front, f, layer.at, pointers=layer_pointers)
    redirect(front, f, labels['poco_layer'], layer.at, nested['id'], 'poco_rows')
    write_row_vector(front, labels, 'poco_rows', [*[row.at for row in all_rows[group]], 'poco_row'])
    labels['poco_row'] = clone(front, f, template.at, pointers=row_pointers,
                              replacements={minimum: pack('<i', LEVELS[0]), maximum: pack('<i', LEVELS[1])})
    redirect(front, f, labels['poco_row'], template.at, key, 'poco_id')
    string(front, labels, 'poco_id', ENCOUNTER_ID)
    result = front.done(labels, 'root')
    growth = len(result) - len(data)
    updated = _Reader(memoryview(result), budget)
    after_layers = ids(updated.root, values, 128)
    if (not 0 < growth <= 64 * 1024 or result[growth + 4:] != data[4:] or len(after_layers) != len(layers)
            or any(after_layers[i].at != item.at + growth for i, item in enumerate(layers) if i != group)):
        raise ValueError('poco_native_encounter_original_buffer_or_outer_layers_changed')
    chosen = after_layers[group]
    after_rows = ids(chosen, nested, 4_096)
    if [row.at for row in after_rows[:-1]] != [row.at + growth for row in all_rows[group]]:
        raise ValueError('poco_native_encounter_original_row_order_changed')
    added = after_rows[-1]
    if (text(added, fields['id']) != ENCOUNTER_ID or tuple(number(added, fields[name], 7, 'i')
            for name in ('devNo', 'formNo', 'minLevel', 'maxLevel')) != (SPECIES, FORM, *LEVELS)):
        raise ValueError('poco_native_encounter_written_values_changed')
    verify_cloned_fields(root, updated.root, (0,), (0,), (), growth)
    verify_cloned_fields(layer, chosen, (nested['id'],), layer_pointers,
                         tuple(slot for slot in layer_pointers if slot != nested['id']), growth)
    verify_cloned_fields(template, added, (key, minimum, maximum), row_pointers,
                         tuple(slot for slot in row_pointers if slot != key), growth)
    return result, {'source_template_ordinals': [group, ordinal], 'stock_rows_preserved': len(addresses),
                    'stock_layers_preserved': len(layers), 'original_bytes_preserved_after_root_word': True,
                    'definition_id': ENCOUNTER_ID, 'species': SPECIES, 'form': FORM, 'level_bounds': LEVELS,
                    'new_rows': 1, 'new_spawner_rows': 0}


def probe():
    source_control()
    before = source_stamp(IMAGE)
    budget = _Budget()
    budget.deadline = monotonic() + 25
    keys = {fnv(PATH + suffix): [OWNER] for suffix in ('.bin', '.bfbs')}
    if archive_members(IMAGE, before[0], set(keys), budget) != keys:
        raise ValueError('poco_native_encounter_exact_two_member_owner_changed')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(OWNER)) != SPAN:
            raise ValueError('poco_native_encounter_exact_owner_interval_changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        original = reflected_member(archive, PATH + '.bin', DATA_SHA)
        schema = Schema(reflected_member(archive, PATH + '.bfbs', SCHEMA_SHA))
        result, report = append_control(original, schema, budget)
        if set(archive.opened) != {OWNER} or archive.total_read != SPAN[1] or source_stamp(IMAGE) != before:
            raise ValueError('poco_native_encounter_one_owner_scope_or_source_changed')
    return {'kind': 'za_private_poco_encounter_row_preflight', 'owner': OWNER, 'native_table': PATH + '.bin',
            'original_table_sha256': DATA_SHA, 'reflection_sha256': SCHEMA_SHA, 'violet_level_receipt_sha256': VIOLET_SHA,
            'candidate_in_memory_bytes': len(result), 'candidate_in_memory_sha256': sha256(result).hexdigest(), **report,
            'files_staged': 0, 'production_lottery_or_placement_verified': False,
            'requires_scene_object_link': SCENE_PATH_FIELD_PENDING}


def self_test():
    from types import SimpleNamespace
    from unittest.mock import patch

    def descriptor(slot, base, target=None):
        return {'id': slot, 'default_integer': 0, 'type': {'base_type': base, 'element_type': 15 if base == 14 else 0,
                 'index_reference': None if target is None else {'kind': 'object', 'name_sha256': name_hash(target)}}}

    declarations = {'Root': {'values': descriptor(0, 14, 'Layer')}, 'Layer': {'root': descriptor(0, 14, 'Encounter')},
                    'Encounter': {name: descriptor(i, 13 if i in (0, 5) else 7) for i, name in enumerate(
                        ('id', 'devNo', 'formNo', 'minLevel', 'maxLevel', 'peer'))}}
    schema = SimpleNamespace(root_name='Root', file_identifier=None, objects={name: {'name_sha256': name_hash(name),
                             'is_struct': False} for name in declarations})
    front, labels = Front(bytes(4)), {'root': 0}
    front.vt_new('wrapper_vt'); front.ref_new('layers')
    write_row_vector(front, labels, 'layers', ['layer'])
    labels['layer'] = front.here(); front.vt_new('wrapper_vt'); front.ref_new('rows')
    write_row_vector(front, labels, 'rows', ['bird', 'other'])
    for name, species in (('bird', 661), ('other', 915)):
        front.align(8); labels[name] = front.here(); front.vt_new('row_vt'); front.ref_new(name + '_id')
        front.raw(pack('<iiii', species, 0, 2, 14)); front.ref_new('peer')
    for label in ('bird_id', 'other_id', 'peer'):
        string(front, labels, label, label)
    front.align(2)
    labels['wrapper_vt'] = front.here(); front.raw(pack('<3H', 6, 8, 4))
    labels['row_vt'] = front.here(); front.raw(pack('<8H', 16, 28, 4, 8, 12, 16, 20, 24))
    original = front.done(labels, 'root')
    with patch(f'{__name__}.object_fields', side_effect=lambda _, name: declarations[name]):
        result, report = append_control(original, schema, _Budget(), counts=(2, 1))
        assert report['stock_rows_preserved'] == 2 and report['level_bounds'] == (3, 6) and len(result) > len(original)
        try:
            append_control(result, schema, _Budget(), counts=(3, 2))
        except ValueError as error:
            assert str(error) == 'poco_native_encounter_new_id_already_exists'
        else:
            raise AssertionError('An existing private encounter ID was appended twice')
    print('Exact appended form/range, stock preservation, and duplicate encounter ID controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
