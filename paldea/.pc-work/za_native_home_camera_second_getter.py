"""Check the second stock call to the admitted bedroom camera getter."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import za_native_home_camera_copy_operands as previous
from za_native_home_camera_post_refresh import FLOAT


copy = previous.copy
JOB = 'paldea-unified-za-p1-home-camera-copy-consumer-02'
SEAL = '3806b3064eada92179f88cb55844936b8046322d01e225947183cff5c4aacec5'
RETURN = copy.COPY + 8
WORDS = copy.SUFFIX - 1
PLAIN_LOAD = {'ldr', 'ldur', 'ldp'}
VECTOR_SHAPES = {'16B': (1, 16), '8B': (1, 8), '8H': (2, 8), '4H': (2, 4),
                 '4S': (4, 4), '2S': (4, 2), '2D': (8, 2), '1D': (8, 1),
                 '1B': (1, 1), '1H': (2, 1), '1S': (4, 1)}


def admission():
    report = copy.released_report(JOB, SEAL)
    base = report['destination_producer']
    edge = report['first_supported_local_consumer']
    copy.require(report['previous_operand_refusal_sha256'] == previous.PREVIOUS_SHA
                 and report['sealed_edges_report_sha256'] == copy.PRIOR_SHA
                 and report['stock_main_sha256'] == copy.observe.STOCK_MAIN_SHA
                 and report['word_bounds'] == [copy.PREFIX, copy.SUFFIX]
                 and report['status'] == 'exact_ordered_16_byte_transfer'
                 and report['known_relative_xyz_overlap_bytes'] == 0
                 and (base['status'], base['producer_site'], base['base_origin_roles']) == ('fixed_offset_load_8_bytes', '99d50', ['incoming_slot_0'])
                 and edge == {'ordinal_after_copy': 1, 'role': 'direct_call_without_proved_destination_argument',
                              'call_target': f'{copy.observe.ENTRY:x}', 'return_site': f'{RETURN:x}', 'address_arguments': []},
                 'The sealed first-copy boundary or adjacent getter edge changed')
    return report


def register_part(row, index, shapes):
    operand = row['operands'][index]
    if operand[0] != 'reg':
        return None
    name = operand[1]
    if name[:1] in copy.MEM_WIDTH and name[1:].isdigit():
        return copy.lane(name), 0, copy.MEM_WIDTH[name[0]]
    if not name.startswith('v') or not name[1:].isdigit():
        return None
    element, shape = row['vector_lanes'][index]
    if shape not in shapes:
        return None
    width, count = shapes[shape]
    if element == -1:
        return name, 0, width * count
    if 0 <= element < 16 // width:
        return name, element * width, width
    return None


def report_bytes(offsets):
    return {'distinct_getter_bytes_consumed': len(offsets),
            'verified_relative_xyz_offsets_consumed': sorted(offset for offset in offsets if 0 <= offset < previous.XYZ_BYTES)}


def continuation(rows, full_shape, shapes):
    addresses, carriers, reads = {'0': 0}, {}, []

    def use(word, indices, *, maximum=None):
        found = set()
        for index in indices:
            raw = word['operands'][index]
            if raw[0] != 'reg' or copy.lane(raw[1]) not in carriers:
                continue
            depth = register_part(word, index, shapes)
            if depth is None:
                return None
            register, begin, width = depth
            if maximum is not None:
                width = min(width, maximum)
            found.update(carriers[register][begin:begin + width])
        return found

    def stop(ordinal, role, **extra):
        return {'getter_relative_reads': reads, 'first_consumer': {'ordinal': ordinal, 'role': role, **extra}}

    for ordinal, word in enumerate(rows, 1):
        op, operands = word['operation'], word['operands']
        if word['transfer']:
            return stop(ordinal, 'control_transfer_before_proved_consumer')
        written = {copy.lane(name) for name in word['written']}
        memory = copy.cell(word)
        loaded = {}
        move = previous.exact_move(word, full_shape)
        if memory and op in PLAIN_LOAD:
            base, offset, width = memory
            if base in addresses:
                offset += addresses[base]
                overlap = max(0, min(offset + width, previous.XYZ_BYTES) - max(offset, 0))
                reads.append({'ordinal': ordinal, 'getter_relative_start_byte': offset, 'read_bytes': width,
                              'verified_relative_xyz_overlap_bytes': overlap})
                for operand in operands[:-1]:
                    name = operand[1]
                    span = copy.MEM_WIDTH[name[0]]
                    loaded[copy.lane(name)] = tuple(range(offset, offset + span))
                    offset += span
        elif memory and op in copy.STORE:
            used = use(word, range(len(operands) - 1), maximum=copy.NARROW_MEM.get(op))
            if used is None:
                return stop(ordinal, 'store_lane_width_unproved')
            if used:
                return stop(ordinal, 'store_of_loaded_getter_bytes', store_bytes=memory[2], **report_bytes(used))
            if memory[0] not in addresses:
                return stop(ordinal, 'unresolved_store_alias')
            return stop(ordinal, 'store_to_getter_relative_address_before_proved_consumer')
        elif move:
            (dst, width), (src, _), = move
            if src in carriers:
                loaded[dst] = carriers[src][:width]
        elif op in FLOAT | {'add', 'sub'} and not any(part[0] == 'mem' for part in operands):
            used = use(word, range(1, len(operands)))
            if used is None:
                return stop(ordinal, 'transform_lane_width_unproved')
            if used:
                return stop(ordinal, 'numeric_transform_of_loaded_getter_bytes', **report_bytes(used))
        elif op not in copy.LOCAL | copy.TEST or any(part[0] == 'mem' for part in operands):
            return stop(ordinal, 'unsupported_local_effect')
        elif {copy.lane(name) for name in word['read']} & carriers.keys():
            return stop(ordinal, 'other_explicit_use_before_proved_transform_or_store')
        simple = copy.simple_address(word)
        new = {simple[0]: addresses[simple[1]] + simple[2]} if simple and simple[1] in addresses else {}
        addresses = {key: value for key, value in addresses.items() if key not in written} | new
        carriers = {key: value for key, value in carriers.items() if key not in written} | loaded
        if not addresses and not carriers:
            return stop(ordinal, 'return_lanes_no_longer_visible')
    return stop(len(rows), 'bounded_continuation_exhausted')


def project(rows, arm, prior):
    proof = previous.project(rows, arm)
    copy.require(all(prior.get(key) == value for key, value in proof.items()), 'The exact released first-copy metadata did not reproduce')
    second, *suffix = rows[copy.PREFIX:]
    copy.require(second['address'] + 4 == RETURN and (second['operation'], second['operands']) == ('bl', [('imm', copy.observe.ENTRY)])
                 and len(suffix) <= WORDS, 'The adjacent direct getter or bound changed')
    shapes = {getattr(arm, f'ARM64_VAS_{name}'): shape for name, shape in VECTOR_SHAPES.items()
              if hasattr(arm, f'ARM64_VAS_{name}')}
    return {'kind': 'za_home_exact_second_getter_consumer', 'sealed_copy_report_sha256': SEAL,
            'second_return_module_offset': f'{RETURN:x}', 'second_continuation_word_cap': WORDS,
            'status': 'exact_static_second_edge_reproduced', 'second_getter_live_entry_verified': False,
            **continuation(suffix, arm.ARM64_VAS_16B, shapes)}


def self_test():
    def row(op, *operands, reads=(), written=(), transfer=False, vector_lanes=()):
        return dict(operation=op, operands=list(operands), read=set(reads), written=set(written), writeback=False,
                    transfer=transfer, transforms=[], vector_lanes=list(vector_lanes))

    load = row('ldr', ('reg', 'q0'), ('mem', 'x0', None, 0), written=('q0',))
    add = row('fadd', ('reg', 's3'), ('reg', 's0'), ('reg', 's2'), reads=('s0', 's2'), written=('s3',))
    first = continuation([load, add], 1, {})
    assert first['getter_relative_reads'][0]['verified_relative_xyz_overlap_bytes'] == 12
    assert first['first_consumer']['verified_relative_xyz_offsets_consumed'] == list(range(4))
    vector = row('fadd', ('reg', 'v3'), ('reg', 'v0'), ('reg', 'v2'), reads=('v0', 'v2'), vector_lanes=[(-1, 1)] * 3)
    assert continuation([load, vector], 1, {1: (4, 4)})['first_consumer']['distinct_getter_bytes_consumed'] == 16
    store = row('str', ('reg', 'q0'), ('mem', 'x19', None, 0), reads=('q0', 'x19'))
    disjoint = load | {'operands': [('reg', 'q0'), ('mem', 'x0', None, 16)]}
    assert continuation([disjoint, store], 1, {})['first_consumer']['verified_relative_xyz_offsets_consumed'] == []
    assert continuation([load, store], 1, {})['first_consumer']['role'] == 'store_of_loaded_getter_bytes'
    assert continuation([load, row('br', transfer=True), store], 1, {})['first_consumer']['role'] == 'control_transfer_before_proved_consumer'
    admission()
    copy.admission()
    print('Sealed copy and adjacent getter admission, scalar/SIMD overlap, disjoint source, store and transfer guards passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        prior = admission()
        print(json.dumps(copy.probe(lambda rows, arm: project(rows, arm, prior)), allow_nan=False), flush=True)
