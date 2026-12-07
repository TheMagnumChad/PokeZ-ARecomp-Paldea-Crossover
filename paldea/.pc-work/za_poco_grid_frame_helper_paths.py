"""Trace the exact 23-word frame-cell helper without opening any callee body."""

from argparse import ArgumentParser
from collections import deque
import json

from build_za_hotel_host_clock import digest, require
from za_native_archive_audit import staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_poco_collision_component_store import STORES, address_copy, decode, memory_spans, writes
import za_poco_grid_frame_helper_owner as first
import za_poco_grid_field_link_gate as flow


JOB = 'paldea-za-poco-grid-frame-helper-owner-01'
SHA = 'de87d127496738754b13ab52eaff711f7de71ac5a06b2c67d460e7dcb18a6a7a'
ENTRY, WORDS = first.TARGET, 23
ARGS, STATE_CAP = tuple(str(i) for i in range(9)), 192


def project(rows):
    graph, branches, unsafe = flow.control_flow(rows)
    by_pc = {row['address']: row for row in rows}
    entry = rows[0]['address']
    active, seen = deque([(entry, (('0', 0),), ('no_local_effect', None))]), set()
    callable_paths, stores, normal_returns, boundaries = set(), set(), set(), set()
    branch_sites = set()
    while active:
        state = active.popleft()
        if state in seen:
            continue
        require(len(seen) < STATE_CAP, 'The exact helper alias state bound was exceeded')
        seen.add(state)
        at, prior, effect = state
        row = by_pc[at]
        op, operands = row['operation'], row['operands']
        aliases = dict(prior)
        if op == 'ret':
            normal_returns.add((at, effect))
            continue
        if at in branches:
            branch_sites.add(at)
        if at in unsafe or any(edge not in graph for edge in branches.get(at, ())) or not graph[at]:
            boundaries.add((at, op))
        if op in ('bl', 'blr'):
            names = tuple('x' + lane for lane in ARGS if aliases.get(lane) == 0)
            target = operands[0][1] if op == 'bl' and len(operands) == 1 and operands[0][0] == 'imm' else None
            callable_paths.add((at, target, names))
            effect = ('call_may_update_cell', at)
            aliases = {lane: off for lane, off in aliases.items() if lane not in flow.VOLATILE}
        else:
            copied = address_copy(row, aliases)
            if op.startswith(('st', 'cas', 'swp', 'ldadd', 'ldclr', 'ldset', 'ldeor', 'ldsmin', 'ldsmax', 'ldumin', 'ldumax')):
                span = memory_spans(row)
                if op not in STORES or span is None or span[0] not in aliases:
                    effect = ('unresolved_store_may_alias_cell', at)
                else:
                    base, lanes, update = span
                    for source, displacement, width in lanes:
                        offset = aliases[base] + displacement
                        if offset < 8 and offset + width > 0:
                            effect = ('exact_qword_out_store' if (offset, width) == (0, 8) else 'partial_or_wide_cell_store', at)
                            stores.add((at, effect[0], source, width))
                    if row['writeback']:
                        copied = base, aliases[base] + update
            aliases = {lane: off for lane, off in aliases.items() if lane not in writes(row)}
            if copied is not None:
                aliases[copied[0]] = copied[1]
        for following in graph[at]:
            active.append((following, tuple(sorted(aliases.items())), effect))

    proved = bool(normal_returns) and not boundaries and all(eff[0] == 'exact_qword_out_store' for _, eff in normal_returns)
    return {'reachable_original_words': len({state[0] for state in seen}),
            'exact_x0_cell_stores': [{'offset': hex(at), 'kind': kind, 'value_source_register': source, 'width_bytes': width}
                                     for at, kind, source, width in sorted(stores)],
            'exact_local_calls': [{'offset': hex(at), 'direct_target_offset': hex(destination) if destination is not None else None,
                                   'literal_cell_address_argument_lanes': names, 'callee_output_verified': False}
                                  for at, destination, names in sorted(callable_paths, key=lambda item: (item[0], item[2]))],
            'observed_cfg_branch_shapes': [{'offset': hex(at), 'kind': by_pc[at]['operation'],
                                            'taken_offset': hex(branches[at][0]), 'fallthrough_offset': hex(branches[at][1])}
                                           for at in sorted(branch_sites)],
            'normal_return_last_cell_effects': [{'return_offset': hex(at), 'kind': kind,
                                                 'effect_offset': hex(source) if source is not None else None}
                                                for at, (kind, source) in sorted(normal_returns)],
            'unsupported_or_outside_boundaries': [{'offset': hex(at), 'instruction_class': op} for at, op in sorted(boundaries)],
            'exact_local_qword_store_on_all_supported_returns': proved,
            'named_gameplay_output_or_native_result_verified': False}


def probe():
    first.authority()
    prior = released_report(JOB, SHA)
    found = prior['helper']
    require(prior['kind'] == 'za_poco_exact_frame_cell_helper_role' and prior['helper_entry_offset'] == hex(ENTRY)
            and found['status'] == 'exact_local_original_function' and found['function_bytes'] == WORDS * 4
            and found['symbol_evidence']['exact_match_count'] == 0
            and found['local_output']['status'] == 'local_output_withheld_at_control_boundary',
            'The exact initial helper extent or unresolved local control changed')
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == flow.STOCK_MAIN_SHA, 'The exact original stock helper source changed')
    module, decoder, arm, capstone = flow.cached_analyzer()
    native = module('main', path, 0, 'c')
    end = ENTRY + WORDS * 4
    require({(lo, hi) for lo, hi in native.eh_frame_ranges() if lo <= ENTRY < hi} == {(ENTRY, end)},
            'The exact original 23-word helper FDE changed')
    result = project(decode(native, decoder, arm, capstone, ENTRY, end))
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The original input changed')
    return {'kind': 'za_poco_exact_frame_helper_23_word_paths', 'helper_owner_receipt_sha256': SHA,
            'original_owned_words': WORDS, 'paths': result, 'callee_bodies_or_guest_values_emitted': False}


def self_test():
    def row(at, op, *args, written=()):
        return dict(address=at, operation=op, operands=list(args), written=set(written), transforms=[], writeback=False,
                    transfer=op in ('ret', 'cbz', 'bl'))

    base = [row(0, 'cbz', ('reg', 'w1'), ('imm', 12)), row(4, 'str', ('reg', 'x2'), ('mem', 'x0', None, 0)),
            row(8, 'ret'), row(12, 'ret')]
    result = project(base)
    assert len(result['exact_x0_cell_stores']) == 1 and not result['exact_local_qword_store_on_all_supported_returns']
    base[3] = row(12, 'bl', ('imm', 64), written=('30',))
    base += [row(16, 'ret')]
    result = project(base)
    assert result['exact_local_calls'][0]['literal_cell_address_argument_lanes'] == ('x0',)
    assert result['normal_return_last_cell_effects'][-1]['kind'] == 'call_may_update_cell'


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), sort_keys=True), flush=True)
