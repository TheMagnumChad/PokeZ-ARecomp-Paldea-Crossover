"""Classify the first local effects of the sealed bedroom camera refresh call."""

from argparse import ArgumentParser
import json
import re
from struct import unpack_from

from build_za_hotel_host_clock import digest, require
from verify_violet_academy_plus_consumer import cached_analyzer
from za_hotel_selected_job_value_flow import projection_word
from za_native_archive_audit import staged_main_path
from za_native_home_camera_pitch import POST_ENTRY, POST_RETURN, RUN, hold, observe, verify_setter


NATIVE = 'adbb7305e515966a74c45b97153d3488223d895ad7ddb6441ca13cd9c250b7b7'
PITCH = 'b9385837eb9db2f01e3864f10685041f90fb0c37e8d11f07864acedb0387d406'
WORDS = 16
LOAD = {'ldr', 'ldur', 'ldp', 'ldrb', 'ldrh', 'ldrsw', 'ldursw'}
STORE = {'str', 'stur', 'stp', 'strb', 'strh'}
FLOAT = {'fadd', 'fsub', 'fmul', 'fdiv', 'fmadd', 'fmsub', 'fneg', 'fabs', 'fsqrt', 'fcvt'}
LOCAL = FLOAT | {'mov', 'fmov', 'add', 'sub', 'sxtw', 'uxtw', 'lsl', 'lsr', 'nop', 'adr', 'adrp'}
TEST = {'cmp', 'cmn', 'tst', 'fcmp', 'fcmpe', 'cbz', 'cbnz', 'tbz', 'tbnz'}
RESULTS = {'0': 'abi_x0', '1': 'abi_x1', **{f'v{i}': f'abi_v{i}' for i in range(4)}}
MEM_WIDTH = {'b': 1, 'h': 2, 's': 4, 'd': 8, 'w': 4, 'x': 8, 'q': 16}
NARROW_MEM = {'ldrb': 1, 'ldrh': 2, 'ldrsw': 4, 'ldursw': 4, 'strb': 1, 'strh': 2}


def admission():
    run = observe.QA / RUN
    native = json.loads(observe.seal(run / 'receipt.json', NATIVE))
    hold.completed_run(run, f'paldea-unified-za-{RUN}', observe.FRAMES)
    observe.room_receipt(native)
    observed = json.loads(observe.seal(run / 'home-camera-hold-observation.json', PITCH))
    guard = observed['native_guard']
    require(observed['native_receipt_sha256'] == NATIVE and observed['status'] == 'room_pitch_bracket_measured'
            and observed['original_violet_optical_pose_proven'] is False
            and guard['retained_exact_room_delivery_guard'] is True and guard['first_refused_predicate'] is None
            and tuple(observed['post_getter_samples']) == ('before_walk', 'after_walk', 'lower_s1', 'higher_s1'),
            'Expected the exact released relative-vector and room witness')


def lane(name):
    if name and re.fullmatch(r'[bhsdqv][0-9]+', name):
        return 'v' + name[1:]
    if name and re.fullmatch(r'[wx][0-9]+', name):
        return name[1:]
    return name


def provenance(words, start):
    """One straight-line slice of lexical roles, ending before any unmodeled effect."""
    origins = {key: {value} for key, value in start.items()}
    uses, first_math, first_store = {}, None, None
    status = 'window_bound'
    count = 0
    for count, word in enumerate(words, 1):
        op, operands, transfer = word['operation'], word['operands'], word['transfer']
        reads = {lane(reg) for reg in word['read']}
        written = {lane(reg) for reg in word['written']}
        boundary = op in {'ret', 'bl', 'blr', 'b', 'br', 'cbz', 'cbnz', 'tbz', 'tbnz'} or op.startswith('b.')
        if transfer and not boundary or not (op in LOCAL | LOAD | STORE | TEST or boundary):
            status = 'unsupported_effect'
            break
        fields = [part for part in operands if part[0] == 'mem']
        if op in LOAD | STORE and (len(fields) != 1 or fields[0][2] is not None
                                   or word['writeback'] and (fields[0][1] != 'sp' or op not in STORE)):
            status = 'unsupported_memory_form'
            break
        base = lane(fields[0][1]) if fields else None
        tags = set().union(*(origins.get(reg, set()) for reg in reads))
        address_tags = origins.get(base, set())
        width = None
        if fields:
            data = operands[:operands.index(fields[0])]
            if (len(data) != (2 if op in {'ldp', 'stp'} else 1)
                    or any(part[0] != 'reg' or part[1][0] not in MEM_WIDTH for part in data)):
                status = 'unsupported_memory_width'
                break
            width = NARROW_MEM.get(op, sum(MEM_WIDTH[part[1][0]] for part in data))
        if op in FLOAT and tags and first_math is None:
            first_math = {'ordinal': count, 'value_origins': sorted(tags)}
        for tag in sorted(tags | address_tags):
            if tag in address_tags:
                kind = 'memory_write_base' if op in STORE else 'memory_read_base'
            elif op in STORE:
                kind = 'memory_store_value'
            elif op in TEST:
                kind = 'tested_value'
            elif op in {'mov', 'fmov'}:
                kind = 'register_copy'
            elif op.startswith('f'):
                kind = 'floating_point_input'
            else:
                kind = 'explicit_value_input'
            use = {'ordinal': count, 'role': kind}
            if width is not None:
                use['memory_access_bytes'] = width
            uses.setdefault(tag, use)
        if boundary:
            status = ('return' if op == 'ret' else 'call_boundary' if op in {'bl', 'blr'} else
                      'control_flow_boundary')
            break
        if op in STORE:
            value_tags = set().union(*(origins.get(lane(part[1]), set()) for part in operands if part[0] == 'reg'))
            if base != 'sp' or value_tags:
                first_store = {'ordinal': count, 'memory_access_bytes': width, 'address_origins': sorted(address_tags),
                               'value_origins': sorted(value_tags),
                               'kind': 'stack_spill' if base == 'sp' else 'tracked_base' if address_tags else 'unknown_base'}
                status = 'memory_write_boundary'
                break
        for reg in written:
            origins.pop(reg, None)
            if tags and reg not in {'sp', 'nzcv', 'lr', '30'} and op in LOCAL | LOAD:
                origins[reg] = tags
    candidate_roles = {RESULTS[reg]: sorted(origins[reg]) for reg in RESULTS if reg in origins}
    return {'decoded_words': count, 'stop': status, 'first_explicit_uses': uses,
            'first_floating_point_math': first_math, 'first_memory_write': first_store,
            'live_candidate_carriers_at_boundary': candidate_roles}


