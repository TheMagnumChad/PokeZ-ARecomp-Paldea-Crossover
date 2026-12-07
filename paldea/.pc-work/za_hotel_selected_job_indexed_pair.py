"""Check the exact live job-row address and the callback's first memory access."""

from argparse import ArgumentParser
from dataclasses import dataclass, replace
import json

from build_za_hotel_host_clock import require
from za_hotel_selected_job_value_flow import (
    FLOW_SHA, LIVE_SHA, direct_load, lane, loaded_consumer, observe,
)
from za_native_hotel_saved_pose_compare import released_report


FIELD_JOB = 'paldea-unified-za-hotel-selected-job-loaded-field-01'
FIELD_SHA = '4465582b8743148997f5ef3c5c83b791655ed38d1bfdb17d3025fd98c2190794'
REGISTER_WIDTH = {'w': 4, 'x': 8, 's': 4, 'd': 8, 'q': 16}


@dataclass(frozen=True)
class RowAddress:
    receiver: int = 0
    stride: int = 0
    displacement: int = 0
    signed_index: bool = False

    def scaled(self, shift):
        if not 0 <= shift <= 16:
            raise ValueError('Unsupported fixed shift')
        scale = 1 << shift
        return RowAddress(self.receiver * scale, self.stride * scale, self.displacement * scale, self.signed_index)

    def __add__(self, other):
        if self.stride and other.stride and self.signed_index != other.signed_index:
            raise ValueError('Mixed index transformations')
        return RowAddress(self.receiver + other.receiver, self.stride + other.stride,
                          self.displacement + other.displacement, self.signed_index or other.signed_index)


def indexed_return(words, arm):
    if len(words) != 3 or words[-1]['operation'] != 'ret' or words[-1]['operands'] not in ([], [('reg', 'lr')], [('reg', 'x30')]):
        return {'role': 'unsupported_leaf_return'}
    terms = {'x0': RowAddress(receiver=1), 'w1': RowAddress(stride=1)}

    def operand_term(word, position):
        kind, operand = word['operands'][position]
        extension, shift_type, shift = word['transforms'][position]
        if shift_type not in (0, arm.ARM64_SFT_LSL) or (shift_type == 0 and shift):
            raise ValueError('Unsupported operand shift')
        if kind == 'imm' and extension == 0:
            return RowAddress(displacement=operand).scaled(shift)
        if kind != 'reg':
            raise ValueError('Expected the exact register or immediate address term')
        if extension in (arm.ARM64_EXT_SXTW, arm.ARM64_EXT_UXTW) and operand in ('w1', 'x1'):
            term = replace(terms['w1'], signed_index=extension == arm.ARM64_EXT_SXTW)
            if term.receiver or not term.stride or term.displacement:
                raise ValueError('Index extension is not rooted in its original input')
            return term.scaled(shift)
        if extension:
            raise ValueError('Unsupported register extension')
        return terms[operand].scaled(shift)

    try:
        for word in words[:-1]:
            op, parts = word['operation'], word['operands']
            if len(parts) < 2 or parts[0][0] != 'reg' or word['writeback'] or not parts[0][1].startswith('x'):
                raise ValueError('Unrecognized exact destination')
            target = parts[0][1]
            if op == 'add' and len(parts) == 3:
                result = operand_term(word, 1) + operand_term(word, 2)
            elif op == 'mov' and len(parts) == 2:
                result = operand_term(word, 1)
            elif op in ('sxtw', 'uxtw') and parts[1:] == [('reg', 'w1')]:
                result = replace(terms['w1'], signed_index=op == 'sxtw')
            elif op in ('sbfiz', 'ubfiz') and len(parts) == 4 and parts[1] == ('reg', 'x1') and parts[3] == ('imm', 32):
                if parts[2][0] != 'imm':
                    raise ValueError('Expected the exact index scaling immediate')
                result = replace(terms['w1'], signed_index=op == 'sbfiz').scaled(parts[2][1])
            elif op == 'lsl' and len(parts) == 3 and parts[2][0] == 'imm':
                result = operand_term(word, 1).scaled(parts[2][1])
            else:
                raise ValueError('Expected a supported side-effect-free expression')
            terms[target] = result
            terms.pop('w' + target[1:], None)
        candidate = terms['x0']
    except (KeyError, TypeError, ValueError):
        return {'role': 'unsupported_address_expression'}
    if candidate.receiver != 1 or not 0 < candidate.stride <= 4096 or abs(candidate.displacement) > 65536:
        return {'role': 'no_bounded_receiver_and_index_result'}
    return {'role': 'direct_indexed_receiver_address', 'index_bits': 32,
            'index_extension': 'signed' if candidate.signed_index else 'unsigned',
            'byte_stride': candidate.stride, 'base_displacement': candidate.displacement}


