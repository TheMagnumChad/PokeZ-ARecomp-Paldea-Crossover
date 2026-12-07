"""Follow supported conditional syntax in the exact selected 16-word Lua body."""

from collections import Counter
from graphlib import CycleError, TopologicalSorter

from za_native_hotel_blua_marker_uses import (EQK, JMP, LFALSESKIP, TAILCALL, TEST, checked_flow, decode)
from za_native_hotel_blua_wide_key_child import ARG, TESTSET, boundary_role, register_step, sealed_child_probe
from za_native_instance_owner_inventory import pinned
from za_native_trace_packs import PRIVATE


PRIOR_SHA = '6ed7209fb048505ab1b99465c25caaf3341889671d47890e809bd380f369452f'
EQI = 61
MAX_STATES = 128


def path_roles(words, constant_count, strings, root_slots, nup, stack, *, keep_delegate=None):
    flow = checked_flow(words)
    if flow is None:
        return {'status': 'unsupported_body_flow', 'path_states_checked': 0}
    _, reachable, edges = flow
    topology = TopologicalSorter()
    for pc in reachable:
        topology.add(pc)
        for target in edges[pc]:
            topology.add(target, pc)
    try:
        topology.prepare()
    except CycleError:
        return {'status': 'cyclic_body_flow_refused', 'path_states_checked': 0}

    states = [(0, {0: ARG})]
    resolved, unresolved, sites = Counter(), Counter(), set()
    checked = conditions = 0
    while states and checked < MAX_STATES:
        pc, registers = states.pop()
        checked += 1
        operands = decode(words[pc])
        op, a, k, b, c, _ = operands
        roles = {}
        step_roles = Counter()
        follow = False
        if op == JMP:
            follow = True
        elif op == LFALSESKIP and a < stack:
            registers.pop(a, None)
            follow = True
        elif register_step(registers, step_roles, operands, constant_count, strings, root_slots, nup, stack):
            follow = True
            roles = step_roles
        else:
            boundary, _, roles = boundary_role(registers, step_roles, pc, op, a, b, c, k, stack,
                                               constant_count, strings, nup)
            if keep_delegate is not None and 'argument_forwarded_to_rooted_fixed_call' in roles:
                positions = tuple(position for position in range(1, b) if registers.get(a + position) == ARG)
                keep_delegate((pc, registers[a][1:], b - 1, positions))
            if boundary == 'conditional_boundary' and op in (TEST, EQK, EQI):
                follow = True
                conditions += 1
            elif boundary == 'conditional_boundary' and op == TESTSET and a < stack:
                # TESTSET copies the source only on the edge that executes the paired JMP.
                jump, skip = edges[pc]
                jumping = registers.copy()
                jumping[a] = registers.get(b)
                states.extend(((jump, jumping), (skip, registers)))
                conditions += 1
            elif boundary == 'return_boundary' or (op == TAILCALL and boundary == 'fixed_call_boundary'):
                resolved[boundary] += 1
            else:
                unresolved[boundary] += 1
        sites.update((pc, role) for role in roles)
        if follow:
            states.extend((target, registers.copy()) for target in edges[pc])
    return {'status': 'bounded_structural_paths_checked' if not states else 'path_state_bound_reached',
            'path_states_checked': checked, 'conditional_states_followed': conditions,
            'unexplored_frontier_states': len(states),
            'resolved_path_end_category_counts': dict(resolved), 'unresolved_path_end_category_counts': dict(unresolved),
            'proved_argument_role_site_counts': dict(sorted(Counter(role for _, role in sites).items()))}


def sealed_cfg_probe(*, delegate_report=None):
    prior = pinned(PRIVATE / 'runs/paldea-unified-za-supplied-hotel-blua-companion-wide-key-child-01/child.log', PRIOR_SHA)

    def inspect(report, words, constant_count, strings, root_slots, nup, stack, data):
        if (report != prior or len(words) != 16 or constant_count != 4 or nup != 1 or root_slots != {0}
                or report['declared_fixed_parameter_count'] != 6 or report['status'] != 'conditional_boundary'
                or report['entry_prefix_words_checked'] != 1):
            raise ValueError('The exact previously selected closure and entry boundary changed')
        if delegate_report is None:
            return path_roles(words, constant_count, strings, root_slots, nup, stack)
        delegates = []
        result = path_roles(words, constant_count, strings, root_slots, nup, stack, keep_delegate=delegates.append)
        return delegate_report(result, data, strings, delegates)

    return sealed_child_probe(follow_flow=inspect)
