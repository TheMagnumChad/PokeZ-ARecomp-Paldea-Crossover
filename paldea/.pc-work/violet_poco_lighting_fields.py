"""Project field roles from one trace-authenticated Violet terrain lighting owner."""

from argparse import ArgumentParser
import json
from pathlib import Path, PurePosixPath
import re
from struct import calcsize
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import _Budget, _Reader, fnv, index_romfs
from story_violet_encounter_setting_member import IMAGE, verified_source
from tools.compare_trinity_schemas import BASE_TYPES, Schema
from violet_compass_encounter_compat import checked_fields
from violet_encounter_named_selectors import SCALAR, object_fields
from violet_poco_lighthouse_cliff import ARRIVAL_JOB, ARRIVAL_SHA
from violet_poco_terrain_bounds import sealed_report
from violet_poco_terrain_root import flatten
from violet_poco_terrain_world_frame import LIGHT
from violet_scene_dependencies import Archive, archive_members
from violet_scene_enrollment_attribution import require
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp


SPAN = 2095689760, 783792
PATHS = ('field_graphic/terrain_env/envter_05_01.trlgt', 'field_graphic/terrain_env/env/ter_05_01.trlgt')
SCHEMA_PATHS = tuple(str(PurePosixPath(path).with_suffix('.bfbs')) for path in PATHS)
LIGHT_LIMIT, SCHEMA_LIMIT = 4 << 20, 384 << 10
ROLE_WORDS = {'time', 'phase', 'weather', 'morning', 'noon', 'evening', 'night', 'dawn', 'dusk', 'hour', 'blend', 'keyframe'}


def exact_paths(catalogue, loose):
    require(all(flatten(path) == LIGHT for path in PATHS), 'violet_poco_light_owner_suffix_spelling_changed')
    available = [path for path in PATHS if catalogue[fnv(path)] == [LIGHT] and path not in loose]
    if len(available) != 1 or any(len(catalogue[fnv(path)]) > 1 or path in loose for path in PATHS):
        return None, None
    path, = available
    companion = str(PurePosixPath(path).with_suffix('.bfbs'))
    return path, companion if catalogue[fnv(companion)] == [LIGHT] and companion not in loose else None


def typed_roles(payload, reflection, budget):
    schema = Schema(reflection)
    identifier = schema.file_identifier
    require(not identifier or payload[4:8] == identifier.encode('ascii'), 'violet_poco_light_companion_identifier_mismatch')
    fields = object_fields(schema, schema.root_name)
    reader = _Reader(memoryview(payload), budget)
    widths = {}
    for field in fields.values():
        shape = field['type']
        base = shape['base_type']
        require(not field['offset64'] and base in (*SCALAR, 13, 14, 15), 'violet_poco_light_companion_storage_shape_unknown')
        width = calcsize(SCALAR[base]) if base in SCALAR else 4
        if base == 15:
            ref = shape['index_reference']
            require(ref and ref['kind'] == 'object', 'violet_poco_light_companion_object_type_missing')
            target, = (row for row in schema.objects.values() if row['name_sha256'] == ref['name_sha256'])
            if target['is_struct']:
                width = target['byte_size']
                require(0 < width <= 512, 'violet_poco_light_companion_inline_width_bound')
        widths[field['id']] = width
    checked_fields(reader.root, widths)
    named = []
    for name, field in fields.items():
        words = re.sub(r'([a-z])([A-Z])', r'\1_\2', name).casefold().split('_')
        if not ROLE_WORDS.intersection(words):
            continue
        require(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}', name), 'violet_poco_light_companion_field_name_shape')
        slot = field['id']
        named.append({'field': name, 'slot': slot, 'type': BASE_TYPES[field['type']['base_type']],
                      'present': reader.root.field(slot, widths[slot]) is not None})
    return {'root_type': schema.root_name, 'identifier_verified': bool(identifier), 'declared_root_field_count': len(fields),
            'root_named_time_weather_or_blend_fields': named}


