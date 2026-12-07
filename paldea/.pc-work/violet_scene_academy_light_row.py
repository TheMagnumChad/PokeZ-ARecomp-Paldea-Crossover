"""Compare the sole original Academy light row with authenticated stock 2F rows."""

from argparse import ArgumentParser
import json
from pathlib import Path
import re
import struct
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))

from violet_scene_academy_light_source import ENV_SHA, LIGHT, PEER_RUN, PEER_SHA
from violet_scene_academy_return_anchor import verify_academy_source_index
from violet_scene_dependencies import Archive, _Budget, _Reader, fnv
from violet_scene_enrollment_attribution import IMAGE as VIOLET, require
from violet_scene_room_family import read_member
from violet_scene_stage import source_stamp
from za_academy_point_light_source import IMAGE as ZA, LIGHT_CAP, OWNER_CAP, PEER_LIGHT_KEY, PEER_LIGHT_PATH, root_shape
from za_native_hotel_pose import pointer_view, storage_widths
from za_native_hotel_saved_pose_compare import released_report
from za_paldea_world_qa import sealed_receipt


LIGHT_JOB = 'paldea-violet-academy-light-source-01'
LIGHT_SHA = '765caa92d37450e648e843b58dc9de41bd3348cc193fac1bfa4929f2792e355b'
ROOT_SLOT, ROOT_BYTES, ROW_BYTES = 1, 8, 28


def exact_payload(image, path, expected, span, budget):
    stamp = source_stamp(image)
    owner = expected['pack']
    require(0 < span[1] <= OWNER_CAP and 0 < expected['decoded_size_declared'] <= LIGHT_CAP
            and expected['member_hash'] == f'{fnv(path):016x}', 'academy_light_row_exact_member_bound_or_key_changed')
    with image.open('rb') as stream:
        archive = Archive(image, stream, budget)
        require(archive.packs.get(fnv(owner)) == tuple(span), 'academy_light_row_exact_owner_span_changed')
        archive.read_pack(owner, maximum_width=span[1])
        entry, body, refusal = read_member(archive, owner, fnv(path), expected['decoded_size_declared'])
        require(refusal is None and entry == expected and len(body) == expected['decoded_size_declared']
                and tuple(archive.opened) == (owner,) and archive.total_read == span[1],
                'academy_light_row_exact_member_or_scope_changed')
    require(source_stamp(image) == stamp, 'academy_light_row_original_source_changed')
    return body


def vector(payload, expected, budget):
    actual = root_shape(payload, budget)
    one, = actual['bounded_direct_table_vectors']
    require(actual == expected and (actual['present_slots'], actual['root_table_bytes'], one['slot'])
            == ([ROOT_SLOT], ROOT_BYTES, ROOT_SLOT), 'academy_light_row_root_signature_changed')
    reader = _Reader(memoryview(payload), budget)
    return [reader.table(at) for at in reader.root.vector(ROOT_SLOT, 128, required=True)]


def row_shape(table):
    require(table.byte_size == ROW_BYTES and len(table.slots) <= 24, 'academy_light_row_table_scope_changed')
    fields = []
    for slot, width in sorted(storage_widths(table).items()):
        require(width > 0, 'academy_light_row_aliased_storage')
        field = {'slot': slot, 'table_offset': table.slots[slot], 'storage_span_bytes': width}
        pointer, target = pointer_view(table, slot, width)
        field['storage_witness'] = f'candidate_{pointer}_pointer' if pointer and target is not None else 'unclassified_inline_or_offset'
        if pointer == 'table':
            field['candidate_target_table_bytes'] = target.byte_size
            field['candidate_target_slots'] = [i for i, offset in enumerate(target.slots) if offset]
        fields.append(field)
    return {'table_bytes': table.byte_size, 'vtable_slot_count': len(table.slots), 'fields': fields}


