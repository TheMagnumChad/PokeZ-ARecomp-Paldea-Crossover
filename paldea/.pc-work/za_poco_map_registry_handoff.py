"""Bound the map-side destination-registry scalar and its adjacent witnessed call."""

from time import monotonic

START = monotonic()

from argparse import ArgumentParser
import json

import za_poco_map_owner_flow as flow
from za_hotel_selected_job_value_flow import first_use


first = flow.first
CELL, POINTER, SCALAR = 0x3EC6CA8, 0x183BA0, 0x183BA4
SITE, TARGET = 0x183BC0, 0x185F60
TAXI = ('paldea-unified-za-taxi-destination-registry-02',
        '872ccea78782db1b0b976262ed9d2ac5f7708f3fcd5aa9cccfd6d11db80827ec',
        '92e5c27fbd496d4a2fe76e8362083e083ec9a49a0bbfd9276d11edfe461f9128')
HOST = ('paldea-unified-za-poco-map-first-entry-build-01',
        'c883729a57be0610fd639fa549adbb24241fc5285cf4feb23e5ef8fcee0d73a6',
        'f7d94a02b6a1e697e5a33745300dffbb00016d0d8bb8a6a18cee9b4a662114a4')
HOST_RECEIPT = '2f27bc77cdac6dbc0e339cf19ec74b70c5003b2da62273542482454fe762b028'


def closed(pins):
    job, lease, child = pins
    root = first.PRIVATE / 'runs' / job
    profile = json.loads(first.sealed(root / 'profile.json', 16 << 10, lease))
    first.require((profile['label'], profile['status'], profile['exit_code']) == (job, 'passed', 0)
                  and profile['all_children_exited'] is profile['lease_released'] is True,
                  'An exact sibling receipt is not closed.')
    return json.loads(first.sealed(root / 'child.log', 192 << 10, child).splitlines()[-1])


def admission():
    flow.admission()
    first.require((5, SITE + 4, TARGET) in first.admission(), 'The exact first-map call observation changed.')
    taxi, host = closed(TAXI), closed(HOST)
    archived = json.loads(first.sealed(first.PRIVATE / 'za-poco-map-first-entry-01' / 'receipt.json',
                                      16 << 10, HOST_RECEIPT))
    native = json.loads(first.sealed(first.QA / first.RUN / 'receipt.json', 64 << 10, first.NATIVE))
    first.require(host == archived and host['host_sha256'] == native['profile_identity']['host_sha256']
                  and host['expected_unchanged_library_sha256'] == native['profile_identity']['library_sha256']
                  and host['stock_import_symbol_set_matched'] is host['stock_inputs_unchanged'] is True,
                  'The archived map observer and signed native host identity changed.')
    direct = {'load': hex(POINTER), 'page_setup': '0x183b98', 'result_register': 'x8', 'owner': hex(flow.OWNER[0])}
    scalar = {'load': hex(POINTER), 'owner': hex(flow.OWNER[0]), 'at': hex(SCALAR), 'operation': 'ldr',
              'operands': [['reg', 'w9'], ['mem', 'x8', None, 640]]}
    first.require(taxi['registry_cell'] == hex(CELL) and direct in taxi['registry_reads']
                  and scalar in taxi['initial_access_640_or_lookup'], 'The exact destination registry overlap changed.')


def scalar_use(by_pc, graph, branches, owner):
    ops = []
    for at in range(SCALAR + 4, min(SITE, SCALAR + 8 * 4) + 4, 4):
        row = by_pc[at]
        memories = [arg for arg in row['operands'] if arg[0] == 'mem']
        ops.append((row['operation'], row['read'], row['written'],
                    {flow.reg(arg[2]) for arg in memories}, {flow.reg(arg[1]) for arg in memories}))
    result = first_use(ops, '9', result=False)
    at = SCALAR + 4 * result['instruction_ordinal']
    explicit = result['role'] in ('direct_test', 'memory_index', 'memory_base', 'explicit_store_value',
                                  'register_transfer', 'other_explicit_read')
    live = explicit and at in flow.reachable(graph, owner)
    origins = flow.origins(by_pc, graph, owner, at, 'x9', depth=0) if live else []
    exact = len(origins) == 1 and origins[0].get('offset') == hex(SCALAR)
    arms = {}
    if exact and at in branches and result['role'] == 'direct_test':
        cut = graph | {at: ()}
        for label, successor in zip(('taken', 'fallthrough'), branches[at], strict=True):
            arms[label] = SITE in flow.reachable(cut, successor) if successor in cut else None
    return result | {'site': hex(at), 'known_reaching_definitions': origins,
                     'exact_load_only_known_reaching_definition': exact,
                     'known_branch_arm_reaches_call_without_retest': arms}


def deadline():
    first.require(monotonic() - START < 1.70, 'Bounded source observation reached its time limit.')


