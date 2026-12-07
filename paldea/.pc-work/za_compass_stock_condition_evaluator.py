"""Classify the bounded original condition evaluator input and its local consumers."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
import ast
from collections import deque
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from za_compass_stock_flag04_admission import MAPPING, proof
from za_native_mega_request_caller_slice import (
    BUILD, PARSER_PINS, STOCK_MAIN, TOOLS, add_cached_tools, branch_destination, extent, pinned, require, staged_main_path,
)
from za_native_mega_request_caller_slice_recovery import PROJECTORS, native_from_exact_bytes


ENTRY = MAPPING['condition_evaluator'][1]
LOOKUP = MAPPING['flag_lookup'][1]
ALPHA_SITE = MAPPING['known_alpha_evaluator_caller'][1] - 4
WORD_CAP = 192
VOLATILE = {str(index) for index in range(19)} | {'flags', 'nzcv'}
ROOT = ('object', ())


def lane(operand, width):
    if operand[0] == 'reg' and operand[1] and operand[1][0] == width and operand[1][1:].isdigit():
        return operand[1][1:]
    return None


def plain(row):
    return not row['writeback'] and not any(map(any, row['transforms']))


def propagate(row, before, direct_load):
    op, operands = row['operation'], row['operands']
    killed = row['written'] | (VOLATILE if op in ('bl', 'blr') else set())
    after = {register: origin for register, origin in before.items() if register not in killed}
    if not plain(row):
        return after
    load = direct_load(row)
    if load is not None:
        dest, (_, base, index, offset), width = load
        origin = before.get(lane(('reg', base), 'x'))
        if not index and origin and origin[0] == 'object' and 0 <= offset <= 0x400 and len(origin[1]) < 3:
            after[dest] = ('object' if width == 8 else f'word{width}', (*origin[1], offset))
    elif op == 'mov' and len(operands) == 2:
        for width in ('x', 'w'):
            dest, source = (lane(operand, width) for operand in operands)
            origin = before.get(source)
            if dest is not None and origin and (width == 'x' or origin[0] != 'object'):
                after[dest] = origin
    elif op == 'cmp' and len(operands) == 2 and operands[1] == ('imm', 2):
        origin = before.get(lane(operands[0], 'w'))
        if origin and origin[0] == 'word4':
            after['nzcv'] = ('eq2', origin[1])
    return after


def classify(rows, full_extent, *, control_flow, direct_load):
    entry = rows[0]['address']
    by_address = {row['address']: row for row in rows}
    graph, branches, unsupported = control_flow(rows)
    before = {entry: {'0': ROOT}}
    work = deque((entry,))
    while work:
        address = work.popleft()
        after = propagate(by_address[address], before[address], direct_load)
        for successor in graph[address]:
            prior = before.get(successor)
            merged = after if prior is None else {reg: origin for reg, origin in prior.items() if after.get(reg) == origin}
            if prior != merged:
                before[successor] = merged
                work.append(successor)
    comparison, forwards, flag_calls = [], [], []
    for address, origins in sorted(before.items()):
        row = by_address[address]
        op, operands = row['operation'], row['operands']
        ordinal = (address - entry) // 4
        if op in ('b.eq', 'b.ne') and 'nzcv' in origins and address in branches:
            comparison.append({'owner_word_ordinal': ordinal, 'taken_when_compared_word_equals_two': op == 'b.eq',
                               'object_indirection_count': len(origins['nzcv'][1]) - 1})
        direct = len(operands) == 1 and operands[0][0] == 'imm'
        tail = op == 'b' and direct and operands[0][1] not in by_address and full_extent
        if op == 'bl' and direct and operands[0][1] == LOOKUP:
            flag_calls.append(ordinal)
        if (op in ('bl', 'blr') or tail) and origins.get('0', ('',))[0] == 'object':
            origin = origins['0']
            forwards.append({'owner_word_ordinal': ordinal, 'transfer': 'direct_tail' if tail else op,
                             'module_relative_direct_target': hex(operands[0][1]) if direct else None,
                             'incoming_x0_forwarded_unchanged': origin == ROOT,
                             'object_indirection_count': len(origin[1])})
    return {'reachable_words': len(before), 'has_unresolved_reachable_transfer': bool(unsupported & before.keys()),
            'full_original_extent_decoded': full_extent, 'x0_rooted_32_bit_equality_to_two_candidates': comparison,
            'x0_rooted_call_forwarding_candidates': forwards, 'direct_known_flag_lookup_call_word_ordinals': flag_calls,
            'compared_word_proved_native_operator': False, 'operator_polarity_verified': False}


def projector():
    scope = {'deque': deque}
    root = Path(__file__).resolve().parent
    for name in ('za_hotel_selected_job_value_flow.py', 'za_wild_pass_owner_registration.py'):
        digest, selected = PROJECTORS[name]
        path = root / name
        tree = ast.parse(pinned(path, 128 << 10, digest), filename=str(path))
        declarations = []
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in selected:
                declarations.append(node)
            elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in selected:
                declarations.append(node)
        require(len(declarations) == len(selected), 'An exact native projection declaration changed')
        exec(compile(ast.Module(body=declarations, type_ignores=[]), str(path), 'exec'), scope)
    return scope


def analysis_tools():
    for name, digest in PARSER_PINS.items():
        pinned(TOOLS / name, 128 << 10, digest)
    add_cached_tools()
    import analyze
    import capstone
    from capstone import arm64
    import nso

    require(Path(nso.__file__).resolve() == TOOLS / 'nso.py' and Path(analyze.__file__).resolve() == TOOLS / 'analyze.py',
            'A cached native parser was shadowed')
    return analyze, capstone, arm64, nso, projector()


def probe():
    source = proof()
    analyze, capstone, arm64, nso, project = analysis_tools()
    deadline = STARTED + .85
    require(monotonic() < deadline, 'The one-second condition evaluator deadline expired before input')
    path = staged_main_path()
    before = path.stat()
    native = native_from_exact_bytes(nso, path, pinned(path, 40 << 20, STOCK_MAIN))
    lo, hi = extent(native.image, native.eh_start, native.eh_end, ENTRY, analyze.read_encoded)
    text, size = native.text
    require(native.build_id == BUILD.rstrip('0') and text <= lo == ENTRY < hi <= text + size
            and text <= ALPHA_SITE < ALPHA_SITE + 4 <= text + size, 'The pinned native evaluator or caller left original text')
    end = min(hi, lo + WORD_CAP * 4)
    decoder = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
    decoder.detail = True
    groups = {capstone.CS_GRP_JUMP, capstone.CS_GRP_CALL, capstone.CS_GRP_RET,
              capstone.CS_GRP_INT, capstone.CS_GRP_IRET, capstone.CS_GRP_BRANCH_RELATIVE}
    rows = [project['projection_word'](ins, arm64) | {'transfer': not groups.isdisjoint(ins.groups)}
            for ins in decoder.disasm(native.image[lo:end], lo)]
    require([row['address'] for row in rows] == list(range(lo, end, 4)), 'The original bounded evaluator did not fully decode')
    alpha = native.u32(ALPHA_SITE)
    result = classify(rows, end == hi, control_flow=project['control_flow'], direct_load=project['direct_load'])
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns) and monotonic() < deadline,
            'The staged program changed or the one-second condition evaluator deadline expired')
    return {'kind': 'za_compass_stock_condition_evaluator', 'source_condition_receipt_sha256': source['condition_receipt_sha256'],
            'stock_main_sha256': STOCK_MAIN, 'evaluator_offset': hex(ENTRY), 'decoded_words': len(rows), 'original_extent_bytes': hi - lo,
            'known_alpha_caller_original_direct_edge': alpha >> 26 == 0x25 and branch_destination(ALPHA_SITE, alpha) == ENTRY,
            'exact_950_owner_or_runtime_gate_verified': False, 'guest_code_or_operand_bytes_emitted': False, **result}


def self_test():
    project = projector()

    def row(at, op, *operands, writes=(), transfer=False):
        return {'address': at, 'operation': op, 'operands': list(operands), 'written': set(writes),
                'writeback': False, 'transforms': [(0, 0, 0)] * len(operands), 'transfer': transfer}

    body = [row(0, 'mov', ('reg', 'x19'), ('reg', 'x0'), writes=('19',)),
            row(4, 'ldr', ('reg', 'w8'), ('mem', 'x19', None, 16), writes=('8',)),
            row(8, 'cmp', ('reg', 'w8'), ('imm', 2), writes=('nzcv',)),
            row(12, 'b.eq', ('imm', 20), transfer=True),
            row(16, 'bl', ('imm', LOOKUP), transfer=True), row(20, 'ret', transfer=True)]
    options = {'control_flow': project['control_flow'], 'direct_load': project['direct_load']}
    view = classify(body, True, **options)
    assert view['x0_rooted_32_bit_equality_to_two_candidates'][0]['owner_word_ordinal'] == 3
    assert view['x0_rooted_call_forwarding_candidates'][0]['incoming_x0_forwarded_unchanged']
    assert view['direct_known_flag_lookup_call_word_ordinals'] == [4] and not view['operator_polarity_verified']
    bypass = row(0, 'cbz', ('reg', 'x1'), ('imm', 12), transfer=True)
    assert not classify([bypass, *body[1:]], True, **options)['x0_rooted_32_bit_equality_to_two_candidates']
    print('Rooted word comparison, direct forwarding and alternate-path refusal passed.', flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
