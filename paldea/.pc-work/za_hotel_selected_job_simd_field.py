"""Project the exact 64-bit Hotel job field into its first statically rooted consumer."""

from argparse import ArgumentParser
import json
import re

from build_za_hotel_host_clock import require
from za_hotel_selected_job_indexed_pair import FIELD_SHA, indexed_return, memory_access
from za_hotel_selected_job_value_flow import FLOW_SHA, LIVE_SHA, observe
from za_native_hotel_saved_pose_compare import released_report


INDEX_JOB = 'paldea-unified-za-hotel-selected-job-indexed-pair-01'
INDEX_SHA = 'b759159fd96f05e3c8ac9a6be335a416108362164db59905a9d8ffe1ad64a69d'
ADDRESS = {'role': 'direct_indexed_receiver_address', 'index_bits': 32, 'index_extension': 'signed',
           'byte_stride': 16, 'base_displacement': 8}
ACCESS = {'role': 'bounded_load_from_returned_address', 'fields': [{'byte_offset': 8, 'byte_width': 8, 'access_ordinal': 1}]}
REG = re.compile(r'([wxsdqv]?)(\d{1,2})\Z')
WIDTHS = {'w': 4, 'x': 8, 's': 4, 'd': 8, 'q': 16}


def physical(name):
    match = REG.fullmatch(name or '')
    if match is None:
        return None
    stem, number = match.groups()
    return ('simd' if stem in ('s', 'd', 'q', 'v') else 'integer', int(number))


def explicit_store(word, tracked, unchanged_frame_bases):
    op, operands = word['operation'], word['operands']
    if op not in ('str', 'stur', 'stp') or word['writeback'] or len(operands) < 2 or operands[-1][0] != 'mem':
        return None
    _, base, index, offset = operands[-1]
    sources = [part[1] for part in operands[:-1] if part[0] == 'reg']
    width = WIDTHS.get(sources[0][0], 0) if sources else 0
    if not width or index or len(sources) != len(operands) - 1 or any(WIDTHS.get(name[0]) != width for name in sources):
        return None
    matches = [(i, name) for i, name in enumerate(sources) if physical(name) in tracked]
    if len(matches) != 1 or not base:
        return None
    i, name = matches[0]
    base_offset = unchanged_frame_bases.get(base)
    field_offset = offset + i * width
    result = {'destination_class': 'stack_operand' if base_offset is not None else 'other_fixed_memory_operand',
              'field_slice_bytes': [0, min(width, tracked[physical(name)])]}
    if base_offset is not None:
        # Distinguish a store to this frame from proof that the scene carrier survives unchanged to its later call.
        begin = base_offset + field_offset
        result |= {'frame_relative_offset_candidate': begin,
                   'overlaps_known_scene_aggregate_prefix': begin < 56 and begin + width > 48}
    return result


