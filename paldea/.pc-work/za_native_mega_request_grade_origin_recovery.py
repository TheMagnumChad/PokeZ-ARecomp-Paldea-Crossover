"""Find the exact descriptor lane's reaching definitions without enumerating values."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
import json
from types import FunctionType

import za_native_mega_request_grade_origin as prior


JOB = 'paldea-unified-za-mega-request-grade-origin-01'
RECEIPT = '859f8209055a4aae2c46ce948c867a93ca1db7058488db8c04a5e9242256bcba'
SOURCE = '42e017b84d73ae33ce166f7d2bff39606830a4dc79e88125b27a08396d49cb2b'
UPSTREAM_STATES = 4096
MAX_REPORTED_SITES = 16
ALIASES = {'fp': '29', 'lr': '30'}


def admit_prior():
    prior.pinned(prior.WORK / 'za_native_mega_request_grade_origin.py', 128 << 10, SOURCE)
    root = prior.PRIVATE / 'runs' / JOB
    status = root / 'profile.json'
    prior.require(status.stat().st_size <= 16 << 10, 'The released value-origin lease is outside its bound')
    lease = json.loads(status.read_bytes())
    proof = json.loads(prior.pinned(root / 'child.log', 16 << 10, RECEIPT))
    prior.require((lease['label'], lease['status'], lease['exit_code']) == (JOB, 'passed', 0)
                  and lease['all_children_exited'] is True and lease['lease_released'] is True
                  and proof['stock_main_sha256'] == prior.STOCK_MAIN
                  and proof['stock_library_receipt_sha256'] == prior.LIBRARY
                  and proof['prior_descriptor_word_receipt_sha256'] == prior.RECEIPT
                  and proof['store_module_offset'] == hex(prior.STORE)
                  and proof['owner_internal_branch_coverage'] is True
                  and proof['store_value_shape'] == 'one_32_bit_scalar_register_lane'
                  and proof['value_origin_shapes'] == ['origin_state_limit']
                  and proof['explicit_conditional_literal_grade_select_proved'] is False,
                  'The released upstream-limit receipt or its exact store changed')


def register_lane(operand):
    if operand[0] == 'reg' and operand[1] in ALIASES:
        return ALIASES[operand[1]]
    return prior.lane(operand)


def definition(row, lane):
    op, args = row['operation'], row['operands']
    if op in ('bl', 'blr') and lane in prior.VOLATILE:
        return ('call_result_lane' if lane == '0' else 'call_clobber_boundary'), ()
    if lane not in row['written'] and not any(ALIASES.get(name) == lane for name in row['written']):
        return None
    if not args or register_lane(args[0]) != lane or row['writeback'] or any(map(any, row['transforms'])):
        return 'unresolved_register_write', ()
    if op in ('mov', 'movz', 'movn') and len(args) == 2 and args[1][0] == 'imm':
        return 'literal_definition', ()
    sources = tuple(register_lane(arg) for arg in args[1:])
    if op == 'mov' and len(sources) == 1 and sources[0] is not None:
        return 'register_copy', sources
    if op in ('add', 'sub') and len(args) == 3 and args[2][0] == 'imm' and sources[0] is not None:
        return 'immediate_arithmetic', sources[:1]
    if op == 'csel' and len(sources) == 2 and all(source is not None for source in sources):
        return 'conditional_select', sources
    if op in ('ldr', 'ldur') and len(args) == 2 and args[1][0] == 'mem' and not args[1][2]:
        return ('fixed_local_or_frame_load' if args[1][1] in ('sp', 'fp', 'x29') else 'fixed_nonframe_base_load'), ()
    return 'opaque_value_producer', ()


def walk(rows, reverse, initial, owner, limit, follow_sources):
    pending, seen, found = list(initial), set(), set()
    while pending:
        point = pending.pop()
        if point in seen:
            continue
        if len(seen) == limit:
            return found, False
        seen.add(point)
        at, lane = point
        if lane == 'zero':
            found.add((None, 'zero_register', ()))
            continue
        if at == owner:
            found.add((None, 'incoming_register', ()))
        for previous in reverse[at]:
            result = definition(rows[previous], lane)
            if result is None:
                pending.append((previous, lane))
            else:
                kind, sources = result
                found.add((previous, kind, sources))
                if follow_sources:
                    pending.extend((previous, source) for source in sources)
    return found, True


def site_report(definitions):
    sites = {(pc, kind) for pc, kind, _ in definitions}
    return {'category_and_site_count': len(sites),
            'categories': sorted({kind for _, kind in sites}),
            'sites': [{'category': kind, 'module_offset': None if pc is None else hex(pc)}
                      for pc, kind in sorted(sites, key=lambda site: (-1 if site[0] is None else site[0], site[1]))[:MAX_REPORTED_SITES]]}


def source_shapes(rows, reverse, store, lane, owner, upstream_limit=UPSTREAM_STATES):
    # The first frontier holds one lane, so its state count is bounded by the exact FDE word count.
    first, complete = walk(rows, reverse, [(store, lane)], owner, len(rows), False)
    prior.require(first and complete, 'The exact stored lane has no complete first-definition frontier')
    next_sources = {(pc, source) for pc, _, sources in first for source in sources}
    upstream, upstream_complete = walk(rows, reverse, sorted(next_sources), owner, upstream_limit, True)
    return {'first_definition_frontier_complete': True,
            'first_definition_frontier': site_report(first),
            'upstream_structural_search_complete': upstream_complete,
            'upstream_structural_definitions': site_report(upstream),
            'opaque_or_boundary_source_seen': any(kind in (
                'unresolved_register_write', 'opaque_value_producer', 'fixed_local_or_frame_load',
                'fixed_nonframe_base_load', 'incoming_register', 'call_result_lane', 'call_clobber_boundary',
            ) for _, kind, _ in first | upstream),
            'all_reaching_low_word_values_proved': False,
            'explicit_conditional_literal_grade_select_proved': False}


def probe():
    admit_prior()
    # Carry forward the exact native/FDE/BL/stack guards and replace only the value search in a private scope.
    scope = vars(prior) | {'STARTED': STARTED, 'source_value': source_shapes, 'grade_report': dict}
    scope['project_word'] = FunctionType(prior.project_word.__code__, scope)
    report = FunctionType(prior.probe.__code__, scope)()
    prior.require(report.get('first_definition_frontier_complete') is True, 'The proved scalar lane changed')
    return report | {'kind': 'za_native_mega_request_grade_origin_frontier',
                     'prior_value_limit_receipt_sha256': RECEIPT}


def self_test():
    def row(op, *args, written=()):
        return {'operation': op, 'operands': args, 'written': set(written), 'writeback': False,
                'transforms': [(0, 0, 0)] * len(args)}

    store = 3200
    rows = dict.fromkeys(range(0, store + 4, 4), row('nop'))
    reverse = {pc: [pc - 4] if pc else [] for pc in rows}
    rows[0] = row('mov', ('reg', 'w2'), ('imm', 1042), written=('2',))
    assert prior.grade_report(prior.source_value(rows, reverse, store, '2', 0))['value_origin_shapes'] == ['origin_state_limit']
    report = source_shapes(rows, reverse, store, '2', 0)
    assert report['first_definition_frontier']['sites'] == [{'category': 'literal_definition', 'module_offset': '0x0'}]
    assert '1042' not in json.dumps(report) and report['all_reaching_low_word_values_proved'] is False

    rows[4] = row('ldr', ('reg', 'w3'), ('mem', 'fp', None, -24), written=('3',))
    rows[8] = row('csel', ('reg', 'w4'), ('reg', 'w2'), ('reg', 'w3'), written=('4',))
    rows[12] = row('add', ('reg', 'w4'), ('reg', 'w4'), ('imm', 1), written=('4',))
    reverse[8].append(12)
    report = source_shapes(rows, reverse, 12, '4', 0)
    assert report['upstream_structural_search_complete'] is True
    assert report['first_definition_frontier']['categories'] == ['conditional_select']
    assert report['upstream_structural_definitions']['categories'] == ['fixed_local_or_frame_load', 'literal_definition']
    assert report['opaque_or_boundary_source_seen'] is True and report['explicit_conditional_literal_grade_select_proved'] is False

    reverse[12].append(4)
    rows[4] = row('bl', ('imm', 0x2220))
    report = source_shapes(rows, reverse, 12, '4', 0, upstream_limit=1)
    assert report['first_definition_frontier']['categories'] == ['call_clobber_boundary', 'conditional_select']
    assert report['upstream_structural_search_complete'] is False
    print('Long transparent path, conditional branches, and bounded upstream partial results passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--check-admission', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.check_admission:
        admit_prior()
        print('Exact released value-limit receipt and authored source verified.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
