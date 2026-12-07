"""Bind the Academy's inherited native point-light file to exact read and schema evidence."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import PurePosixPath
from time import monotonic

from probe_world_resources import _Budget, _Reader, fnv, index_romfs
from tools.compare_trinity_schemas import Schema
from violet_encounter_named_selectors import object_fields
from violet_scene_dependencies import Archive, archive_members
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_academy_area_registry import FILE, IMAGE
from za_academy_lobby_light import BASE, BASE_REGISTRY, BASE_RECEIPT_SHA, HOTEL_LIGHT, admitted_baseline, require
from za_native_scene_delivery import QA
from za_native_station_asset_identity import covered_member, member_coverage
from za_native_station_profile_diff import bounded_bytes
from za_native_trace_packs import PACK_ARCHIVE, trace_rows


ORIGINAL_STEM = 'env_t1_i001_pointlight'
FOLDER = PurePosixPath('light/env') / ORIGINAL_STEM
LOGICAL = str(FOLDER / f'{ORIGINAL_STEM}.trlgt')
ALIASED_STEM = 'env_p1_acad_pointlight'
ALIAS = str(PurePosixPath('light/env') / ALIASED_STEM / f'{ALIASED_STEM}.trlgt')
SCHEMAS = tuple(str(FOLDER / leaf) for leaf in (f'{ORIGINAL_STEM}.bfbs', f'{ORIGINAL_STEM}.trlgt.bfbs'))
IRRADIANCE = tuple(str(FOLDER / f'irradiancevolume_t1_i001_{n}.bntx') for n in (1, 2, 3))
KEY = 0x1A88E170D4C3113C
TRACE_PINS = {BASE: (BASE_RECEIPT_SHA, 'c45ce1e35ebd96dc39680d0aa78cde584bcb062f6859e8e498a1a3e8c6305aa3'),
              'supplied-hotel-enter-01': ('a01640450b78efbbe2564e079686ea39ce314b17bb489d30b673e4843cd06dd5',
                                          'e881f2cadb5e330a83a0505ba4047f7c6313c5fa162b4ef1d7257f4def32b964')}
PEER_JOB = 'hotel-elevator-2f-reload-01'
PEER_PINS = {PEER_JOB: ('19bd75fd262b0b4d95231c1a6f1c2163d41da299e06a2798a41f575122841062',
                        'f677e7fc99d7f8de15b55bc47e2d9661be7fd7ea305f01d406ba0a689b48a4ab')}
PEER_LIGHT_PATH = 'light/env/env_t1_i001_4/env_t1_i001_4.trlgt'
PEER_LIGHT_KEY = 0xE1DF0B7723A21A74
SOURCE_REPORT = 'paldea-unified-za-academy-point-light-source-01'
SOURCE_REPORT_SHA = '3ae156ce765aecefe1fc91a9b04d5a75d19a12a2a115225effd450f1d68c238c'
OWNER_CAP, LIGHT_CAP, SCHEMA_CAP = 8 << 20, 256 << 10, 256 << 10
INTENSITY_FIELDS = {'intensity', 'pointlightintensity', 'lightintensity', 'luminousintensity'}


def archive_reads(stream, archive_size):
    result = []
    for index, (path, start, size, ms) in enumerate(trace_rows(stream), 1):
        if path == PACK_ARCHIVE.encode('ascii'):
            require(start + size <= archive_size, 'The sealed native archive read exceeded its source')
            if size:
                result.append((index, start, start + size, ms))
    return result


def trace(run, archive_size, pins=TRACE_PINS):
    receipt_digest, trace_digest = pins[run]
    raw = bounded_bytes(QA / run / 'receipt.json', 64 << 10)
    require(sha256(raw).hexdigest() == receipt_digest, 'The exact completed Academy or Hotel receipt changed')
    receipt = json.loads(raw)
    require(receipt['exit_code'] == 0 and all(receipt[key] is True for key in (
        'known_host_and_game_library', 'game_render_series_complete', 'source_romfs_unchanged', 'staged_romfs_mounted',
    )), 'Expected the sealed native Academy or Hotel control')
    raw = bounded_bytes(QA / run / 'romfs-reads.log', 2 << 20)
    require(sha256(raw).hexdigest() == trace_digest, 'The exact Academy or Hotel trace changed')
    return archive_reads(BytesIO(raw), archive_size)


def peer_policy():
    from za_native_hotel_saved_pose_compare import released_report

    previous = released_report(SOURCE_REPORT, SOURCE_REPORT_SHA)
    old = previous['complete_encoded_light_member_reads'][BASE]
    require(previous['logical_path'] == LOGICAL and previous['light_member']['decoded_size_declared'] == 4088
            and previous['light_member']['member_hash'] == f'{KEY:016x}' and old['baseline_reads']
            and fnv(PEER_LIGHT_PATH) == PEER_LIGHT_KEY, 'The released inherited light or exact native 2F key changed')
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 20
    owners = archive_members(IMAGE, stamp[0], {PEER_LIGHT_KEY}, budget)[PEER_LIGHT_KEY]
    require(len(owners) == 1 and owners[0] != previous['owner']
            and all(row['path'] != PEER_LIGHT_PATH for row in index_romfs(IMAGE)),
            'The 2F light must keep its own exact original archive owner')
    owner, = owners
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        size = archive.end - archive.start
        reads = trace(PEER_JOB, size, PEER_PINS)
        start, width = archive.packs[fnv(owner)]
        archive.read_pack(owner, maximum_width=OWNER_CAP)
        delivered = member_coverage(archive, owner, PEER_LIGHT_PATH, reads)
        require(delivered is not None, 'The exact replacement point-light member has no complete stock 2F delivery')
        entry, body, refusal = read_member(archive, owner, PEER_LIGHT_KEY, LIGHT_CAP)
        require(not refusal and entry['member_hash'] == f'{PEER_LIGHT_KEY:016x}' and len(body) == entry['decoded_size_declared']
                and source_stamp(IMAGE) == stamp and set(archive.opened) == {owner} and archive.total_read == width,
                'The replacement point-light descriptor changed or could not be read within scope')
        try:
            shape = root_shape(body, budget)
        except ValueError:
            budget.check()
            shape = {'status': 'bounded_flatbuffer_root_withheld'}
    return {'logical_path': PEER_LIGHT_PATH, 'owner': owner, 'owner_archive_span': [start, width],
            'exact_stock_2f_trace_sha256': PEER_PINS[PEER_JOB][1], 'stock_2f_encoded_delivery': delivered,
            'member': entry, 'bounded_native_shape': shape, 'archive_bytes': size,
            'matched_academy_original_encoded_range': [old[k] for k in ('archive_offset', 'encoded_size')],
            'source_light_payloads_changed': 0, 'typed_intensity_or_radius_comparison_available': False}


def peer_readback(run, proof):
    from za_native_trace_packs import trace_path

    with trace_path(run / 'romfs-reads.log').open('rb') as stream:
        reads = archive_reads(stream, proof['archive_bytes'])
    selected = proof['stock_2f_encoded_delivery']
    new = covered_member(reads, selected['archive_offset'], selected['encoded_size'])
    old = covered_member(reads, *proof['matched_academy_original_encoded_range'])
    return {'replacement_complete_encoded_reads': new, 'original_point_light_complete_encoded_reads': old,
            'native_replacement_light_delivered': bool(new)}


def root_shape(payload, budget):
    """Report only the direct FlatBuffer table structure."""
    reader = _Reader(memoryview(payload), budget)
    table = reader.root
    present = [slot for slot, offset in enumerate(table.slots) if offset]
    require(len(table.slots) <= 24, 'The exact native point-light root exceeds the structural probe')
    arrays = []
    for slot in present:
        try:
            targets = table.vector(slot, 128, required=True)
            if len(targets) != len(set(targets)):
                continue
            shapes = [reader.table(at) for at in targets]
            if shapes:
                arrays.append({'slot': slot, 'direct_table_count': len(shapes),
                               'verified_unique_table_widths': sorted({row.byte_size for row in shapes})})
        except ValueError:
            budget.check()
    return {'present_slots': present, 'root_table_bytes': table.byte_size, 'bounded_direct_table_vectors': arrays}


def schema_roles(body, reflection):
    schema = Schema(reflection)
    identifier = schema.file_identifier
    require(not identifier or body[4:8] == identifier.encode('ascii'), 'The light schema identifier does not match the payload')
    roles = []
    for name in schema.objects:
        for field, info in object_fields(schema, name).items():
            if field.replace('_', '').casefold() in INTENSITY_FIELDS and info['type']['base_type'] == 11 and not info['offset64']:
                roles.append({'table': name, 'field': field, 'slot': info['id'], 'inline_struct': schema.objects[name]['is_struct']})
    require(len(roles) <= 16, 'The exact light declaration has too many intensity candidates')
    return {'root_type': schema.root_name, 'nominal_f32_intensity_fields': roles, 'instance_roles_verified': False}


def inspect():
    admitted_baseline()
    registry = bounded_bytes(QA / BASE / 'data' / FILE, BASE_REGISTRY[0])
    require((len(registry), sha256(registry).hexdigest()) == BASE_REGISTRY,
            'The exact mounted p1_acad registry changed')
    budget = _Budget()
    budget.deadline = monotonic() + 30
    reader = _Reader(memoryview(registry), budget)
    area = reader.table(reader.root.vector(0, 126, required=True)[-1]).child(0, required=True)
    require(tuple(reader.raw_string(area.pointer(slot, required=True)).decode('ascii') for slot in (0, 19)) == ('p1_acad', ORIGINAL_STEM)
            and HOTEL_LIGHT[2] == ORIGINAL_STEM and fnv(LOGICAL) == KEY, 'The Academy original p3 source did not reproduce')
    stamp = source_stamp(IMAGE)
    paths = (LOGICAL, *SCHEMAS, *IRRADIANCE, ALIAS)
    require(len({fnv(path) for path in paths}) == len(paths), 'The exact point-light resource paths collide')
    owners = archive_members(IMAGE, stamp[0], {fnv(path) for path in paths}, budget)
    loose = {row['path']: row['size'] for row in index_romfs(IMAGE) if row['path'] in paths}
    matches = owners[KEY]
    require(len(matches) == 1 and LOGICAL not in loose, 'The exact native Academy light file has no unique archive owner')
    owner, = matches
    report = {'kind': 'za_exact_academy_inherited_point_light_source', 'logical_path': LOGICAL, 'owner': owner,
              'candidate_private_alias': ALIAS, 'alias_absent_from_stock': ALIAS not in loose and not owners[fnv(ALIAS)],
              'trace_sha256': {run: pins[1] for run, pins in TRACE_PINS.items()},
              'irradiance_siblings': [{'logical_path': path, 'owners': owners[fnv(path)], 'loose': path in loose}
                                      for path in IRRADIANCE],
              'schema_owner_counts': {path: len(owners[fnv(path)]) for path in SCHEMAS}, 'asset_bytes_emitted': False,
              'room_local_reduced_intensity_verified': False}
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        start, width = archive.packs[fnv(owner)]
        reads = {run: trace(run, archive.end - archive.start) for run in TRACE_PINS}
        report.update(owner_archive_span=[start, width], complete_owner_reads={run: covered_member(rows, start, width)
                                                                               for run, rows in reads.items()})
        if not 0 < width <= OWNER_CAP:
            require(source_stamp(IMAGE) == stamp, 'The exact point-light source changed')
            return report | {'status': 'exact_light_owner_exceeds_bound'}
        archive.read_pack(owner, maximum_width=OWNER_CAP)
        member_reads = {run: member_coverage(archive, owner, LOGICAL, rows) for run, rows in reads.items()}
        report['complete_encoded_light_member_reads'] = member_reads
        if member_reads[BASE] is None:
            require(source_stamp(IMAGE) == stamp, 'The exact point-light source changed')
            return report | {'status': 'no_complete_native_academy_light_delivery'}
        entry, body, refused = read_member(archive, owner, KEY, LIGHT_CAP)
        require(not refused and entry['member_hash'] == f'{KEY:016x}' and len(body) == entry['decoded_size_declared'],
                'The exact original point-light descriptor could not be decoded within its bound')
        report['light_member'] = entry
        try:
            report['structure'] = root_shape(body, budget)
        except ValueError:
            budget.check()
            report['structure'] = {'status': 'bounded_flatbuffer_root_withheld'}
        schema_paths = [path for path in SCHEMAS if owners[fnv(path)] == [owner] and path not in loose]
        status = 'original_light_delivered_no_exact_companion_schema'
        if len(schema_paths) == 1:
            path, = schema_paths
            schema_entry, reflection, error = read_member(archive, owner, fnv(path), SCHEMA_CAP)
            if not error:
                report['typed_schema'] = schema_roles(body, reflection) | {'member': schema_entry}
                status = 'exact_companion_schema_roles_available'
        require(set(archive.opened) == {owner} and archive.total_read == width and source_stamp(IMAGE) == stamp,
                'The exact point-light source or owner scope changed')
    return report | {'status': status}


def self_test():
    import sys

    from probe_world_resources import REFERENCE
    sys.path.insert(0, str(REFERENCE / 'tests'))
    from test_compare_trinity_schemas import build_schema
    from test_trinity_resource_metadata import Builder

    b = Builder()
    root = b.table({0: ('p', 0)}, 1)
    rows = b.vector(1)
    b.ref(root, 0, rows)
    b.entry(rows, 0, b.table({0: ('I', 0)}, 1))
    body = b.finish(root)
    assert root_shape(body, _Budget())['bounded_direct_table_vectors'] == [
        {'slot': 0, 'direct_table_count': 1, 'verified_unique_table_widths': [8]}]
    bfbs = build_schema({'root': 'FixtureLight', 'enums': [], 'objects': [
        {'name': 'FixtureLight', 'fields': [{'name': 'intensity', 'id': 0, 'base': 11}]}]})
    assert schema_roles(body, bfbs)['nominal_f32_intensity_fields'] == [
        {'table': 'FixtureLight', 'field': 'intensity', 'slot': 0, 'inline_struct': False}]
    assert covered_member([(1, 100, 108, 10)], 102, 4)[0]['ordinal'] == 1
    assert not covered_member([(2, 105, 109, 11)], 102, 4)
    print('Synthetic light structure, explicit reflection name, and exact encoded-read coverage passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--self-test', action='store_true')
    if cli.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(inspect(), allow_nan=False), flush=True)
