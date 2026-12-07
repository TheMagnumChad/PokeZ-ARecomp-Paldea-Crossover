"""Verify two passive observation sites in the original protected provider loop."""

from argparse import ArgumentParser
import json
import re

from build_za_hotel_host_clock import require
from za_native_hotel_saved_pose_compare import released_report
import za_poco_grid_provider_nonzero_algorithm as algorithm
import za_poco_grid_provider_scope_preflight as prior


JOB = 'paldea-za-poco-grid-provider-loop-preflight-02'
KIND = 'za_exact_provider_protected_range_emission'
ALGORITHM_JOB = 'paldea-za-poco-grid-provider-nonzero-algorithm-01'
ALGORITHM_SHA = 'b25e4f9307582296ca57a66136135ad10f98cbb266ce73b4bf47e2f4d3b56a1a'
EVENTS = {**prior.EVENTS, 'range_test': prior.TAG + 8, 'item_byte': prior.TAG + 9}
BEGIN_END, RANGE_CMP, RANGE_BRANCH = 0x29CE224, 0x29CE228, 0x29CE22C
EMPTY_ZERO, JOIN, RETURN_ADD = 0x29CE230, 0x29CE234, 0x29CE238
LOOP_ZERO, BYTE, ADVANCE, LOOP_CMP, ACCUMULATE, LOOP_EXIT, BACKEDGE = range(0x29CE244, 0x29CE260, 4)


def register(name):
    return ('reg', name)


def exact_loop(rows):
    by_pc = {row['address']: row for row in rows}
    graph, branches, unsafe = prior.flow.control_flow(rows)
    for pc, expected in {
        BEGIN_END: ('ldp', [register('x9'), register('x10'), ('mem', 'x8', None, 24)]),
        RANGE_CMP: ('cmp', [register('x9'), register('x10')]),
        RANGE_BRANCH: ('b.ne', [('imm', LOOP_ZERO)]),
        BYTE: ('ldrb', [register('w12'), ('mem', 'x9', None, 16)]),
        ADVANCE: ('add', [register('x9'), register('x9'), ('imm', 24)]),
        LOOP_CMP: ('cmp', [register('x9'), register('x10')]),
        ACCUMULATE: ('add', [register('x11'), register('x11'), register('x12')]),
        LOOP_EXIT: ('b.eq', [('imm', JOIN)]),
        BACKEDGE: ('b', [('imm', BYTE)]),
        RETURN_ADD: ('add', [register('x21'), register('x11'), register('x21')]),
    }.items():
        row = by_pc[pc]
        require((row['operation'], row['operands']) == expected and not row['writeback']
                and not any(any(value) for value in row['transforms']), 'The exact original range traversal or unsigned accumulation changed')
    require(algorithm.zero_move(by_pc[EMPTY_ZERO], 'x11') and algorithm.zero_move(by_pc[LOOP_ZERO], 'x11')
            and algorithm.zero_move(by_pc[algorithm.ZERO_BASE], 'x21')
            and not {'11', '21'} & by_pc[JOIN]['written']
            and graph[algorithm.ZERO_BASE] == (BEGIN_END,)
            and all(graph[pc] == (pc + 4,) for pc in (BEGIN_END, RANGE_CMP, EMPTY_ZERO, JOIN, LOOP_ZERO, BYTE, ADVANCE, LOOP_CMP, ACCUMULATE))
            and branches[RANGE_BRANCH] == (LOOP_ZERO, EMPTY_ZERO) and branches[LOOP_EXIT] == (JOIN, BACKEDGE)
            and graph[BACKEDGE] == (BYTE,)
            and {pc for pc, edges in graph.items() if BYTE in edges} == {LOOP_ZERO, BACKEDGE}
            and not unsafe.intersection(range(BEGIN_END, BACKEDGE + 4, 4)),
            'The exact original zero initialization, loop exit or recurrence is unavailable')
    return {'range_begin_end_offsets': [24, 32], 'entry_width_bytes': 24, 'entry_byte_offset': 16,
            'empty_range_skips_item_load': True, 'returned_sum_width_bits': 64,
            'backedge': [hex(BACKEDGE), hex(BYTE)], 'backedge_skips_sum_initialization': True}


