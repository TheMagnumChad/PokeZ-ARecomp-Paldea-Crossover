"""Compare the exact Violet lobby light with the verified native Z-A room light shapes."""

from argparse import ArgumentParser
import json
from pathlib import Path, PurePosixPath
from posixpath import normpath
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))

from probe_world_resources import index_romfs
from violet_academy_lobby_entry_owners import INNER_SHA, reviewed_pair
from violet_scene_academy_environment import PARENT_SHA, PRIMARY
from violet_scene_academy_return_anchor import verify_academy_source_index
from violet_scene_bedroom_mother_actor import direct_strings
from violet_scene_dependencies import Archive, _Budget, _Reader, archive_members, fnv
from violet_scene_enrollment_attribution import IMAGE, require
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_academy_lobby_light import RUN as PEER_RUN
from za_academy_point_light_source import KEY as ZA_KEY, LOGICAL as ZA_PATH, PEER_LIGHT_PATH, SOURCE_REPORT, SOURCE_REPORT_SHA, root_shape, schema_roles
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_asset_identity import member_coverage
from za_paldea_world_qa import sealed_receipt


ENV_JOB = 'paldea-violet-academy-environment-01'
ENV_SHA = 'c7691420a4ed01ef8b9aeaaff33ef94b477a61d306014f3ecfe76f2ad3cc1d0d'
PEER_SHA = '14e487d67dccd97c3d34710b9c549cb3d9614bb5fbc0d2404dd3cad56725862c'
LIGHT = 'field_graphic/indoor_shieldmap/indoor_shieldmap/env_a_sch_entrance01.trlgt'
COMPANIONS = (str(PurePosixPath(LIGHT).with_suffix('.bfbs')), LIGHT + '.bfbs')
APPLIER = re.compile(r'(?:trinity_)?LightApplierComponent')
RESOURCE = re.compile(r'(?:\.\./){0,8}(?:[A-Za-z0-9_-]+/){0,16}[A-Za-z0-9_-]{1,120}'
                      r'\.(?:bntx|trlgt|trenv|trfog|tranm|trmtr|bfres|bin)')
PACK_CAP, LIGHT_CAP, SCHEMA_CAP, REF_CAP = 8 << 20, 256 << 10, 128 << 10, 24


def source_reference(report):
    require(report['kind'] == 'violet_original_academy_environment_child' and report['parent_receipt_sha256'] == PARENT_SHA
            and report['selected_static_path'] == PRIMARY and report['native_arrival_receipt_sha256'] == INNER_SHA,
            'academy_original_light_environment_receipt_changed')
    refs = [row for row in report['direct_references'] if row['literal'] == LIGHT and APPLIER.fullmatch(row['component_type'])]
    require(len(refs) == 1 and refs[0]['role'] == 'file_reference_in_environment_named_component_untyped_slot'
            and report['component_counts'].get(refs[0]['component_type']) == 1,
            'academy_original_light_reference_not_unique')
    return refs[0]


def stock_shapes():
    base = released_report(SOURCE_REPORT, SOURCE_REPORT_SHA)
    peer = sealed_receipt(PEER_RUN, PEER_SHA)['academy_area_registry']['academy_room_lighting']
    alternate = peer['native_replacement']
    require(base['logical_path'] == ZA_PATH and base['light_member']['member_hash'] == f'{ZA_KEY:016x}'
            and base['light_member']['decoded_size_declared'] == 4088
            and alternate['logical_path'] == PEER_LIGHT_PATH and peer['light_file_delivery']['native_replacement_light_delivered'] is True,
            'academy_original_light_stock_shape_authority_changed')
    return {'stock_hotel_p3': {'logical_path': ZA_PATH, 'member': base['light_member'], 'shape': base['structure']},
            'stock_hotel_2f_p3': {'logical_path': PEER_LIGHT_PATH, 'member': alternate['member'],
                                  'shape': alternate['bounded_native_shape']}}


def resource_path(literal):
    if not RESOURCE.fullmatch(literal):
        return None
    if '/' not in literal or literal.startswith('../'):
        literal = normpath(f'{PurePosixPath(LIGHT).parent}/{literal}')
    return literal if not literal.startswith('../') and '/' in literal else None


def projection(payload, budget):
    shape = root_shape(payload, budget)
    root = _Reader(memoryview(payload), budget).root
    tables = [((), root)]
    for row in shape['bounded_direct_table_vectors']:
        slot = row['slot']
        tables.extend(((slot, ordinal), root.reader.table(at))
                      for ordinal, at in enumerate(root.vector(slot, 128, required=True)))
    refs = []
    for path, table in tables:
        for slot, literal in direct_strings(table).items():
            candidate = resource_path(literal)
            if candidate:
                require(len(refs) < REF_CAP, 'academy_original_light_direct_reference_bound')
                refs.append({'table_path': path, 'slot': slot, 'literal': literal, 'catalogue_path_candidate': candidate})
    return shape, refs


def catalogue(image, size, paths, budget):
    keys = {fnv(path) for path in paths}
    require(len(paths) == len(keys), 'academy_original_light_path_key_collision')
    owners = archive_members(image, size, keys, budget)
    loose = {row['path'] for row in index_romfs(image) if row['path'] in paths}
    return {path: {'owners': owners[fnv(path)], 'loose': path in loose} for path in paths}


