"""Compare one Compass trainer roster to the exact original by typed trainer ID."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
from hashlib import file_digest, sha256
import json
from math import isfinite
from pathlib import Path
import re
from struct import calcsize, pack, unpack
import sys
from time import monotonic
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import _Budget, _Reader, fnv, index_romfs
from story_violet_encounter_setting_member import IMAGE, verified_source
from tools.compare_trinity_schemas import Schema
from violet_compass_encounter_compat import ZIP, ZIP_SHA, ZIP_SIZE, checked_fields
from violet_encounter_named_selectors import SCALAR, object_fields, object_type
from violet_scene_dependencies import Archive, archive_members
from violet_scene_enrollment_attribution import PRIVATE, bounded, require
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp


DATA_PATH = 'world/data/trainer/trdata/trdata_array.bin'
SCHEMA_PATH = DATA_PATH.removesuffix('.bin') + '.bfbs'
KEYS = {DATA_PATH: 0xc9ba95bbe9b76e05, SCHEMA_PATH: 0xcbca4d4e4d71c1c3}
ZIP_MEMBER = 'romfs/' + DATA_PATH
ZIP_WIDTH, ZIP_CRC = 1_013_312, 0x5169ea27
OWNER_LIMIT, STOCK_LIMIT, SCHEMA_LIMIT = 12 << 20, 4 << 20, 384 << 10
ROW_LIMIT, NESTED_VECTOR_LIMIT, DEPTH_LIMIT = 8192, 256, 5
ID_NAMES = {'id', 'trainerid', 'trid', 'trainerdataid', 'trdataid', 'trainerkey', 'trkey'}
PRIOR = PRIVATE / 'runs/paldea-violet-compass-trainer-compat-01/child.log'
PRIOR_SHA = 'e617d7b697040bf376f10070768a1cfcb048655a274645c55e31167f4d8e4c73'


def original(budget, pin=None, *, keys=KEYS, data_limit=STOCK_LIMIT):
    stamp, _ = verified_source()
    require(len(keys) == 2 and all(fnv(path) == key for path, key in keys.items()), 'compass_trainer_exact_path_hash_changed')
    found = archive_members(IMAGE, stamp[0], set(keys.values()), budget)
    loose = {row['path'] for row in index_romfs(IMAGE)} & keys.keys()
    owners = {path: found[key] for path, key in keys.items()}
    origin = {path: {'key': f'{key:016x}', 'indexed_owner_count': len(owners[path]), 'also_loose': path in loose}
              for path, key in keys.items()}
    if pin is not None:
        require(all(owners[path] == [pin[path]['owner']] and not origin[path]['also_loose'] for path in keys),
                'compass_trainer_pinned_unique_origins_changed')
    if loose or any(len(group) != 1 for group in owners.values()):
        require(source_stamp(IMAGE) == stamp, 'compass_trainer_stock_source_changed')
        return origin, None
    payloads = {}
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        for path, key in sorted(keys.items(), key=lambda item: not item[0].endswith('.bfbs')):
            limit = SCHEMA_LIMIT if path.endswith('.bfbs') else data_limit
            owner, = owners[path]
            start, width = archive.packs[fnv(owner)]
            require(0 < width <= OWNER_LIMIT, 'compass_trainer_exact_owner_read_bound')
            if pin is not None:
                expected = pin[path]
                require((start, width) == (expected['archive_start'], expected['archive_width'])
                        and 0 < expected['decoded_bytes'] <= limit, 'compass_trainer_pinned_extent_changed')
                limit = expected['decoded_bytes']
            archive.read_pack(owner, maximum_width=OWNER_LIMIT)
            meta, payload, refusal = read_member(archive, owner, key, limit)
            require(refusal is None and meta['member_hash'] == f'{key:016x}'
                    and 0 < len(payload) == meta['decoded_size_declared'] <= limit,
                    'compass_trainer_exact_member_read_bound_or_codec')
            origin[path].update(owner=owner, archive_start=start, archive_width=width, decoded_bytes=len(payload),
                                decoded_sha256=meta['decoded_sha256'])
            payloads[path] = payload
        unique = {group[0] for group in owners.values()}
        require(set(archive.opened) == unique and archive.total_read <= 2 * OWNER_LIMIT
                and source_stamp(IMAGE) == stamp and (pin is None or origin == pin),
                'compass_trainer_stock_owner_scope_or_source_changed')
    return origin, payloads


def donor(member=ZIP_MEMBER, width=ZIP_WIDTH, crc=ZIP_CRC):
    stamp = source_stamp(ZIP)
    require(stamp[0] == ZIP_SIZE, 'compass_trainer_supplied_zip_size_changed')
    with ZIP.open('rb') as stream:
        require(file_digest(stream, 'sha256').hexdigest() == ZIP_SHA, 'compass_trainer_supplied_zip_digest_changed')
        with ZipFile(stream) as archive:
            listing = archive.infolist()
            require(len(listing) <= 4096, 'compass_trainer_zip_directory_bound')
            entry, = (row for row in listing if row.filename.casefold() == member.casefold())
            require(entry.filename == member and (entry.file_size, entry.CRC) == (width, crc)
                    and not entry.flag_bits & 1, 'compass_trainer_exact_zip_member_metadata_changed')
            with archive.open(entry) as source:
                payload = source.read(width + 1)
    require(len(payload) == width and source_stamp(ZIP) == stamp, 'compass_trainer_zip_or_member_changed')
    return payload


def row_vector(schema):
    root = object_fields(schema, schema.root_name)
    vectors = [field for field in root.values() if not field['deprecated'] and not field['offset64']
               and (field['type']['base_type'], field['type']['element_type']) == (14, 15)]
    require(len(vectors) == 1, 'compass_trainer_no_unique_reflected_roster_vector')
    vector, = vectors
    row = object_type(schema, vector, 14, 15)
    return vector['id'], row, object_fields(schema, row)


def trainer_layout(schema):
    slot, row, fields = row_vector(schema)
    annotated = [name for name, field in fields.items() if field['key']]
    candidates = annotated or [name for name in fields if name.casefold().replace('_', '') in ID_NAMES]
    require(len(candidates) == 1, 'compass_trainer_no_unique_reflected_identity')
    identity, = candidates
    field = fields[identity]
    require(field['type']['base_type'] in (*range(3, 11), 13) and not field['offset64'] and not field['deprecated'],
            'compass_trainer_identity_has_unsupported_type')
    return slot, row, field, 'bfbs_key' if annotated else 'named_reflected_id'


def keyed_rows(payload, schema, layout, budget, *, grouped):
    vector_slot, _, identity, _ = layout
    require(not schema.file_identifier or payload[4:8] == schema.file_identifier.encode('ascii'),
            'compass_trainer_file_identifier_mismatch')
    reader = _Reader(memoryview(payload), budget)
    locations = reader.root.vector(vector_slot, ROW_LIMIT, required=True)
    require(0 < len(locations) == len(set(locations)), 'compass_trainer_empty_or_aliased_roster')
    rows = {}
    missing = 0
    slot, base = identity['id'], identity['type']['base_type']
    width = 4 if base == 13 else calcsize(SCALAR[base])
    for at in locations:
        row = reader.table(at)
        cell = row.field(slot, width, required=not grouped)
        if cell is None:
            missing += 1
            continue
        if base == 13:
            target = reader.indirect(cell)
            if grouped and reader.unpack('I', target) == 0:
                require(reader.unpack('B', target + 4) == 0, 'compass_trainer_empty_identity_terminator_invalid')
                missing += 1
                continue
            value = reader.raw_string(target)
            require(0 < len(value) <= 160 and value == value.strip(), 'compass_trainer_identity_string_extent_or_shape')
        else:
            value = reader.unpack(SCALAR[base], cell)
            require(value >= 0, 'compass_trainer_negative_identity')
        require(grouped or value not in rows, 'compass_trainer_identity_not_unique')
        rows.setdefault(value, []).append(at)
    return reader, rows, missing


def signatures(schema, reader, row_type):
    by_hash = {obj['name_sha256']: name for name, obj in schema.objects.items()}
    positions = {name: at for at, name in schema.object_positions.items()}

    @cache
    def descriptors(name):
        declared = object_fields(schema, name)
        reflection = schema.reader.table(positions[name])
        raw = {field.scalar(2, 'H'): field for at in reflection.vector(1, 64, required=True)
               for field in (schema.reader.table(at),)}
        result = []
        for field in declared.values():
            kind = field['type']
            base, element = kind['base_type'], kind['element_type']
            ref = kind['index_reference']
            obj = by_hash.get(ref['name_sha256']) if ref and ref['kind'] == 'object' else None
            if field['offset64'] or base not in (*SCALAR, 13, 14, 15) or (base == 14 and element not in (*SCALAR, 13, 15)):
                raise ValueError('compass_trainer_unsupported_reflected_value_shape')
            if 15 in (base, element):
                require(obj is not None, 'compass_trainer_reflected_child_type_missing')
            default = field['default_integer'] if base in SCALAR and not field['optional'] else None
            if default is not None and base in (11, 12):
                fmt = '<' + SCALAR[base]
                default, = unpack(fmt, pack(fmt, raw[field['id']].scalar(5, 'd')))
            result.append((field, base, element, obj, default))
        return result

    def extent(base, obj):
        if base == 15 and schema.objects[obj]['is_struct']:
            size = schema.objects[obj]['byte_size']
            require(0 < size <= 512, 'compass_trainer_inline_struct_size_bound')
            return size
        return calcsize(SCALAR[base]) if base in SCALAR else 4

    def value(at, base, element, obj, depth):
        if base in SCALAR:
            data = reader.unpack(SCALAR[base], at)
            require((base != 2 or data in (0, 1)) and isfinite(data), 'compass_trainer_invalid_reflected_scalar')
            return data
        if base == 15 and schema.objects[obj]['is_struct']:
            return record(obj, at, depth + 1)
        target = reader.indirect(at)
        if base == 15:
            return record(obj, target, depth + 1)
        count = reader.unpack('I', target)
        if base == 13:
            require(count <= 1024, 'compass_trainer_string_bound')
            reader.check(target + 4, count + 1)
            require(reader.data[target + 4 + count] == 0, 'compass_trainer_unterminated_string')
            return bytes(reader.data[target + 4:target + 4 + count])
        require(count <= NESTED_VECTOR_LIMIT, 'compass_trainer_nested_vector_bound')
        width = extent(element, obj)
        reader.check(target + 4, width * count)
        return tuple(value(target + 4 + index * width, element, 0, obj, depth) for index in range(count))

    def record(name, at, depth):
        require(depth <= DEPTH_LIMIT, 'compass_trainer_nested_depth_bound')
        fields = descriptors(name)
        item = schema.objects[name]
        widths = {field['id']: extent(base, obj) for field, base, _, obj, _ in fields}
        inline = item['is_struct']
        if inline:
            require(at % item['alignment'] == 0 and all(field['offset'] + widths[field['id']] <= item['byte_size']
                                                        for field, *_ in fields), 'compass_trainer_inline_layout_bound')
            reader.check(at, item['byte_size'])
        else:
            row = reader.table(at)
            checked_fields(row, widths)
        values = []
        for field, base, element, obj, default in fields:
            cell = at + field['offset'] if inline else row.field(field['id'], widths[field['id']], required=field['required'])
            values.append(default if cell is None else value(cell, base, element, obj, depth))
        return tuple(values)

    return lambda at: record(row_type, at, 0)


def compare(stock, compass, schema, budget, *, grouped=False):
    layout = trainer_layout(schema)
    stock_reader, before, missing_before = keyed_rows(stock, schema, layout, budget, grouped=grouped)
    compass_reader, after, missing_after = keyed_rows(compass, schema, layout, budget, grouped=grouped)
    overlap = before.keys() & after.keys()
    require(overlap or grouped, 'compass_trainer_no_cross_source_identity_overlap')
    result = {'identity_evidence': layout[3], 'identity_slot': layout[2]['id'], 'shared_ids': len(overlap),
              'added_ids': len(after.keys() - before.keys()), 'removed_ids': len(before.keys() - after.keys())}
    for side, groups, missing in (('stock', before, missing_before), ('compass', after, missing_after)):
        result[f'{side}_rows'] = sum(map(len, groups.values())) + missing
        if grouped:
            result.update({f'{side}_distinct_ids': len(groups), f'{side}_missing_id_rows': missing,
                           f'{side}_duplicate_id_groups': sum(len(rows) > 1 for rows in groups.values())})
    change_key = 'changed_shared_id_groups' if grouped else 'changed_shared_records'
    result[change_key] = None
    if not overlap:
        return dict(result, comparison_status='reflected_id_groups_have_no_shared_ids')
    try:
        left = signatures(schema, stock_reader, layout[1])
        right = signatures(schema, compass_reader, layout[1])
        changed, unchanged_rows, stock_only_rows, compass_only_rows = 0, 0, 0, 0
        for key in overlap:
            older = Counter(left(at) for at in before[key])
            newer = Counter(right(at) for at in after[key])
            changed += older != newer
            unchanged_rows += (older & newer).total()
            stock_only_rows += (older - newer).total()
            compass_only_rows += (newer - older).total()
    except ValueError as error:
        result['comparison_status'] = 'typed_ids_verified_full_record_change_count_withheld'
        result['record_scope_reason'] = reason(error)
    else:
        result[change_key] = changed
        if grouped:
            return dict(result, comparison_status='shared_id_groups_compared_as_reflected_record_multisets',
                        unchanged_shared_id_groups=len(overlap) - changed, identical_rows_in_shared_id_groups=unchanged_rows,
                        stock_only_rows_in_shared_id_groups=stock_only_rows, compass_only_rows_in_shared_id_groups=compass_only_rows)
        result.update(comparison_status='all_shared_records_compared_by_reflected_fields',
                      unchanged_shared_records=len(overlap) - changed)
    return result


def reason(error):
    return str(error) if re.fullmatch('[a-z0-9_]{4,96}', str(error)) else type(error).__name__


def main(*, grouped=False):
    result = {'kind': 'compass_trainer_compatibility', 'zip_sha256': ZIP_SHA, 'zip_member': ZIP_MEMBER,
              'runtime_or_trainer_placement_verified': False, 'payload_output_bytes': 0}
    budget = _Budget()
    budget.deadline = monotonic() + 45
    try:
        pin = None
        if grouped:
            raw, _ = bounded(PRIOR, 16 * 1024)
            require(sha256(raw).hexdigest() == PRIOR_SHA, 'compass_trainer_prior_duplicate_receipt_digest_changed')
            previous = json.loads(raw)
            require(previous['reason'] == 'compass_trainer_identity_not_unique' and previous['zip_sha256'] == ZIP_SHA
                    and previous['zip_member'] == ZIP_MEMBER and previous['payload_output_bytes'] == 0,
                    'compass_trainer_prior_duplicate_receipt_changed')
            pin = previous['stock_member_provenance']
            result['prior_duplicate_receipt_sha256'] = PRIOR_SHA
        origin, stock = original(budget, pin)
        result['stock_member_provenance'] = origin
        if stock is None:
            result['comparison_status'] = 'exact_packed_trainer_schema_or_member_unresolved'
        else:
            result.update(compare(stock[DATA_PATH], donor(), Schema(stock[SCHEMA_PATH]), budget, grouped=grouped))
    except (KeyError, OSError, TypeError, ValueError) as error:
        result.update(comparison_status='withheld', reason=reason(error))
    print(json.dumps(result, allow_nan=False), flush=True)


def self_test():
    from probe_world_resources import REFERENCE

    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_compare_trinity_schemas import build_schema
    from test_trinity_resource_metadata import Builder

    schema = Schema(build_schema({'root': 'FixtureRoster', 'enums': [], 'objects': [
        {'name': 'FixtureRoster', 'fields': [{'name': 'values', 'id': 0, 'base': 14, 'element': 15, 'object': 'FixtureRow'}]},
        {'name': 'FixtureRow', 'fields': [{'name': 'id', 'id': 0, 'base': 7, 'key': True},
                                         {'name': 'scalar', 'id': 1, 'base': 5, 'integer': 3}]}]}))

    def fixture(rows):
        builder = Builder()
        root = builder.table({0: ('p', 0)}, 1)
        vector = builder.vector(len(rows))
        builder.ref(root, 0, vector)
        for index, (key, value) in enumerate(rows):
            fields = {} if key is None else {0: ('i', key)}
            if value is not None:
                fields[1] = ('h', value)
            builder.entry(vector, index, builder.table(fields, 2))
        return builder.finish(root)

    before = fixture([(1, None), (2, 8), (3, None)])
    after = fixture([(2, 9), (1, 3), (4, 1)])
    result = compare(before, after, schema, _Budget())
    assert result['identity_evidence'] == 'bfbs_key' and result['changed_shared_records'] == 1
    assert (result['shared_ids'], result['added_ids'], result['removed_ids'], result['unchanged_shared_records']) == (2, 1, 1, 1)
    try:
        compare(before, fixture([(1, None), (1, 3)]), schema, _Budget())
    except ValueError as error:
        assert str(error) == 'compass_trainer_identity_not_unique'
    else:
        raise AssertionError('Duplicate trainer ID accepted')
    groups = compare(fixture([(1, None), (1, 3), (2, 8), (3, None), (None, 4)]),
                     fixture([(2, 9), (1, 3), (1, 3), (4, 1), (None, 7)]), schema, _Budget(), grouped=True)
    assert (groups['stock_distinct_ids'], groups['compass_distinct_ids'], groups['stock_duplicate_id_groups'],
            groups['compass_duplicate_id_groups'], groups['stock_missing_id_rows'], groups['compass_missing_id_rows']) == (3, 3, 1, 1, 1, 1)
    assert (groups['changed_shared_id_groups'], groups['identical_rows_in_shared_id_groups'],
            groups['stock_only_rows_in_shared_id_groups'], groups['compass_only_rows_in_shared_id_groups']) == (1, 2, 1, 1)
    print('Synthetic strict IDs, default-equivalent multiset variants, missing IDs, and duplicate counts passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--grouped', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        main(grouped=args.grouped)
