"""Attribute the single sealed collision-component reference through declared code extents."""

from argparse import ArgumentParser
import json
from time import monotonic

from build_za_hotel_host_clock import digest, require
from verify_violet_academy_plus_consumer import cached_analyzer
from za_hotel_selected_job_value_flow import projection_word
from za_native_archive_audit import staged_main_path
from za_native_collision_sdk_scan import check_time
from za_native_hotel_saved_pose_compare import released_report
from za_native_mega_eligibility_consumer import first_use
from za_poco_collision_component_anchor import CONTACT_SHA, ROLE, STOCK_MAIN_SHA, TYPE_REPORT_SHA, inspect
from za_wild_pass_owner_registration import control_flow, reachable


ANCHOR_JOB = 'paldea-za-poco-collision-component-anchor-01'
ANCHOR_SHA = '359bc87d88f82447efd0a8c7460b1547b23394ddc20cf8243afea3fa901d2867'
MAX_EXTENT = 64 << 10


def enclosing_extents(lo, hi, first, last, unwind, symbols):
    def covers(start, end):
        return lo <= start <= first <= last < end <= hi and start % 4 == end % 4 == 0

    declared = {(start, end) for start, end in unwind if covers(start, end)}
    named = {(start, start + width) for name, info, section, start, width in symbols
             if name and section and info & 15 == 2 and covers(start, start + width)}
    return declared, named


def reference_flow(block, start, first, last, *, marker_address_register=None):
    graph, _, unsupported = control_flow(block)
    visits = reachable(graph, start)
    reverse = {at: set() for at in visits}
    for at in visits:
        for following in graph[at]:
            reverse[following].add(at)
    if last not in visits or (first != last and reverse[last] != {first}):
        return {'status': 'complete_reference_not_reached_by_supported_entry_flow'}
    if unsupported & visits:
        return {'status': 'entry_reaches_reference_with_unresolved_transfers'}
    result = {'status': 'complete_reference_reached_by_supported_entry_flow'}
    if marker_address_register is not None:
        result['first_marker_address_use'] = first_use(
            {row['address']: row for row in block}, reverse, last, str(marker_address_register))
    return result


def project(native, dis, arm, capstone, row, deadline):
    first = int(row['reference_offset'], 16)
    last = int(row['last_reference_instruction'], 16)
    require(last - first in (0, 4) and 0 <= row['destination_register_index'] < 31,
            'The exact reference no longer has a bounded address materialization')
    unwind, symbols = native.eh_frame_ranges(), native.nso.syms
    require(0 < len(unwind) <= 350_000 and len(symbols) <= 200_000, 'Original boundary metadata exceeded its scope')
    declared, named = enclosing_extents(native.lo, native.hi, first, last, unwind, symbols)
    result = {'reference_offset': hex(first), 'reference_kind': row['reference_kind'],
              'containing_original_fde_count': len(declared), 'containing_sized_function_range_count': len(named)}
    candidates = declared | named
    if len(candidates) != 1:
        return dict(result, status='no_declared_containing_extent' if not candidates else 'ambiguous_declared_extents')
    (start, end), = candidates
    result.update(declared_entry=hex(start), declared_extent_bytes=end - start)
    if end - start > MAX_EXTENT:
        return dict(result, status='declared_extent_over_decode_bound')
    transfers = {capstone.CS_GRP_JUMP, capstone.CS_GRP_CALL, capstone.CS_GRP_RET,
                 capstone.CS_GRP_INT, capstone.CS_GRP_IRET, capstone.CS_GRP_BRANCH_RELATIVE}
    block = []
    for i, ins in enumerate(dis.disasm(native.image[start:end], start)):
        if i % 256 == 0:
            check_time(deadline)
        if ins.address != start + i * 4 or ins.size != 4:
            return dict(result, status='declared_extent_not_fully_decoded')
        block.append(projection_word(ins, arm) | {'transfer': not transfers.isdisjoint(ins.groups)})
    if len(block) * 4 != end - start:
        return dict(result, status='declared_extent_not_fully_decoded')
    marker_register = row['destination_register_index'] if row['reference_kind'] in ('adr', 'adrp_add') else None
    return result | reference_flow(block, start, first, last, marker_address_register=marker_register)


def probe():
    prior = released_report(ANCHOR_JOB, ANCHOR_SHA)
    require(prior['kind'] == 'za_poco_collision_component_native_anchor'
            and prior['stock_main_sha256'] == STOCK_MAIN_SHA
            and prior['stock_component_type_report_sha256'] == TYPE_REPORT_SHA
            and prior['model_wire_report_sha256'] == CONTACT_SHA
            and prior['status'] == 'incomplete_bounded_reference_attribution' and prior['bounded_native_owner'] is None
            and prior['exact_code_reference_counts'] == {ROLE + '_literal': 1}
            and (prior['exact_marker_occurrences'], prior['initialized_marker_pointer_count'],
                 prior['reviewed_code_reference_count']) == (1, 0, 1),
            'The exact single collision-component reference receipt changed')
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The staged original Z-A main digest changed')
    module, dis, arm, capstone = cached_analyzer()
    from analyze import eh_frame_functions
    from nso import R_AARCH64_RELATIVE
    from version_map import pc_relative

    deadline = monotonic() + 20
    native = module('main', path, 0, 'c')
    observed = inspect(native.nso, R_AARCH64_RELATIVE, eh_frame_functions, pc_relative, dis, deadline,
                       observe_reference=lambda row: project(native, dis, arm, capstone, row, deadline))
    detail = observed.pop('declared_reference_scope')
    require(all(prior[key] == result for key, result in observed.items()), 'The exact prior static xref result did not reproduce')
    check_time(deadline)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The staged original Z-A main changed')
    return {'kind': 'za_poco_collision_component_declared_owner', 'anchor_report_sha256': ANCHOR_SHA,
            **detail, 'runtime_collision_factory_or_registration_verified': False, 'game_payload_emitted': False}


def self_test():
    assert enclosing_extents(0, 0x100, 0x18, 0x1C, [(0x10, 0x1C), (0x20, 0x30)], []) == (set(), set())
    symbols = [('fixture', 0x12, 1, 0x10, 0x10)]
    assert enclosing_extents(0, 0x100, 0x18, 0x1C, [(0x10, 0x20)], symbols) == (
        {(0x10, 0x20)}, {(0x10, 0x20)})

    def row(at, op, *operands):
        return dict(address=at, operation=op, operands=list(operands), read=set(), written=set())

    block = [row(0x10, 'b', ('imm', 0x18)), row(0x14, 'ret'), row(0x18, 'adr'), row(0x1C, 'ret')]
    assert reference_flow(block, 0x10, 0x18, 0x18) == {'status': 'complete_reference_reached_by_supported_entry_flow'}
    assert 'first_marker_address_use' in reference_flow(block, 0x10, 0x18, 0x18, marker_address_register=0)
    assert reference_flow(block, 0x14, 0x18, 0x18)['status'] == 'complete_reference_not_reached_by_supported_entry_flow'
    assert reference_flow(block, 0x10, 0x14, 0x18)['status'] == 'complete_reference_not_reached_by_supported_entry_flow'
    print('Declared-range boundaries and exact reaching-edge controls passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