def inspect(native, decoder, arm):
    extents = native.eh_frame_ranges()
    first.require(0 < len(extents) <= first.MAX_EXTENTS and
                  {(lo, hi) for lo, hi in extents if lo <= SCALAR <= SITE < hi} == {flow.OWNER},
                  'The exact map owner extent changed.')
    first.require(first.resolve_edge(native.word, (native.lo, native.hi), SITE, TARGET)['form'] == 'direct_link',
                  'The exact witnessed map call changed.')

    def decode(lo, hi):
        deadline()
        rows = [flow.projection_word(ins, arm) for ins in first.instructions(native, decoder, lo, hi)]
        first.require([row['address'] for row in rows] == list(range(lo, hi, 4)), 'Incomplete exact code extent.')
        return rows

    rows = decode(*flow.OWNER)
    by_pc, graph, branches, opaque = flow.cfg(rows)
    owner = flow.OWNER[0]
    first.require(flow.direct_load(by_pc[SCALAR]) == ('9', ('mem', 'x8', None, 640), 4),
                  'The requested map registry scalar changed.')
    reached = flow.reachable(graph, owner)
    args = {arg: flow.origins(by_pc, graph, owner, SITE, arg, depth=1) for arg in ('x0', 'x1', 'x2')} if SITE in reached else {}
    ends = {hi for lo, hi in extents if lo == TARGET}
    target = {'status': 'withheld_no_unique_bounded_target_extent', 'extent_candidates': len(ends)}
    if len(ends) == 1:
        end, = ends
        if native.lo <= TARGET < end <= native.hi and end - TARGET <= flow.TARGET_BYTES:
            regions = tuple((name, at, at + width) for name, (at, width) in
                            ((name, getattr(native.nso, name)) for name in ('rodata', 'data')))
            target = flow.target_projection(decode(TARGET, end), TARGET, regions) | {'extent_bytes': end - TARGET}
        else:
            target = {'status': 'withheld_target_outside_text_or_cap', 'extent_bytes': end - TARGET}
    return {'registry_scalar_first_use': scalar_use(by_pc, graph, branches, owner), 'call_known_reachable': SITE in reached,
            'open_owner_control_count': len(opaque & reached), 'call_arguments': args,
            'call_x0_first_continuation_use': flow.first_continuation_use(by_pc, SITE), 'callee': target}


def probe():
    admission()
    deadline()
    path = first.staged_main_path()
    before = path.stat()
    first.require(first.digest(path) == first.STOCK_MAIN_SHA, 'The exact stock native module changed.')
    module, decoder, arm, _ = first.cached_analyzer()
    result = inspect(module('main', path, 0, 'c'), decoder, arm)
    after = path.stat()
    first.require((before.st_size, before.st_mtime_ns, before.st_ino) ==
                  (after.st_size, after.st_mtime_ns, after.st_ino), 'The exact stock native module changed during observation.')
    deadline()
    print(json.dumps({'kind': 'za_map_shared_registry_scalar_and_call_projection', 'taxi_child_sha256': TAXI[2],
                      'map_first_edges_child_sha256': flow.PRIOR_CHILD, 'map_observer_host_receipt_sha256': HOST_RECEIPT,
                      'stock_main_sha256': first.STOCK_MAIN_SHA, 'call_site': hex(SITE), 'callee_entry': hex(TARGET),
                      **result, 'native_geography_provider_proved': False, 'raw_code_or_payload_emitted': False},
                     allow_nan=False), flush=True)


def self_test():
    def row(at, op, *operands, read=(), written=()):
        return {'address': at, 'operation': op, 'operands': operands, 'read': set(read), 'written': set(written),
                'transforms': [(0, 0, 0)] * len(operands), 'writeback': False}

    def graph(use):
        rows = [row(SCALAR, 'ldr', ('reg', 'w9'), ('mem', 'x8', None, 640), written=('9',)),
                use, *[row(at, 'nop') for at in range(SCALAR + 8, SITE, 4)], row(SITE, 'bl', ('imm', TARGET)),
                row(SITE + 4, 'ret')]
        by_pc, cfg, branches, _ = flow.cfg(rows)
        return scalar_use(by_pc, cfg, branches, SCALAR)

    good = graph(row(SCALAR + 4, 'cbz', ('reg', 'w9'), ('imm', SITE), read=('9',)))
    assert good['role'] == 'direct_test' and good['exact_load_only_known_reaching_definition']
    assert good['known_branch_arm_reaches_call_without_retest'] == {'taken': True, 'fallthrough': True}
    bad = graph(row(SCALAR + 4, 'mov', ('reg', 'w9'), ('imm', 0), written=('9',)))
    assert bad['role'] == 'overwritten_before_explicit_read' and not bad['exact_load_only_known_reaching_definition']
    from struct import pack_into, unpack_from
    from types import SimpleNamespace

    _, decoder, arm, _ = first.cached_analyzer()
    end = TARGET + 8
    image = bytearray(end)
    for offset in range(*flow.OWNER, 4):
        pack_into('<I', image, offset, 0xD503201F)
    pack_into('<II', image, SCALAR, 0xB9428109, 0x34000009 | (((SITE - SCALAR - 4) // 4) << 5))
    pack_into('<II', image, SITE, 0x94000000 | ((TARGET - SITE) // 4), 0xD65F03C0)
    pack_into('<II', image, TARGET, 0xAA0103E0, 0xD65F03C0)
    synthetic = SimpleNamespace(lo=flow.OWNER[0], hi=end, image=image, nso=SimpleNamespace(rodata=(end, 0), data=(end, 0)),
                                eh_frame_ranges=lambda: [flow.OWNER, (TARGET, end)],
                                word=lambda at: unpack_from('<I', image, at)[0])
    checked = inspect(synthetic, decoder, arm)
    assert checked['call_known_reachable'] and set(checked['call_arguments']) == {'x0', 'x1', 'x2'}
    assert checked['registry_scalar_first_use']['exact_load_only_known_reaching_definition']
    assert checked['callee']['normal_return_count'] == 1 and not checked['callee']['x0_return_type_proved']
    print('Synthetic scalar, bounded call/return and closed sibling admissions passed.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = cli.parse_args()
    if args.self_test:
        admission()
        self_test()
    else:
        probe()
