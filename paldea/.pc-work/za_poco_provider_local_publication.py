"""Check local original range initialization on the proved nonzero provider input arm."""

from argparse import ArgumentParser
from functools import cache
import json
from struct import unpack_from

from za_native_hotel_saved_pose_compare import released_report
import za_poco_provider_range_publisher as prior
import za_poco_grid_provider_scope_preflight as authority
import za_poco_grid_suffix_caller_provider as caller
import za_poco_grid_suffix_caller_subtraction as subtraction


KIND = 'za_exact_nonzero_provider_local_publication'
PUBLISHER_SHA = '2ec3726e8206156f3814c8984b94fceea7f0d41163e6faa70d9e5c6126789637'
FLOW = prior.FLOW
LOAD = authority.P_LOAD - authority.BASE
CALL = prior.CALL
ZERO, HANDOFF = caller.MOV, caller.HANDOFF
CLASS = (
    ('stock-field-provider-class-01', '8637d03d4ed0a4f4bfa6519881c2d6696440a0651220057f0ebf7929d88b338f',
     'wild_grid_gate_stock', 716, 161),
    ('poco-grid-provider-class-02', '1481ed06400712ec4f7392ca0ce69d8714b9d37aae97558c4eeca8f8d692e193',
     'poco_spawner_leaf_registry', 66, 48),
)
MEMBER = prior.field.FIELD - 40
PROVIDER = ('provider',)
PROTECTED = ('protected',)
CAP = 32
require = prior.require


def admission():
    report = released_report(prior.JOB, PUBLISHER_SHA)
    require(report['kind'] == prior.KIND and report['exact_direct_b_bl_matches'] == 4
            and report['reviewed_stock_profiled_owners'][0] == {
                'owner_offset': hex(FLOW.PARENT), 'owner_words': 282, 'stock_entries': 727, 'poco_entries': 66,
                'calls': [{'direct_site': hex(CALL), 'status': 'exact_same_receiver_unresolved', 'transfer': 'bl'}]},
            'The earlier exact caller inventory changed')
    identity = []
    for label, pin, field, total, protected in CLASS:
        native = json.loads(prior.pinned(FLOW.QA / label / 'receipt.json', pin, 128 << 10))
        row = native[field]
        cohorts = row['provider_class_observation']
        require(native['exit_code'] == 0 and row['passed'] is True,
                'The admitted class observer was incomplete')
        for key, expected in (('all_admitted_provider_materializations', total), ('exact_protected_field_qualifying_scopes', protected)):
            cohort = cohorts[key]
            require(cohort['stable_live_slot_and_provider'] == cohort['primary_readable_stable'] == expected
                    and cohort['chara_logic_primary_equal'] == 0, 'The exact live provider handle proof changed')
        if total == 66:
            require(row['protected_original_range_observation']['cohorts'] == [
                {'range': 'empty', 'normal_helper_return': 'zero', 'selected_blr': False, 'count': 48}],
                'The admitted Poco range is no longer the exact empty cohort')
        identity.append(tuple(native['profile_identity'][key] for key in ('host_sha256', 'library_sha256')))
    require(identity[0] == identity[1], 'The retained provider runs used different executable sources')
    proof = released_report(authority.SOURCE_JOB, authority.SOURCE_SHA)['original_expression']
    left, right = proof['subtract_order_left_minus_right']
    origin, = left['reaching_definitions']
    require(proof['subtract_offset'] == hex(subtraction.SUB) and proof['original_csel_returns_subtraction_when_z_clear'] is True
            and right == {'kind': 'exact_static_immediate', 'value': 40} and origin['offset'] == hex(LOAD)
            and (origin['base_register'], origin['displacement'], origin['read_width_bytes']) == ('x0', 16, 8),
            'The exact original provider-relative address expression changed')