def compare(shape, peers):
    return {name: {'same_direct_root_shape': shape == peer['shape'], 'shape': peer['shape'],
                   'logical_path': peer['logical_path']} for name, peer in peers.items()}


def main():
    environment = released_report(ENV_JOB, ENV_SHA)
    binding = source_reference(environment)
    peers = stock_shapes()
    outside, inside, held, entered, cuts = reviewed_pair()
    require((outside['archive_trace']['trace_sha256'], inside['archive_trace']['trace_sha256'])
            == (environment['exterior_trace_sha256'], environment['native_trace_sha256']),
            'academy_original_light_trace_identity_changed')
    verify_academy_source_index()
    stamp, budget = source_stamp(IMAGE), _Budget()
    budget.deadline = monotonic() + 20
    paths = catalogue(IMAGE, stamp[0], (LIGHT, *COMPANIONS), budget)
    matches = paths[LIGHT]
    report = {'kind': 'violet_original_academy_light_source', 'environment_receipt_sha256': ENV_SHA,
              'violet_applier_reference': binding, 'light_path': LIGHT, 'exact_path_catalogue': paths,
              'za_base_pointlight_receipt_sha256': SOURCE_REPORT_SHA, 'za_peer_pointlight_receipt_sha256': PEER_SHA,
              'za_native_lightapplier_witness_verified': False, 'slot_or_intensity_semantics_inferred': False,
              'za_room_mount_supported': False, 'asset_bytes_emitted': 0, 'members_decoded': 0}
    if matches['loose'] or len(matches['owners']) != 1:
        require(source_stamp(IMAGE) == stamp, 'academy_original_light_original_source_changed')
        return dict(report, status='no_unique_exact_packed_light')
    owner, = matches['owners']
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        start, width = archive.packs[fnv(owner)]
        report['owner_span'] = [start, width]
        require(all(at + length <= archive.end - archive.start for rows in (held, entered) for _, at, length, _ in rows),
                'academy_original_light_native_trace_extent')
        if width > PACK_CAP:
            require(source_stamp(IMAGE) == stamp, 'academy_original_light_original_source_changed')
            return dict(report, status='exact_light_owner_exceeds_bound')
        archive.read_pack(owner, maximum_width=PACK_CAP)
        traces = {'exterior_hold': (held, None), 'lobby_arrival': (entered, cuts[-1])}
        report['native_encoded_light_coverages'] = {
            role: member_coverage(archive, owner, LIGHT, [(i, at, at + size, ms) for i, (_, at, size, ms) in enumerate(rows, 1)
                                                          if upper is None or ms <= upper])
            for role, (rows, upper) in traces.items()}
        entry, payload, refusal = read_member(archive, owner, fnv(LIGHT), LIGHT_CAP)
        report.update(light_member=entry, member_refusal=refusal)
        if refusal:
            report['status'] = 'exact_light_member_decode_withheld'
        else:
            report.update(members_decoded=1, status='original_light_shape_withheld')
            try:
                shape, refs = projection(payload, budget)
                report.update(status='original_light_shape_compared', violet_shape=shape,
                              za_pointlight_shape_comparison=compare(shape, peers), direct_resource_references=refs)
            except ValueError as error:
                budget.check()
                report['shape_refusal'] = str(error) if re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
            links = {row['catalogue_path_candidate'] for row in report.get('direct_resource_references', ())}
            report['direct_resource_owner_metadata'] = catalogue(IMAGE, stamp[0], sorted(links), budget) if links else {}
            companions = [path for path in COMPANIONS if paths[path] == {'owners': [owner], 'loose': False}]
            if len(companions) == 1:
                schema_entry, bfbs, error = read_member(archive, owner, fnv(companions[0]), SCHEMA_CAP)
                report['same_owner_companion'] = {'path': companions[0], 'member': schema_entry, 'refusal': error}
                if error is None:
                    report['members_decoded'] += 1
                    report['same_owner_companion']['declared_roles'] = schema_roles(payload, bfbs)
        require(set(archive.opened) == {owner} and archive.total_read == width and source_stamp(IMAGE) == stamp,
                'academy_original_light_exact_owner_scope_changed')
    return report


def self_test():
    assert resource_path('shield.bntx') == str(PurePosixPath(LIGHT).with_name('shield.bntx'))
    assert resource_path('field_graphic/lights/native.trlgt') == 'field_graphic/lights/native.trlgt'
    assert resource_path('../../../../escaped.bntx') is None
    assert resource_path('field_graphic/lights/no_extension') is None
    row = {'root_table_bytes': 12, 'present_slots': [0], 'bounded_direct_table_vectors': []}
    peers = {'native': {'shape': row, 'logical_path': ZA_PATH}}
    assert compare(row, peers)['native']['same_direct_root_shape']
    assert not compare(row | {'present_slots': [0, 1]}, peers)['native']['same_direct_root_shape']
    print('Exact direct resource path and structural-match tests passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    try:
        if parser.parse_args().self_test:
            self_test()
        else:
            print(json.dumps(main(), allow_nan=False), flush=True)
    except (IndexError, KeyError, OSError, TypeError, ValueError, struct.error) as error:
        reason = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]{4,100}', str(error)) else None
        print(json.dumps({'violet_academy_light_source_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
