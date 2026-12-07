"""Trace the exact Player schema reference and inspect only a fully witnessed member."""

from argparse import ArgumentParser
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_world_resources import REFERENCE, span
from story_avatar_player_template import OPENING, PACK as PLAYER_PACK
from tools.compare_trinity_schemas import Schema, SchemaError, name_hash
from violet_scene_dependencies import Archive, _Budget, archive_members, fnv, index_romfs
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_native_field_members import receipt
from za_native_station_asset_identity import archive_reads, covered_member, member_coverage, pack_was_read
from za_native_trace_packs import INPUT, PRIVATE, trace_path, trace_rows


PLAYER = 'world/ik_obj_template/character/Player_/Player_0.trsot'
PLAYER_SHA = 'b05e8db4078f6245bb5cdf195ef6737413447f75dbe7a998d64ee60abe02faa6'
SCHEMA = 'world/ik_data/field/playables/field_player/data.bfbs'
PACK_CAP, MEMBER_CAP = 512 * 1024, 256 * 1024
OBJECT_CAP, FIELD_CAP, SAMPLE_CAP = 32, 128, 32
ROLE = re.compile(r'wardrobe|dress|clothes|apparel|costume|appearance|custom|skeleton|skin|bone|joint|rig|attach|socket|model|mount|ride', re.I)


def validate_player_reference(template):
    member = template['archive_member']
    typed = template['bounded_witnesses']['typed_nodes']
    required = {
        'ik_ActorComponent': ['ik_player/player_base'],
        'trinity_PropertySheet': ['field_player_property'],
        'pe_FlatbuffersDataComponent': [SCHEMA],
        'trinity_CharacterCreationMasterComponent': [],
    }
    if (template['logical_path'] != PLAYER or template['source_unchanged'] is not True
            or template['opening_run'] != OPENING or not template['exact_encoded_member_read']['baseline_reads']
            or (member['pack'], member['member_hash'], member['decoded_sha256'])
            != (PLAYER_PACK, f'{fnv(PLAYER):016x}', PLAYER_SHA)
            or any([row['role_literals'] for row in typed if row['type'] == kind] != [words]
                   for kind, words in required.items())):
        raise ValueError('player_schema_exact_template_witness_changed')


def describe_schema(data):
    schema = Schema(data)
    names = {name_hash(name): name for name in (*schema.object_names, *schema.enum_names)}
    locations = {name: at for at, name in schema.object_positions.items()}
    todo = deque([schema.root_name])
    seen = set()
    root_fields, role_fields = [], []
    truncated = False
    while todo and len(seen) < OBJECT_CAP:
        name = todo.popleft()
        if name in seen:
            continue
        seen.add(name)
        todo.extend(target for kind, target in sorted(schema.edges[('object', name)]) if kind == 'object')
        obj = schema.objects[name]
        if len(obj['fields']) > FIELD_CAP:
            truncated = True
            continue
        by_id = {field['id']: field for field in obj['fields']}
        for at in schema.reader.table(locations[name]).vector(1, FIELD_CAP, required=True):
            table = schema.reader.table(at)
            field_name = table.name()
            field = by_id[table.scalar(2, 'H')]
            if name_hash(field_name) != field['name_sha256']:
                raise ValueError('player_schema_reflection_field_identity_changed')
            kind = field['type']
            target = kind['index_reference']
            target_name = names.get(target.get('name_sha256')) if target else None
            row = {'object': name, 'field': field_name, 'field_id': field['id'],
                   'base_type': kind['base_type'], 'element_type': kind['element_type'], 'target': target_name}
            if name == schema.root_name and len(root_fields) < SAMPLE_CAP:
                root_fields.append(row)
            if ROLE.search(field_name) or target_name is not None and ROLE.search(target_name):
                if len(role_fields) < SAMPLE_CAP:
                    role_fields.append(row)
                else:
                    truncated = True
    return {'root_type': schema.root_name, 'object_count': len(schema.object_names), 'objects_inspected': len(seen),
            'root_fields': root_fields, 'appearance_attachment_and_rig_fields': role_fields,
            'field_report_truncated': truncated or bool(todo) or len(schema.objects[schema.root_name]['fields']) > SAMPLE_CAP,
            'field_definitions_only': True, 'live_values_or_mount_bind_verified': False}


