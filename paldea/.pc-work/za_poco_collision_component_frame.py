"""Check the one unclassified memory access immediately after the exact marker store."""

from argparse import ArgumentParser
from collections import deque
import json

from build_za_hotel_host_clock import digest, require
from verify_violet_academy_plus_consumer import cached_analyzer
from za_native_archive_audit import staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_mega_request_descriptor_word import Unproved, next_frame
from za_poco_collision_component_store import (
    OWNER, SHA as OWNER_SHA, STOCK_MAIN_SHA, STORE, address_copy, memory_spans, project, reg, writes,
)
from za_wild_pass_owner_registration import reachable


JOB = 'paldea-za-poco-collision-component-store-01'
SHA = '475503179cf33e94563fb7ffa533c52e01725d387c6315f34a8223e7954d3ce3'
ACCESS = STORE + 4
PRIOR_EFFECT = {'status': 'unresolved_memory_alias_before_known_cell_use', 'site': hex(ACCESS)}


def frame_states(rows, graph, reverse, entry, stop):
    admitted = reachable(reverse, stop)
    states, queue = {entry: (0, None)}, deque([entry])
    try:
        while queue:
            pc = queue.popleft()
            if pc == stop:
                continue
            after = next_frame(rows[pc], states[pc])
            for successor in graph[pc]:
                if successor not in admitted:
                    continue
                if successor in states:
                    if states[successor] != after:
                        return None
                else:
                    states[successor] = after
                    queue.append(successor)
    except Unproved:
        return None
    return states if stop in states else None


def frame_source(rows, reverse, states, pc, lane):
    delta = 0
    for _ in range(32):
        if lane in ('sp', '29'):
            root = states[pc][lane == '29']
            return None if root is None else root + delta
        prev = pc - 4
        if reverse.get(pc) != {prev} or prev not in states:
            return None
        row = rows[prev]
        if row['transfer']:
            return None
        if lane in writes(row):
            if len(row['operands']) < 2 or row['operands'][1][0] != 'reg':
                return None
            source = reg(row['operands'][1][1])
            copy = address_copy(row, {source: 0})
            if copy is None or copy[0] != lane:
                return None
            lane, delta = source, delta + copy[1]
        pc = prev
    return None


def frame_aliases(rows, graph, reverse, following, destination):
    require(following and following[0]['address'] == ACCESS and destination[:2] == ('sp', 8),
            'The exact stack cell or immediate following word changed')
    row = following[0]
    span = memory_spans(row)
    if span is None:
        memory = [part for part in row['operands'] if part[0] == 'mem']
        indexed = any(part[2] for part in memory)
        return {'status': 'indexed_memory_operand' if indexed else 'unsupported_memory_instruction_shape'}, None
    base, accesses, _ = span
    states = frame_states(rows, graph, reverse, OWNER, STORE)
    if states is None:
        return {'status': 'frame_not_invariant_across_reaching_paths'}, None
    frame_offset = frame_source(rows, reverse, states, STORE, base)
    if frame_offset is None:
        return {'status': 'fixed_displacement_on_unproved_base', 'base_is_frame_register': base in ('sp', '29')}, None
    relative = frame_offset + (destination[2] if base == 'sp' else 0) - states[STORE][0] - destination[1]
    intervals = [[relative + at, relative + at + width] for _, at, width in accesses]
    disjoint = all(lo >= 8 or hi <= 0 for lo, hi in intervals)
    # Preserve an exact SP alias and admit FP only if it was anchored through original entry.
    seeded = {'sp': destination[2] - destination[1], base: relative}
    if states[STORE][1] is not None:
        seeded['29'] = states[STORE][1] - states[STORE][0] - destination[1]
    return {'status': 'proved_disjoint_frame_interval' if disjoint else 'proved_frame_interval_overlaps_marker',
            'access_intervals_relative_to_marker_cell': intervals}, seeded


def probe():
    prior = released_report(JOB, SHA)
    require(prior['kind'] == 'za_poco_collision_component_exact_store_use' and prior['owner_report_sha256'] == OWNER_SHA
            and prior['store_module_offset'] == hex(STORE) and prior['addressing_base_class'] == 'current_stack_pointer'
            and prior['base_relative_cell_byte_offset'] == 8 and prior['first_caller_cell_effect'] == PRIOR_EFFECT,
            'The exact prior stack marker and unresolved access receipt changed')
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The staged original Z-A digest changed')
    module, dis, arm, capstone = cached_analyzer()
    result = project(module('main', path, 0, 'c'), dis, arm, capstone, frame_aliases=frame_aliases)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The staged original Z-A main changed')
    require(all(prior[key] == result[key] for key in ('status', 'addressing_base_class', 'base_relative_cell_byte_offset',
                                                     'first_caller_cell_effect')),
            'The exact previous marker effect failed to reproduce')
    return {'kind': 'za_poco_collision_component_first_memory_alias', 'store_report_sha256': SHA,
            'access_module_offset': hex(ACCESS), 'frame_relation': result['exact_first_access_frame_relation'],
            'first_supported_cell_effects': result.get('frame_relative_cell_effects'),
            'typed_reflection_registration_or_native_attachment_verified': False, 'game_payload_emitted': False}


def self_test():
    def row(at, op, *args, written=()):
        return dict(address=at, operation=op, operands=args, written=set(written), writeback=False, transfer=False,
                    transforms=[(0, 0, 0)] * len(args))

    before = STORE - 4
    copy = row(before, 'add', ('reg', 'x9'), ('reg', 'fp'), ('imm', 24), written=('9',))
    set_fp = row(OWNER, 'add', ('reg', 'fp'), ('reg', 'sp'), ('imm', 32), written=('fp',))
    caller = {OWNER: set_fp, before: copy}
    graph = {OWNER: (before,), before: (STORE,), STORE: ()}
    reverse = {OWNER: set(), before: {OWNER}, STORE: {before}}
    access = row(ACCESS, 'ldr', ('reg', 'x0'), ('mem', 'x9', None, 0))
    fact, aliases = frame_aliases(caller, graph, reverse, [access], ('sp', 8, 0))
    assert fact == {'status': 'proved_disjoint_frame_interval', 'access_intervals_relative_to_marker_cell': [[48, 56]]}
    assert aliases == {'sp': -8, '29': 24, '9': 48}
    same = row(ACCESS, 'ldr', ('reg', 'x0'), ('mem', 'fp', None, -24))
    assert frame_aliases(caller, graph, reverse, [same], ('sp', 8, 0))[0]['status'] == 'proved_frame_interval_overlaps_marker'
    opaque = row(ACCESS, 'ldr', ('reg', 'x0'), ('mem', 'x7', None, 0))
    assert frame_aliases(caller, graph, reverse, [opaque], ('sp', 8, 0))[1] is None
    fork = OWNER + 4
    caller[fork] = row(fork, 'sub', ('reg', 'sp'), ('reg', 'sp'), ('imm', 16), written=('sp',))
    graph[OWNER], graph[fork], reverse[fork], reverse[before] = (before, fork), (before,), {OWNER}, {OWNER, fork}
    assert frame_aliases(caller, graph, reverse, [access], ('sp', 8, 0))[0]['status'] == 'frame_not_invariant_across_reaching_paths'
    print('Exact derived frame, disjoint, overlapping, opaque, and divergent path checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