def augment_helper(gen, module, baseline):
    compare = prior.lift_statement(module, prior.BASE + RANGE_CMP, 'op').code
    branch = prior.lift_statement(module, prior.BASE + RANGE_BRANCH, 'bcond')
    byte = prior.lift_statement(module, prior.BASE + BYTE, 'op').code
    pair = prior.lift_statement(module, prior.BASE + BEGIN_END, 'op').code
    target = prior.BASE + LOOP_ZERO
    require(branch.target == target and branch.cond == 'COND_NE(c)' and baseline.count(f'L_{target:x}:;') == 1
            and all(f'c->x[{lane}]' in compare for lane in (9, 10))
            and all(f'c->x[{lane}] =' in pair for lane in (9, 10))
            and re.search(r'c->x\[12\] = \(uint(?:32|64)_t\)\(v\);', byte)
            and 'LD8(ea)' in byte, 'Exact original compared pair or original unsigned byte is not materialized')
    jump = f'goto L_{target:x};'
    fused = gen.flagfuse.fused_stmt(compare, branch.cond)
    if fused and '    ' + fused.replace('{JUMP}', jump) in baseline:
        compare_line = '    ' + fused.replace('{JUMP}', jump)
        compare_index = prior.position(baseline, compare_line)
    else:
        compare_line = '    ' + compare
        branch_line = f'    if ({branch.cond}) {{ {jump} }}'
        compare_index = prior.position(baseline, branch_line) - 1
        require(compare_index >= 0 and baseline[compare_index] == compare_line,
                'The unique original range branch has no immediately preceding exact compare')
    byte_line = '    ' + byte
    byte_index = prior.position(baseline, byte_line)
    require(compare_index > 0 and baseline[compare_index - 1] == '    ' + pair
            and byte_index > compare_index, 'Expected exact compare after paired load and separate original item statement')
    result = baseline.copy()
    range_hook = f'(void)rt_hook(c, {gen.hx(EVENTS["range_test"])});'
    item_hook = f'(void)rt_hook(c, {gen.hx(EVENTS["item_byte"])});'
    result[compare_index] = f'    {range_hook} {compare_line.strip()}'
    result[byte_index] = f'{byte_line} {item_hook}'
    require(result[compare_index].replace(f'{range_hook} ', '', 1) == compare_line
            and result[byte_index].removesuffix(' ' + item_hook) == byte_line,
            'An original operation changed around the markers')
    return result


def body_emission(gen, module, entry, end, labels, tables, emit):
    baseline, marked = prior.body_emission(gen, module, entry, end, labels, tables, emit)
    if entry == prior.CALLEE:
        exact_loop(prior.observed_rows(module, entry, end))
        marked = augment_helper(gen, module, marked)
    return baseline, marked


def preflight():
    algorithm.authority()
    authority = released_report(ALGORITHM_JOB, ALGORITHM_SHA)
    require(authority['kind'] == 'za_exact_provider_nonzero_field_return_algorithm'
            and authority['original_helper_words'] == 39 and authority['poco_scope_receipt_sha256'] == algorithm.POCO_SHA
            and authority['stock_scope_receipt_sha256'] == algorithm.STOCK_SHA
            and authority['algorithm']['result_is_x11_when_only_proved_x21_source_is_zero'] is True,
            'The exact originally authenticated two-arm and helper algorithm authority changed')
    old = released_report(prior.PREFLIGHT_JOB, algorithm.observer.PREFLIGHT_SHA)

    def combined(gen, module, entry, end, site, labels, tables, emit):
        require(site == prior.P_USE and entry == prior.CALLER, 'The exact original caller interval changed')
        helper_end = prior.CALLEE + prior.CALLEE_SIZE
        helper_labels, _, helper_tables = module.scan(prior.CALLEE, helper_end)
        caller, caller_marked = prior.body_emission(gen, module, entry, end, labels, tables, emit)
        helper, helper_marked = prior.body_emission(gen, module, prior.CALLEE, helper_end, helper_labels, helper_tables, emit)
        for pc, stock, marked, row in zip((prior.CALLER, prior.CALLEE), (caller, helper), (caller_marked, helper_marked), old['owners'], strict=True):
            require(row['entry_offset'] == hex(pc - prior.BASE) and row['original_emission_sha256'] == prior.digest_rows(stock)
                    and row['marked_emission_sha256'] == prior.digest_rows(marked), 'An old original or scoped emission changed')
        loop = exact_loop(prior.observed_rows(module, prior.CALLEE, helper_end))
        marked = augment_helper(gen, module, helper_marked)
        return caller_marked, {'owners': [
            {'entry_offset': hex(pc - prior.BASE), 'original_emission_sha256': prior.digest_rows(stock),
             'marked_emission_sha256': prior.digest_rows(updated)}
            for pc, stock, updated in ((prior.CALLER, caller, caller_marked), (prior.CALLEE, helper, marked))],
            'original_loop': loop}

    stock, proof = prior.suffix.inline.previous.pair.previous.stock_emission(combined, prior.P_USE)
    require(stock['library_sha256'] == old['stock_library_sha256'], 'The exact stock library changed')
    return {'kind': KIND, 'algorithm_receipt_sha256': ALGORITHM_SHA,
            'prior_emission_sha256': algorithm.observer.PREFLIGHT_SHA, 'stock_library_sha256': stock['library_sha256'],
            'event_order': list(EVENTS), 'owner_words': [282, 39], 'caller_emission_unchanged': True,
            'additional_guest_memory_reads_or_writes': 0, 'redirect_targets': 0,
            'observations': [hex(RANGE_CMP), hex(BYTE)], **proof}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(preflight(), sort_keys=True), flush=True)
