"""Find Z-A's original encounter records and spawner transforms in the retained area load."""

from collections import Counter
from hashlib import sha256
import json
from math import isfinite

from probe_world_resources import _Budget, _Reader, fnv, vector
from tools.compare_trinity_schemas import Schema
from violet_encounter_named_selectors import object_fields, object_type
from violet_scene_dependencies import Archive, archive_members
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_scene_delivery import QA
from za_native_trace_packs import INPUT, PACK_ARCHIVE, trace_rows


IMAGE = INPUT / 'za/romfs.bin'
OWNER = 'arc/worldik_datafieldareaarea_configarea_config_data.bin.trpak'
SPAN = 0xB587BB80, 0x1AC980
TABLES = {
    'encounter': (
        'pokemon/encount_data/encount_data/encount_data_array',
        '4e080206c5f88707a1c01c2e3aa78d75ab362f3138e38c8677b2e90583446b49',
        '18409f98653154a9664f557539194862f2e7ee2db1e121bc7ca4328be241f62c',
    ),
    'spawner': (
        'pokemon_spawner/pokemon_spawner_data/pokemon_spawner_data_array',
        '611a5bb7e6d97e21494070cfc933d994021503f8f9b3d0591481082fce269e09',
        '64854a70d3ca4cde3de96ae990f7b30346fdecb7c4e481f505c400b08063da99',
    ),
    'transform': (
        'spawner_transform_data/pokemon_spawner_transform/pokemon_spawner_transform/pokemon_spawner_transform_array',
        '34628d8c1a8bd0fb3fdf3ecc32bd5ea593465158a7a321ee352665c05cd0b907',
        'c3d4102d3b4dc531930b4aae99c0f540d1bd334a31f7d59293c4daec8c7fb3e6',
    ),
}


def ids(table, field, cap):
    if table.pointer(field['id']) is None:
        return []
    count, at = vector(table, field['id'], 4, cap)
    reader = table.reader
    return [reader.table(reader.indirect(at + index * 4)) for index in range(count)]


def reflected_member(archive, path, expected):
    entry, data, reason = read_member(archive, OWNER, fnv(path), 2 << 20)
    if reason or sha256(data).hexdigest() != expected or entry['decoded_sha256'] != expected:
        raise ValueError('The exact source data or its paired reflection changed')
    return data


def records(archive, stem, data_sha, schema_sha, budget):
    schema = Schema(reflected_member(archive, stem + '.bfbs', schema_sha))
    root = object_fields(schema, schema.root_name)['values']
    nested = object_fields(schema, object_type(schema, root, 14, 15))['root']
    row_fields = object_fields(schema, object_type(schema, nested, 14, 15))
    data = reflected_member(archive, stem + '.bin', data_sha)
    reader = _Reader(memoryview(data), budget)
    return schema, row_fields, [row for layer in ids(reader.root, root, 128) for row in ids(layer, nested, 4096)]


def text(row, field):
    if field['type']['base_type'] != 13:
        raise ValueError('Unexpected native string role')
    return row.reader.raw_string(row.pointer(field['id'], required=True)).decode('ascii')


def number(row, field, base, fmt):
    if field['type']['base_type'] != base:
        raise ValueError('Unexpected native numeric role')
    if base == 11 and field['default_real_sha256'] != sha256(bytes(8)).hexdigest():
        raise ValueError('Unexpected native axis default')
    default = 0.0 if base == 11 else field['default_integer']
    value = row.scalar(field['id'], fmt, default)
    if not isfinite(value):
        raise ValueError('Non-finite native record')
    return value


def authored_joins(tables):
    _, fields, rows = tables['encounter']
    birds = {text(row, fields['id']) for row in rows if number(row, fields['devNo'], 7, 'i') == 661
             and number(row, fields['formNo'], 7, 'i') == 0
             and 1 <= number(row, fields['minLevel'], 7, 'i') <= number(row, fields['maxLevel'], 7, 'i') <= 100}
    schema, fields, rows = tables['transform']
    position = fields['Position']
    axes = object_fields(schema, object_type(schema, position, 15))
    transforms = Counter()
    for row in rows:
        point = row.child(position['id'], required=True)
        coordinates = tuple(number(point, axes[axis], 11, 'f') for axis in 'XYZ')
        if all(abs(value) <= 100000 for value in coordinates):
            transforms[text(row, fields['Name'])] += 1

    schema, fields, rows = tables['spawner']
    links, objects = fields['encountDataInfoList'], fields['appearanceSpawnerObjectInfoList']
    encounter = object_fields(schema, object_type(schema, links, 14, 15))
    appearance = object_fields(schema, object_type(schema, objects, 14, 15))
    matches = []
    for row in rows:
        if any(text(link, encounter['encountDataId']) in birds and number(link, encounter['weight'], 7, 'i') > 0
               for link in ids(row, links, 1024)):
            matches.extend(text(obj, appearance['objectName']) for obj in ids(row, objects, 64))
    return {'base_fletchling_definitions_with_valid_levels': len(birds),
            'matching_spawner_object_names': len(set(matches)),
            'matching_names_with_unique_position': sum(transforms[name] == 1 for name in set(matches))}


def main():
    stamp = source_stamp(IMAGE)
    budget = _Budget()
    paths = {role: ('world/ik_data/field/' + stem, data_sha, schema_sha)
             for role, (stem, data_sha, schema_sha) in TABLES.items()}
    keys = {fnv(stem + suffix) for stem, _, _ in paths.values() for suffix in ('.bfbs', '.bin')}
    owners = archive_members(IMAGE, stamp[0], keys, budget)
    if len(keys) != 6 or any(matches != [OWNER] for matches in owners.values()):
        raise ValueError('The exact native tables no longer share one directory owner')
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if archive.packs.get(fnv(OWNER)) != SPAN:
            raise ValueError('The exact area data owner changed')
        archive.read_pack(OWNER, maximum_width=SPAN[1])
        tables = {role: records(archive, *path, budget) for role, path in paths.items()}
    joins = authored_joins(tables)
    if source_stamp(IMAGE) != stamp or not all(joins.values()):
        raise ValueError('The source changed or the registered Fletchling join did not resolve')
    loaded = {}
    for number in (1, 2):
        name = f'wild-spawn-handoff-{number:02}'
        with (QA / name / 'romfs-reads.log').open('rb') as stream:
            loaded[name] = [i for i, (path, at, count, _) in enumerate(trace_rows(stream), 1)
                            if (path, at, count) == (PACK_ARCHIVE.encode('ascii'), *SPAN)]
    if any(ordinals != [11] for ordinals in loaded.values()):
        raise ValueError('The exact whole area data read did not reproduce')
    print(json.dumps({'owner': OWNER, 'whole_owner_reads': loaded,
                      'reflected_rows': {role: len(rows) for role, (_, _, rows) in tables.items()},
                      'original_encounter_to_object_to_position': joins,
                      'native_actor_creation_from_violet_verified': False}, indent=2), flush=True)


if __name__ == '__main__':
    main()