def probe():
    receipt = sealed_report(ARRIVAL_JOB, ARRIVAL_SHA)
    exact, = (row for row in receipt['candidate_owners'] if row['owner'] == LIGHT)
    require((exact['archive_start'], exact['indexed_bytes'], exact['first_read_ordinals'])
            == (*SPAN, {'fly': 2890, 'trail': 2769}) and receipt['pack_payloads_opened'] == 0,
            'violet_poco_light_exact_native_trace_changed')
    before, _ = verified_source()
    budget = _Budget()
    budget.deadline = monotonic() + 20
    paths = (*PATHS, *SCHEMA_PATHS)
    keys = {fnv(path) for path in paths}
    require(len(keys) == len(paths), 'violet_poco_light_path_key_collision')
    catalogue = archive_members(IMAGE, before[0], keys, budget)
    loose = {row['path'] for row in index_romfs(IMAGE) if row['path'] in paths}
    path, schema_path = exact_paths(catalogue, loose)
    result = {'kind': 'violet_poco_lighting_field_projection', 'exact_native_lighting_delivery': exact,
              'arrival_receipt_sha256': ARRIVAL_SHA, 'candidate_catalogue_owner_counts': {p: len(catalogue[fnv(p)]) for p in paths},
              'member_bodies_decoded': 0, 'values_emitted': 0, 'weather_or_clock_runtime_behavior_verified': False}
    if path is None:
        require(source_stamp(IMAGE) == before, 'violet_poco_light_original_source_changed')
        return dict(result, status='no_unique_exact_lighting_member_path')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        require(archive.packs.get(fnv(LIGHT)) == SPAN, 'violet_poco_light_exact_owner_extent_changed')
        archive.read_pack(LIGHT, maximum_width=SPAN[1])
        record, payload, refused = read_member(archive, LIGHT, fnv(path), LIGHT_LIMIT)
        result.update(logical_path=path, lighting_member=record)
        if refused:
            result.update(status='lighting_member_decode_withheld', refusal=refused)
        else:
            require(record['member_hash'] == f'{fnv(path):016x}', 'violet_poco_light_exact_member_key_changed')
            result.update(member_bodies_decoded=1, status='no_exact_same_owner_companion_schema')
            try:
                root = _Reader(memoryview(payload), budget).root
                result['bounded_root_table_shape'] = {'present_slots': [i for i, offset in enumerate(root.slots) if offset],
                                                      'inline_record_bytes': root.byte_size}
            except ValueError:
                budget.check()
            if schema_path is not None:
                entry, body, error = read_member(archive, LIGHT, fnv(schema_path), SCHEMA_LIMIT)
                result.update(companion_schema_path=schema_path, companion_schema_member=entry)
                if error:
                    result.update(status='exact_companion_schema_decode_withheld', refusal=error)
                else:
                    result['member_bodies_decoded'] += 1
                    try:
                        result.update(typed_roles(payload, body, budget), status='exact_companion_bfbs_root_projection')
                    except ValueError:
                        budget.check()
                        result['status'] = 'exact_companion_schema_root_projection_withheld'
        require(set(archive.opened) == {LIGHT} and archive.total_read == SPAN[1] and source_stamp(IMAGE) == before,
                'violet_poco_light_exact_owner_scope_or_source_changed')
    return result


def self_test():
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_compare_trinity_schemas import build_schema
    from test_trinity_resource_metadata import Builder

    catalogue = {fnv(path): [] for path in (*PATHS, *SCHEMA_PATHS)}
    catalogue[fnv(PATHS[0])] = catalogue[fnv(SCHEMA_PATHS[0])] = [LIGHT]
    assert exact_paths(catalogue, set()) == (PATHS[0], SCHEMA_PATHS[0])
    assert exact_paths(catalogue, {PATHS[0]}) == (None, None)
    catalogue[fnv(PATHS[1])] = [LIGHT]
    assert exact_paths(catalogue, set()) == (None, None)
    schema = build_schema({'root': 'FixtureLight', 'enums': [], 'objects': [
        {'name': 'FixtureLight', 'fields': [{'name': 'weatherPhase', 'id': 0, 'base': 7},
                                           {'name': 'fineValue', 'id': 1, 'base': 7}]}]})
    fixture = Builder()
    data = fixture.finish(fixture.table({0: ('i', 99), 1: ('i', 37)}, 2))
    assert typed_roles(data, schema, _Budget())['root_named_time_weather_or_blend_fields'] == [
        {'field': 'weatherPhase', 'slot': 0, 'type': 'Int', 'present': True}]
    print('Synthetic exact path/owner, ambiguity refusal, and field-role projection passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