def compare_rows(origin, peers):
    matches, geometry_matches, all_peers = [], [], []
    for ordinal, shape in peers:
        if shape == origin:
            matches.append(ordinal)
        geometry = lambda row: [(field['slot'], field['table_offset'], field['storage_span_bytes']) for field in row['fields']]
        if geometry(shape) == geometry(origin) and shape['vtable_slot_count'] == origin['vtable_slot_count']:
            geometry_matches.append(ordinal)
        all_peers.append({'ordinal': ordinal, 'layout': shape})
    return {'exact_row_shape_match_ordinals': matches, 'same_slots_offsets_spans_only_ordinals': geometry_matches,
            'stock_28_byte_row_layouts': all_peers}


def main():
    prior = released_report(LIGHT_JOB, LIGHT_SHA)
    native = sealed_receipt(PEER_RUN, PEER_SHA)['academy_area_registry']['academy_room_lighting']
    peer = native['native_replacement']
    coverage = native['light_file_delivery']
    require(prior['kind'] == 'violet_original_academy_light_source' and prior['status'] == 'original_light_shape_compared'
            and prior['environment_receipt_sha256'] == ENV_SHA and prior['light_path'] == LIGHT
            and prior['members_decoded'] == 1 and prior['direct_resource_references'] == []
            and prior['asset_bytes_emitted'] == 0 and prior['za_peer_pointlight_receipt_sha256'] == PEER_SHA
            and peer['logical_path'] == PEER_LIGHT_PATH and fnv(PEER_LIGHT_PATH) == PEER_LIGHT_KEY
            and peer['bounded_native_shape'] == prior['za_pointlight_shape_comparison']['stock_hotel_2f_p3']['shape']
            and coverage['native_replacement_light_delivered'] is True and peer['stock_2f_encoded_delivery']['baseline_reads'],
            'academy_light_row_sealed_source_or_native_peer_changed')
    verify_academy_source_index()
    budget = _Budget()
    budget.deadline = monotonic() + 20
    violet = exact_payload(VIOLET, LIGHT, prior['light_member'], prior['owner_span'], budget)
    stock = exact_payload(ZA, PEER_LIGHT_PATH, peer['member'], peer['owner_archive_span'], budget)
    source, = vector(violet, prior['violet_shape'], budget)
    records = vector(stock, peer['bounded_native_shape'], budget)
    candidates = [(i, row_shape(row)) for i, row in enumerate(records) if row.byte_size == ROW_BYTES]
    require(candidates, 'academy_light_row_no_stock_28_byte_record')
    shape = row_shape(source)
    result = compare_rows(shape, candidates)
    return dict(result, kind='violet_academy_to_za_2f_light_row_shape', original_light_receipt_sha256=LIGHT_SHA,
                stock_2f_native_receipt_sha256=PEER_SHA, original_row_layout=shape, stock_rows_total=len(records),
                matched_slot_mapping_is_structural_only=True, scalar_types_or_light_field_semantics_verified=False,
                original_light_runtime_mount_supported=False, asset_bytes_emitted=0, members_decoded=2)


def self_test():
    field = {'slot': 4, 'table_offset': 16, 'storage_span_bytes': 4, 'storage_witness': 'unclassified_inline_or_offset'}
    fixture = {'table_bytes': 28, 'vtable_slot_count': 5, 'fields': [field]}
    alias = fixture | {'fields': [field | {'storage_witness': 'candidate_table_pointer'}]}
    moved = fixture | {'fields': [field | {'table_offset': 20}]}
    report = compare_rows(fixture, [(0, moved), (1, alias), (2, fixture)])
    assert report['exact_row_shape_match_ordinals'] == [2]
    assert report['same_slots_offsets_spans_only_ordinals'] == [1, 2]
    print('Exact, pointer-only difference, and shifted-slot row comparisons passed.')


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
        print(json.dumps({'violet_academy_light_row_failed': type(error).__name__, 'reason': reason}), flush=True)
        raise SystemExit(1) from None