def prefix(rows, choice):
    by_pc = {row['address']: row for row in rows}
    graph, branches, unsafe = FLOW.control_flow(rows)
    graph |= {CALL: (), ZERO: ()}
    relevant = FLOW.reachable(graph, LOAD) & FLOW.reverse_distances(graph, CALL).keys()
    require({LOAD, subtraction.SUB, subtraction.CMP, caller.CHOICE, HANDOFF, CALL} <= relevant and not relevant & unsafe,
            'The exact nonzero provider arm leaves its admitted original owner')
    projected = {pc: tuple(dst for dst in graph[pc] if dst in relevant) for pc in relevant}
    require(FLOW.direct_load(by_pc[LOAD]) == ('8', ('mem', 'x0', None, 16), 8)
            and by_pc[subtraction.SUB]['operation'] == 'sub' and by_pc[subtraction.SUB]['operands'] == [('reg', 'x9'), ('reg', 'x8'), ('imm', 40)]
            and by_pc[subtraction.CMP]['operation'] == 'cmp' and by_pc[subtraction.CMP]['operands'] == [('reg', 'x8'), ('imm', 0)]
            and caller.csel(choice) == (['xzr', 'x9'], 'eq', 'Z')
            and by_pc[HANDOFF]['operation'] == 'mov' and by_pc[HANDOFF]['operands'] == [('reg', 'x0'), ('reg', 'x21')]
            and by_pc[CALL]['operation'] == 'bl' and by_pc[CALL]['operands'] == [('imm', prior.field.ENTRY)],
            'The native provider materialization or exact helper transfer changed')
    for register, at, expected in (('x8', subtraction.SUB, LOAD), ('x8', subtraction.CMP, LOAD),
                                  ('x9', caller.CHOICE, subtraction.SUB), ('x21', HANDOFF, caller.CHOICE),
                                  ('x0', CALL, HANDOFF)):
        source, = FLOW.last_writers(by_pc, projected | {at: ()}, LOAD, at, register)
        require(source.get('offset') == hex(expected), 'An exact provider alias merged inside the scoped branch')
    return by_pc, projected


def addresses(by_pc, graph, entry, *, materialization=LOAD, adjusted=caller.CHOICE, entry_aliases=None):
    @cache
    def address(pc, reg, depth=5):
        if depth < 0 or not reg.startswith('x') or not FLOW.GPR.fullmatch(reg):
            return None
        candidates = prior.origins.bounded_sources(by_pc, graph, entry, pc, reg, depth=0)
        if entry_aliases and candidates == [{'kind': 'source_precedes_conditioned_scope', 'incoming_register': reg}]:
            return entry_aliases.get(reg)
        if len(candidates) != 1 or 'offset' not in candidates[0]:
            return None
        source, = candidates
        site = int(source['offset'], 16)
        if (site, reg) == (materialization, 'x8'):
            return PROVIDER, 0
        if (site, reg) == (adjusted, 'x21'):
            return PROVIDER, -40
        row = by_pc[site]
        op, args = row['operation'], row['operands']
        if row['writeback'] or any(map(any, row['transforms'])):
            return None
        if source['kind'] == 'fixed_displacement_load' and source['read_width_bytes'] == 8:
            parent = address(site, source['base_register'] or '', depth - 1)
            if parent and prior.relative(parent, source['displacement']) == (PROVIDER, MEMBER):
                return (*PROTECTED, site), 0
        if (op in ('mov', 'add', 'sub') and len(args) == (2 if op == 'mov' else 3) and args[0] == ('reg', reg)
                and args[1][0] == 'reg' and (op == 'mov' or args[2][0] == 'imm')):
            parent = address(site, args[1][1], depth - 1)
            if parent:
                return prior.relative(parent, 0 if op == 'mov' else args[2][1] * (-1 if op == 'sub' else 1))
        return None
    return address