def locate(image, stamp, budget):
    key = fnv(SCHEMA)
    owners = archive_members(image, stamp[0], {key}, budget)[key]
    loose = [row for row in index_romfs(image) if row['path'] == SCHEMA]
    if len(owners) + len(loose) != 1:
        return {'status': 'no_unique_exact_storage_owner', 'archive_owners': owners, 'loose_matches': len(loose)}, None
    if loose:
        row, = loose
        trace = trace_path(PRIVATE / 'unified-za-qa' / OPENING / 'romfs-reads.log')
        with trace.open('rb') as stream:
            reads = [(ordinal, offset, offset + width, millis)
                     for ordinal, (path, offset, width, millis) in enumerate(trace_rows(stream), 1)
                     if path == SCHEMA.encode('ascii') and width and offset + width <= row['size']]
        coverage = covered_member(reads, 0, row['size'])
        report = {'storage': 'exact_loose_file', 'size': row['size'], 'opening_full_coverage': coverage}
        if not coverage or not 0 < row['size'] <= MEMBER_CAP:
            return dict(report, status='loose_coverage_or_size_unverified'), None
        with image.open('rb') as stream:
            data = span(stream, row['offset'], row['size'], 0, stamp[0])
        return dict(report, status='loose_member_read'), data

    owner, = owners
    report = {'storage': 'exact_packed_member', 'owner_pack': owner, 'member_hash': f'{key:016x}'}
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        interval = archive.packs.get(fnv(owner))
        reads = archive_reads(OPENING, archive.end - archive.start)
        if interval is None or not 0 < interval[1] <= PACK_CAP or not pack_was_read(interval, reads):
            return dict(report, status='owner_not_opening_read_or_pack_limit'), None
        coverage = member_coverage(archive, owner, SCHEMA, reads)
        if not coverage:
            return dict(report, status='encoded_member_not_fully_read'), None
        entry, data, error = read_member(archive, owner, key, MEMBER_CAP)
        if error or archive.total_read != interval[1] or entry['encoded_bytes'] != coverage['encoded_size']:
            raise ValueError('player_schema_exact_member_decode_refused')
        return dict(report, status='packed_member_decoded', opening_full_coverage=coverage, archive_member=entry), data


def probe():
    validate_player_reference(receipt(INPUT / 'story-avatar-player-template-01.json'))
    opening = receipt(PRIVATE / 'unified-za-qa' / OPENING / 'receipt.json')
    if opening['exit_code'] != 0 or not all(opening[field] for field in (
            'known_host_and_game_library', 'staged_romfs_mounted', 'source_romfs_unchanged', 'game_render_series_complete')):
        raise ValueError('player_schema_opening_receipt_changed')
    image = INPUT / 'za/romfs.bin'
    stamp = source_stamp(image)
    budget = _Budget()
    budget.deadline = monotonic() + 14
    report, data = locate(image, stamp, budget)
    reflected = None
    if data is not None:
        report['decoded_sha256'] = sha256(data).hexdigest()
        try:
            reflected = describe_schema(data)
        except SchemaError as error:
            report['reflection_status'] = str(error)
    budget.check()
    if source_stamp(image) != stamp:
        raise ValueError('player_schema_source_changed')
    result = {'schema_path': SCHEMA, 'opening_run': OPENING, 'exact_player_template_sha256': PLAYER_SHA,
              'lookup': report, 'reflection': reflected, 'source_unchanged': True,
              'player_property_and_creation_roles_without_exact_paths': ['field_player_property', 'trinity_CharacterCreationMasterComponent']}
    with (INPUT / 'story-avatar-player-schema-01.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(json.dumps({'exact_schema_storage_status': report['status'], 'reflection_validated': reflected is not None,
                      'attachment_or_rig_fields': len(reflected['appearance_attachment_and_rig_fields']) if reflected else 0}), flush=True)


def self_test():
    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_compare_trinity_schemas import build_schema, definitions

    definition = definitions()
    definition['objects'][0]['fields'][0]['name'] = 'wardrobeSocket'
    result = describe_schema(build_schema(definition))
    assert result['appearance_attachment_and_rig_fields'][0]['field'] == 'wardrobeSocket'
    assert result['appearance_attachment_and_rig_fields'][0]['target'] == 'Private.Child'
    assert covered_member([(1, 0, 8, 1)], 0, 8)
    assert not covered_member([(1, 0, 7, 1)], 0, 8)
    print('Player schema probe fixture passed.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        probe()


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z_]{4,80}', str(error)) else None
        print(json.dumps({'player_schema_probe_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