def memory_access(word):
    """Return exact adjacent spans only for an ordinary fixed-offset load or store."""
    op, parts = word['operation'], word['operands']
    if word['writeback'] or len(parts) < 2 or parts[-1][0] != 'mem':
        return None
    _, base, index, offset = parts[-1]
    if base != 'x0' or index or abs(offset) > 65536:
        return None
    if op in ('ldp', 'ldpsw', 'stp') and len(parts) == 3:
        direction = 'store' if op == 'stp' else 'load'
    elif len(parts) == 2 and (op in ('ldr', 'ldur', 'str', 'stur') or direct_load(word)):
        direction = 'store' if op in ('str', 'stur') else 'load'
    else:
        return None
    registers = [part[1] for part in parts[:-1] if part[0] == 'reg' and len(part[1]) > 1 and part[1][1:].isdigit()]
    if len(registers) != len(parts) - 1 or len(set(registers)) != len(registers):
        return None
    if (scalar := direct_load(word)) is not None:
        width = scalar[2]
    elif op == 'ldpsw' and all(name.startswith('x') for name in registers):
        width = 4
    else:
        widths = {REGISTER_WIDTH.get(name[0]) for name in registers}
        if len(widths) != 1 or None in widths or (op == 'ldpsw'):
            return None
        width, = widths
    return direction, [(offset + i * width, width, name) for i, name in enumerate(registers)]


def callback_fields(words):
    first = memory_access(words[0])
    if not first:
        return {'role': 'unsupported_first_returned_address_access'}
    direction, spans = first
    fields = [(span, 1) for span in spans]
    if direction == 'load' and len(fields) == 1 and spans[0][2] not in ('x0', 'w0') and len(words) > 1:
        following = memory_access(words[1])
        if following and following[0] == direction and len(following[1]) == 1:
            following_span, = following[1]
            a, size, _ = spans[0]
            b, length, _ = following_span
            if a + size <= b or b + length <= a:
                fields.append((following_span, 2))
    report = []
    for (offset, width, name), ordinal in fields:
        row = {'byte_offset': offset, 'byte_width': width, 'access_ordinal': ordinal}
        if direction == 'load' and name[:1] in ('x', 'w'):
            row.update(loaded_consumer(words, lane(name), ordinal))
        report.append(row)
    return {'role': f'bounded_{direction}_from_returned_address', 'fields': report}


def project(method, continuation, arm):
    return {'prior_field_report_sha256': FIELD_SHA, 'exact_returned_address': indexed_return(method, arm),
            'callback_first_field_access': callback_fields(continuation), 'distinct_area_identity_verified': False}


def inspect():
    prior = released_report(FIELD_JOB, FIELD_SHA)
    require(prior['native_receipt_sha256'] == LIVE_SHA and prior['prior_window_report_sha256'] == FLOW_SHA
            and prior['exact_method_result_origin'] == {'role': 'no_supported_direct_pointer_load_at_return'}
            and prior['exact_second_result_field'] == {'role': 'first_memory_base_is_not_supported_scalar_load'},
            'The prior exact getter and scalar-read refusals changed')
    return observe(exact_field=True, project=project)


def self_test():
    from types import SimpleNamespace

    arm = SimpleNamespace(ARM64_EXT_SXTW=7, ARM64_EXT_UXTW=3, ARM64_SFT_LSL=1)

    def word(op, *parts, transforms=None, reads=(), written=()):
        return {'operation': op, 'operands': list(parts), 'transforms': transforms or [(0, 0, 0)] * len(parts),
                'writeback': False, 'read': set(reads), 'written': set(written)}

    method = [word('sbfiz', ('reg', 'x8'), ('reg', 'x1'), ('imm', 4), ('imm', 32)),
              word('add', ('reg', 'x0'), ('reg', 'x0'), ('reg', 'x8')), word('ret')]
    assert indexed_return(method, arm) == {'role': 'direct_indexed_receiver_address', 'index_bits': 32,
                                           'index_extension': 'signed', 'byte_stride': 16, 'base_displacement': 0}
    assert indexed_return([method[0], word('bl', ('imm', 1)), method[2]], arm)['role'] == 'unsupported_address_expression'
    pair = word('ldp', ('reg', 'x8'), ('reg', 'x9'), ('mem', 'x0', None, 16))
    got = callback_fields([pair, word('cbz', reads=('8',))])
    assert [x['byte_offset'] for x in got['fields']] == [16, 24] and got['fields'][0]['first_consumer'] == 'direct_test'
    assert callback_fields([pair | {'writeback': True}])['role'] == 'unsupported_first_returned_address_access'
    print('Indexed address, paired byte spans, explicit use and unsupported shape checks passed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--inspect', action='store_true')
    if parser.parse_args().inspect:
        print(json.dumps(inspect()), flush=True)
    else:
        self_test()
