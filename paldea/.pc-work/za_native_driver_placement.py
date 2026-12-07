"""Look for a Driver selector in one original reflected PlacementNpcSpawner table."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from violet_encounter_named_selectors import object_fields, object_type
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv, index_romfs
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from tools.compare_trinity_schemas import Schema
from za_native_driver_reference import HASHLIST, HASHLIST_SHA, HISTORIES, MALE, owner_rows
from za_native_field_members import receipt
from za_native_hotel_npc_activation_slots import LABELS
from za_native_hotel_npc_template import CANONICAL
from za_native_hotel_talk_resident_owners import ACTIVATION_SHA, sealed
from za_native_station_profile_diff import bounded_bytes
from za_native_station_third_consent_trace import archive_ranges, history
from za_native_trace_packs import INPUT, PRIVATE


STEM = ('world/ik_data/field/npc_spawner/placement_npc_spawner_data/'
        'placement_npc_spawner_data/placement_npc_spawner_data_array')
DATA, REFLECTION = STEM + '.bin', STEM + '.bfbs'
QUERIES = {DATA: 0x3b0a85d15d47be66, REFLECTION: 0xd8449ec1a41c416e}
REFERENCE_SHA = '2df07aecdb4cbdb052fb586af18fab884f7e4c639d3492b1ac1d97b6d75e73f3'
MALE_SHA = 'b160ea889f823c12e777459f6bda3742a3bc85c441369e5f21858cfff51d409a'
DRIVER = 'tr0037_00_fa00_ra00_driver_m'
NAMES = {DRIVER: 'driver_template_identity', MALE: 'driver_numbered_template_path',
         MALE.removesuffix('_0.trsot') + '.trsot': 'driver_template_base_path',
         LABELS[46]: 'academy_qa_placement', 'tr0008_00_friend_m': 'academy_qa_actor'}
OWNER_LIMIT = 4 << 20


def prerequisites():
    names = bounded_bytes(HASHLIST, 16 << 20)
    if sha256(names).hexdigest() != HASHLIST_SHA:
        raise ValueError('The exact cached resource names changed')
    lines = names.splitlines()
    for path, key in QUERIES.items():
        row = f'0x{key:016X} {path}'.encode('ascii')
        if lines.count(row) != 1 or fnv(path) != key:
            raise ValueError('Expected each exact reflected-placement member once')
    reference = json.loads(sealed(PRIVATE / 'runs/paldea-za-native-driver-reference-01/child.log', REFERENCE_SHA))
    male = reference['male_template']
    literal, = male['direct_driver_or_taxi_names']
    if (male['member']['decoded_sha256'] != MALE_SHA or male['root_types'] != ['trinity_ObjectTemplate']
            or (literal['literal'], literal['slot'], literal['component_type']) != (DRIVER, 0, 'trinity_ObjectTemplate')):
        raise ValueError('The original Driver identity evidence changed')
    stage = json.loads(sealed(PRIVATE / 'runs/paldea-unified-za-hotel-npc-activation-slots-01/child.log', ACTIVATION_SHA))
    placement, = (row for row in stage['placements'] if row['original_root_ordinal'] == 46)
    if placement['direct_placement_label'] != LABELS[46] or stage['common_normalized_template_pointer'] != CANONICAL:
        raise ValueError('The native Academy placement comparison changed')


def values_field(fields):
    vectors = [field for field in fields.values() if not field['deprecated'] and not field['offset64']
               and (field['type']['base_type'], field['type']['element_type']) == (14, 15)]
    if len(vectors) != 1:
        raise ValueError('Expected one reflected placement table vector')
    return vectors[0]


def exact_roles(row, fields):
    hits = {}
    for name, field in fields.items():
        if field['type']['base_type'] != 13 or field['deprecated'] or field['offset64']:
            continue
        at = row.pointer(field['id'])
        if at is None:
            continue
        width = row.reader.unpack('I', at)
        if not 0 < width <= 240:
            continue
        value = row.reader.raw_string(at).decode('utf-8')
        if value in NAMES:
            hits[name] = NAMES[value]
    return hits


def project(data, reflection, budget):
    schema = Schema(reflection)
    if schema.file_identifier and data[4:8] != schema.file_identifier.encode('ascii'):
        raise ValueError('Original placement schema/file identifier mismatch')
    vector = values_field(object_fields(schema, schema.root_name))
    row_type = object_type(schema, vector, 14, 15)
    fields = object_fields(schema, row_type)
    reader = _Reader(memoryview(data), budget)
    paths = [(at, (i,)) for i, at in enumerate(reader.root.vector(vector['id'], 4096, required=True))]
    # Native spawner arrays also use a reflected values vector of per-area roots.
    if 'root' in fields and (fields['root']['type']['base_type'], fields['root']['type']['element_type']) == (14, 15):
        nested = values_field(fields)
        parents = paths
        paths = []
        for parent, path in parents:
            table = reader.table(parent)
            for i, at in enumerate(table.vector(nested['id'], 4096)):
                paths.append((at, (*path, i)))
            if len(paths) > 8192:
                raise ValueError('The exact placement table exceeded the reflected row bound')
        row_type = object_type(schema, nested, 14, 15)
        fields = object_fields(schema, row_type)
    if not paths or len({at for at, _ in paths}) != len(paths):
        raise ValueError('The original placement table is empty or contains aliased rows')
    matches = [{'path': path, 'reflected_field_roles': hits} for at, path in paths
               if (hits := exact_roles(reader.table(at), fields))]
    if len(matches) > 24:
        raise ValueError('The exact Driver and QA placement name inventory exceeded its limit')
    return {'row_type': row_type, 'row_count': len(paths),
            'declared_fields': {name: field['type']['base_type'] for name, field in fields.items()},
            'exact_string_matches': matches}


def probe():
    prerequisites()
    traces = {run: archive_ranges(history(run, pins, authored_prefix='unified-za-')[1])
              for run, pins in HISTORIES.items()}
    setup = receipt(INPUT / 'input-receipt.json')
    if not all(setup[key] is True for key in ('offline', 'both_inputs_ready', 'source_files_unchanged')):
        raise ValueError('Expected unchanged offline native references')
    image = INPUT / 'za/romfs.bin'
    stamp, budget = source_stamp(image), _Budget()
    budget.deadline = monotonic() + 23
    if image.resolve(strict=True) != image:
        raise ValueError('Expected the direct private stock resource image')
    owners = archive_members(image, stamp[0], set(QUERIES.values()), budget)
    loose = {row['path'] for row in index_romfs(image) if row['path'] in QUERIES}
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        rows = owner_rows(QUERIES, owners, loose, archive, traces)
        if any('owner' not in row for row in rows):
            raise ValueError('Expected unique owners for the two exact reflected placement members')
        widths = {row['owner']: row['owner_span'][1] for row in rows}
        if sum(widths.values()) > OWNER_LIMIT:
            raise ValueError('The two stock placement owner extents exceed the admitted total')
        raw = []
        for row in rows:
            owner, path = row['owner'], row['logical_path']
            archive.read_pack(owner, maximum_width=OWNER_LIMIT)
            entry, payload, error = read_member(archive, owner, QUERIES[path], 2 << 20)
            if error:
                raise ValueError('The exact reflected placement member could not be decoded within its limit')
            row['member'] = entry
            raw.append(payload)
        result = project(*raw, budget)
        if set(archive.opened) != widths.keys() or archive.total_read != sum(widths.values()):
            raise ValueError('The admitted placement owner read scope changed')
    if source_stamp(image) != stamp:
        raise ValueError('The original asset image changed')
    return {'kind': 'za_stock_driver_reflected_placement', 'exact_members': rows, 'selector': result,
            'decoded_member_count': 2, 'native_actor_selection_verified': False, 'game_payload_emitted': False}


def self_test():
    from types import SimpleNamespace

    text, integer = {'base_type': 13}, {'base_type': 10}
    fields = {name: {'type': type_, 'id': i, 'deprecated': False, 'offset64': False}
              for i, (name, type_) in enumerate({'exact': text, 'prefix': text, 'opaque': integer}.items())}
    raw = {8: DRIVER.encode('ascii'), 16: (DRIVER + '_extra').encode('ascii')}
    row = SimpleNamespace(pointer=lambda slot: [8, 16][slot], reader=SimpleNamespace(
        unpack=lambda _type, at: len(raw[at]), raw_string=raw.__getitem__))
    assert exact_roles(row, fields) == {'exact': 'driver_template_identity'}
    print('Exact reflected Driver role, substring and numeric-field negative checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), indent=2), flush=True)