def review(by_pc, graph, entry, *, materialization=LOAD, adjusted=caller.CHOICE):
    address = addresses(by_pc, graph, entry, materialization=materialization, adjusted=adjusted)
    publications, calls, other_calls, unknown = [], [], 0, 0
    for site in sorted(graph):
        row = by_pc[site]
        op = row['operation']
        if op in ('bl', 'blr') and site != CALL:
            seen = [address(site, f'x{i}') for i in range(8)]
            owner_args = [i for i, resolved in enumerate(seen) if resolved and
                          (resolved[0] == PROVIDER and resolved[1] in (-40, 0, MEMBER, 288) or resolved[0][:1] == PROTECTED)]
            if owner_args and op == 'bl':
                calls.append({'site': hex(site), 'target': hex(row['operands'][0][1]), 'exact_provider_argument_slots': owner_args})
            else:
                other_calls += 1
        if op.startswith(('st', 'cas', 'swp', 'ldadd', 'ldclr', 'ldset', 'ldeor', 'ldsmin', 'ldsmax', 'ldumin', 'ldumax')):
            parsed = prior.memory_spans(row) if op in prior.STORES and not row['writeback'] and not any(map(any, row['transforms'])) else None
            if not parsed:
                unknown += 1
                continue
            base, lanes, _ = parsed
            if base in ('sp', '29'):
                continue
            resolved = address(site, f'x{base}') if base and base.isdigit() else None
            if not resolved:
                unknown += 1
                continue
            root = resolved[0]
            for _, offset, width in lanes:
                at = resolved[1] + offset
                targets = (MEMBER,) if root == PROVIDER else prior.BOUNDS if root[:1] == PROTECTED else ()
                for target in targets:
                    if at < target + 8 and target < at + width:
                        publications.append({'site': hex(site), 'source_member': 'protected_pointer' if root == PROVIDER else 'protected_bounds',
                                             'target_displacement': target, 'full_qword_store': at == target and width == 8})
    require(max(len(calls), len(publications)) <= CAP, 'Exact provider-local candidates exceed the bounded output scope')
    return {'scoped_original_word_count': len(graph), 'same_provider_possible_local_publications': publications,
            'direct_callees_with_exact_provider_arguments': calls, 'remaining_call_contexts': other_calls,
            'unresolved_nonstack_store_shapes': unknown, 'upstream_writer_or_runtime_execution_established': False}


def probe():
    admission()
    source = prior.staged_main_path()
    before = source.stat()
    require(prior.digest(source) == FLOW.STOCK_MAIN_SHA, 'The exact original reference module changed')
    module, dis, arm, capstone = FLOW.cached_analyzer()
    native = module('main', source, 0, 'c')
    end = FLOW.PARENT + 282 * 4
    require({(lo, hi) for lo, hi in native.eh_frame_ranges() if lo <= CALL < hi} == {(FLOW.PARENT, end)},
            'The single exact field owner extent changed')
    rows = prior.decode(native, dis, arm, capstone, FLOW.PARENT, end)
    by_pc, graph = prefix(rows, unpack_from('<I', native.image, caller.CHOICE)[0])
    result = review(by_pc, graph, LOAD)
    after = source.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The original reference changed')
    return {'kind': KIND, 'prior_direct_inventory_sha256': PUBLISHER_SHA, 'exact_nonzero_materialization': hex(LOAD),
            'exact_helper_call': hex(CALL), 'complete_owner_decode_words': 282, **result,
            'no_raw_module_bytes_or_guest_values_emitted': True}


def self_test():
    def row(site, op, *args, written=()):
        return {'address': site, 'operation': op, 'operands': list(args), 'written': set(written),
                'writeback': False, 'transforms': [(0, 0, 0)] * len(args)}

    rows = {0: row(0, 'ldr', ('reg', 'x8'), ('mem', 'x0', None, 16), written=('8',)),
            4: row(4, 'ldr', ('reg', 'x20'), ('mem', 'x8', None, MEMBER), written=('20',)),
            8: row(8, 'stp', ('reg', 'x1'), ('reg', 'x2'), ('mem', 'x20', None, 24)),
            12: row(12, 'str', ('reg', 'x1'), ('mem', 'x8', None, MEMBER)),
            16: row(16, 'ret')}
    graph = {0: (4,), 4: (8,), 8: (12,), 12: (16,), 16: ()}
    found = review(rows, graph, 0, materialization=0)['same_provider_possible_local_publications']
    assert [(item['source_member'], item['target_displacement']) for item in found] == [
        ('protected_bounds', 24), ('protected_bounds', 32), ('protected_pointer', MEMBER)]
    rows[4]['operands'][-1] = ('mem', 'x8', None, MEMBER + 8)
    assert len(review(rows, graph, 0, materialization=0)['same_provider_possible_local_publications']) == 1
    print('Synthetic exact provider, paired qword bounds and nonalias refusal passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), sort_keys=True), flush=True)