def containing(extents, at, low, high):
    result = {(lo, hi) for lo, hi in extents if low <= lo <= at and at + 4 <= hi <= high}
    require(len(result) == 1, 'One exact camera site lacks a unique stock unwind owner')
    return result.pop()


def inspect(native, decoder, arm, capstone):
    extents = native.eh_frame_ranges()
    require(0 < len(extents) <= 350_000, 'Unexpected original unwind extent count')
    entry = containing(extents, POST_ENTRY, native.lo, native.hi)
    caller = containing(extents, POST_RETURN, native.lo, native.hi)
    require(entry[0] == POST_ENTRY and caller[0] == hold.SETTER
            and containing(extents, POST_RETURN - 4, native.lo, native.hi) == caller,
            'The exact post-refresh callee or caller unwind owner changed')
    verify_setter((native.lo, native.hi - native.lo), lambda at: unpack_from('<I', native.image, at)[0])
    transfer = {capstone.CS_GRP_JUMP, capstone.CS_GRP_CALL, capstone.CS_GRP_RET, capstone.CS_GRP_INT,
                capstone.CS_GRP_IRET, capstone.CS_GRP_BRANCH_RELATIVE}

    def window(start, end):
        for at in range(start, min(end, start + 4 * WORDS), 4):
            instructions = tuple(decoder.disasm(native.image[at:at + 4], at, 1))
            require(len(instructions) == 1 and instructions[0].size == 4 and instructions[0].address == at,
                    'The exact local instruction did not decode completely')
            instruction, = instructions
            yield projection_word(instruction, arm) | {'transfer': not transfer.isdisjoint(instruction.groups)}

    callee = provenance(window(POST_ENTRY, entry[1]), {'0': 'relative_x0_input', '8': 'possible_indirect_result_x8'})
    downstream = provenance(window(POST_RETURN, caller[1]), RESULTS)
    return {'callee_prefix': callee, 'caller_continuation': downstream,
            'callee_reached_unmerged_return': callee['stop'] == 'return',
            'world_eye_orientation_and_fov_binding_verified': False,
            'required_positive_evidence': ['room_scoped_world_eye_and_orientation_input', 'typed_projection_lens_input',
                                           'same_frame_original_gbuffer_and_lighting_camera_agreement']}


def probe():
    admission()
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == observe.STOCK_MAIN_SHA, 'The exact staged Z-A 2.0.2 program changed')
    module, decoder, arm, capstone = cached_analyzer()
    result = inspect(module('main', path, 0, 'c'), decoder, arm, capstone)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'Original program changed during read')
    return {'kind': 'za_home_post_refresh_operand_roles', 'native_receipt_sha256': NATIVE,
            'pitch_observation_sha256': PITCH, 'stock_main_sha256': observe.STOCK_MAIN_SHA,
            'bound_words_per_window': WORDS, 'guest_instructions_or_values_exported': False, **result}


def self_test():
    def word(op, read=(), written=(), operands=(), transfer=False):
        return dict(operation=op, read=set(read), written=set(written), operands=operands,
                    transfer=transfer, writeback=False)

    loads = [word('ldr', ('0',), ('q0',), (('reg', 'q0'), ('mem', 'x0', None, 24))),
             word('fadd', ('v0', 'v4'), ('v0',)), word('ret', transfer=True)]
    result = provenance(loads, {'0': 'input'})
    assert result['first_explicit_uses']['input'] == {'ordinal': 1, 'role': 'memory_read_base', 'memory_access_bytes': 16}
    assert result['first_floating_point_math'] == {'ordinal': 2, 'value_origins': ['input']}
    assert result['live_candidate_carriers_at_boundary']['abi_v0'] == ['input'] and result['stop'] == 'return'
    store = word('stp', ('d0', 'd1', '8'), operands=(('reg', 'd0'), ('reg', 'd1'), ('mem', 'x8', None, 0)))
    result = provenance([*loads[:1], store, loads[-1]], {'0': 'input', '8': 'possible_sret'})
    assert result['first_memory_write']['value_origins'] == ['input']
    assert result['first_memory_write']['address_origins'] == ['possible_sret'] and result['decoded_words'] == 2
    result = provenance([word('mov', ('1',), ('0',)), word('opaque'), *loads], RESULTS)
    assert result['stop'] == 'unsupported_effect' and result['decoded_words'] == 2
    assert result['live_candidate_carriers_at_boundary']['abi_x0'] == ['abi_x1']
    print('Camera prefix load, SIMD use, possible result store and unknown-effect stop checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