def first_consumer(words, source):
    tracked = {physical(source): 8}
    unchanged_frame_bases = {'sp': 0, 'fp': 288, 'x29': 288}
    for ordinal, word in enumerate(words[1:], 2):
        op, operands = word['operation'], word['operands']
        reads = {physical(register) for register in word['read']}
        writes = {physical(register) for register in word['written']}
        if reads & tracked.keys() and op == 'fmov' and len(operands) == 2 and all(part[0] == 'reg' for part in operands):
            dst, src = (part[1] for part in operands)
            src_width, dst_width = WIDTHS.get(src[0]), WIDTHS.get(dst[0])
            if src_width == dst_width and src_width in (4, 8) and physical(src) in tracked and physical(dst):
                tracked[physical(dst)] = min(src_width, tracked[physical(src)])
                continue
        if reads & tracked.keys():
            used = [(part[1], word['vector_lanes'][i][0]) for i, part in enumerate(operands)
                    if part[0] == 'reg' and physical(part[1]) in reads & tracked.keys()]
            slice_hints = [{'operand_bytes': min(WIDTHS.get(name[0], 8), tracked[physical(name)]),
                            'has_explicit_vector_lane': index >= 0} for name, index in used]
            store = explicit_store(word, tracked, unchanged_frame_bases)
            if store:
                return {'role': 'explicit_store', 'instruction_ordinal': ordinal, **store}
            role = 'floating_point_use' if op.startswith('f') and op != 'fmov' else 'other_explicit_use'
            return {'role': role, 'instruction_ordinal': ordinal, 'operand_slices': slice_hints}
        if op == 'bl' and len(operands) == 1 and operands[0][0] == 'imm':
            return {'role': 'direct_call_with_live_lanes_only', 'instruction_ordinal': ordinal,
                    'live_abi_lanes': [{'class': cls, 'index': i, 'byte_width': tracked[(cls, i)]}
                                       for cls, i in sorted(tracked) if i < 8],
                    'call_target': f'{operands[0][1]:x}', 'return_site': f'{word["address"] + 4:x}'}
        if op.startswith(('b.', 'cb', 'tb')) or op in ('b', 'br', 'blr', 'ret', 'svc'):
            return {'role': 'unresolved_control_transfer', 'instruction_ordinal': ordinal}
        for register in writes:
            tracked.pop(register, None)
        if 'sp' in word['written'] or 'wsp' in word['written']:
            unchanged_frame_bases.pop('sp', None)
        if {'fp', 'x29', '29'}.intersection(word['written']):
            unchanged_frame_bases.pop('fp', None)
            unchanged_frame_bases.pop('x29', None)
        if not tracked:
            return {'role': 'overwritten_before_explicit_read', 'instruction_ordinal': ordinal}
    return {'role': 'window_exhausted', 'instruction_ordinal': len(words)}


def project(method, continuation, arm):
    require(indexed_return(method, arm) == ADDRESS, 'The exact indexed return expression changed')
    access = memory_access(continuation[0])
    require(access is not None and access[0] == 'load' and len(access[1]) == 1, 'Expected one fixed-offset load')
    offset, width, register = access[1][0]
    require((offset, width) == (8, 8) and re.fullmatch(r'd[0-9]{1,2}', register), 'The exact 64-bit SIMD field changed')
    return {'indexed_pair_report_sha256': INDEX_SHA, 'job_row_field': {'base_displacement': 16, 'byte_stride': 16,
            'index_bits': 32, 'signed_index': True, 'byte_width': 8, 'received_in_simd_low64': True},
            'first_field_consumer': first_consumer(continuation, register), 'independent_area_or_pose_binding_verified': False}


def main():
    prior = released_report(INDEX_JOB, INDEX_SHA)
    require(prior['native_receipt_sha256'] == LIVE_SHA and prior['prior_window_report_sha256'] == FLOW_SHA
            and prior['prior_field_report_sha256'] == FIELD_SHA and prior['exact_returned_address'] == ADDRESS
            and prior['callback_first_field_access'] == ACCESS, 'The exact live indexed field report changed')
    print(json.dumps(observe(exact_field=True, project=project)), flush=True)


def self_test():
    def word(op, *operands, read=(), written=()):
        return {'operation': op, 'operands': operands, 'read': read, 'written': written,
                'vector_lanes': [(-1, 0)] * len(operands), 'writeback': False, 'address': 0x23fb24}

    load = word('ldr', ('reg', 'd1'), ('mem', 'x0', None, 8))
    transfer = word('fmov', ('reg', 'x11'), ('reg', 'd1'), read=('d1',), written=('11',))
    store = word('str', ('reg', 'x11'), ('mem', 'sp', None, 48), read=('11', 'sp'))
    flow = first_consumer([load, transfer, store], 'd1')
    assert flow['role'] == 'explicit_store' and flow['instruction_ordinal'] == 3 and flow['overlaps_known_scene_aggregate_prefix']
    assert first_consumer([load, word('fcmp', ('reg', 's1'), read=('s1',))], 'd1')['operand_slices'][0]['operand_bytes'] == 4
    assert first_consumer([load, word('mov', written=('q1',))], 'd1')['role'] == 'overwritten_before_explicit_read'
    assert first_consumer([load, word('b.eq')], 'd1')['role'] == 'unresolved_control_transfer'
    print('SIMD alias, exact bit transfer, store overlap and control-transfer refusal passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--inspect', action='store_true')
    main() if parser.parse_args().inspect else self_test()
