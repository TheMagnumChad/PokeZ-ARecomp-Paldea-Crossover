"""Classify only the alternate native entry retained by the exact Poco dispatch capture."""

from argparse import ArgumentParser
from hashlib import sha256
import json

from build_za_hotel_host_clock import digest, require
from verify_violet_academy_walk_runtime import completed_run
from verify_za_wild_spawn_handoff import BASE, STOCK_MAIN_SHA, cached_analyzer
from za_hotel_2f_sdk_request_symbols import enclosing_symbols
from za_hotel_selected_job_value_flow import direct_load, loaded_consumer, projection_word
from za_native_archive_audit import staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_scene_delivery import QA
from za_native_station_profile_diff import (
    FINISH, MAX_LOG_BYTES, MAX_PROFILE_BYTES, bounded_bytes, load_control, parse_profile, profile_identity,
)
from za_poco_alternate_dispatch import (
    ALTERNATE, ALTERNATE_CAPTURE_RETURN, FIELD_IMAGE, FLAG, SEED, SPLIT_HOOK, TARGET_ROW, TARGETS_CONTROL,
    TARGETS_RUN, WINDOW, build_receipt, check_control, observation, static_admission, target_observation,
)
from za_poco_spawner_owner_profile import observed as profile_observed
from za_wild_dominant_caller_receiver import origins, reg_name
from za_wild_pass_owner_registration import CONDITIONAL, control_flow, reachable


RECEIPT_SHA = 'dbc41c24912f977e0b71f75ed155fb105e5a2ffb78c74a071d83b9ee8efb1f07'
BUILD_SHA = '7ee90f09d3ec1a0caddaba7fb00768cc76c7aee1d362a22f1e580be3ca0b0612'
LOG_SHA = 'ae7832611865364426b48ae579daa5a3c845a781a42e6da26fa86411dfbae191'
PROFILE_SHA = '7a34569ea30d52f98d862b577ac3bdbde45d90dc5acebf24a260064710170468'
TARGET_ROWS_SHA = 'fc3e842212c6d174606f7314de23f6d8e910273d4480cdd7d1243db1b6faeab2'
MAX_WORDS = 16
OWNER_CAP_WORDS = 64
TRANSFER_ORDINAL = 14
ROLE_JOB = 'paldea-unified-za-poco-alternate-target-role-01'
ROLE_SHA = '32adff7bb1afb9073353eca27ff86a99c340c8cef67324993b9205728216f480'


def pinned(path, size, expected):
    data = bounded_bytes(path, size)
    require(sha256(data).hexdigest() == expected, 'The sealed private Poco capture changed')
    return data


def exact_target(log, prior):
    aggregate = observation(log)
    details = target_observation(log, aggregate)
    require(all(prior.get(key) == value for key, value in (aggregate | details).items())
            and (details['private_distinct_target_count'], details['private_target_rows_sha256']) == (1, TARGET_ROWS_SHA)
            and details['target_details_complete'] is True and aggregate['observer_complete'] is True
            and details['before_boundary'] == {'desired': 0, 'other_main': 36, 'outside': 0}
            and details['at_or_after_boundary'] == {'desired': 0, 'other_main': 0, 'outside': 0},
            'The sealed one-target pre-field cohort changed')
    row, = (match for line in log.splitlines() if (match := TARGET_ROW.fullmatch(line)))
    address = int(row[1], 16)
    require(address != ALTERNATE and tuple(map(int, row.groups()[1:])) == (36, 0),
            'The private target no longer identifies one alternate code entry')
    return address


def admission():
    control, control_sha = load_control(TARGETS_CONTROL)
    check_control(control)
    run = QA / TARGETS_RUN
    completed_run(run, f'paldea-unified-za-{TARGETS_RUN}', control['capture_frames'])
    native = json.loads(pinned(run / 'receipt.json', 64 << 10, RECEIPT_SHA))
    build, build_sha = build_receipt(targets=True)
    prior = native[FLAG]
    require(build_sha == BUILD_SHA and prior['observer_build_receipt_sha256'] == BUILD_SHA
            and prior['exact_return_site'] == hex(ALTERNATE_CAPTURE_RETURN)
            and (prior['field_image_submission'], prior['present_hook_split']) == (FIELD_IMAGE, SPLIT_HOOK)
            and prior['guest_memory_reads_or_writes'] is False and prior['passed'] is True
            and profile_identity(native, control, control_sha, WINDOW) ==
            (SEED, build['host_sha256'], build['expected_unchanged_library_sha256']),
            'The sealed Poco observer identity or field-window boundary changed')
    static_admission()
    log = pinned(run / 'game.log', MAX_LOG_BYTES, LOG_SHA).decode('utf-8', errors='replace')
    address = exact_target(log, prior)
    histogram = run / 'fnprof.txt'
    raw = pinned(histogram, MAX_PROFILE_BYTES, PROFILE_SHA)
    profile_observed(log, histogram, raw)
    finish, = FINISH.finditer(log)
    counts = parse_profile(raw, int(finish[1]))
    require(counts.get(BASE + address, 0) == 36 and BASE + ALTERNATE not in counts,
            'The exact native entry-count corroboration changed')
    return address


def symbol_for(symbols, text, address):
    result = enclosing_symbols(symbols, text, {'entry': address})['entry']
    result.pop('entry_module_offset', None)
    return result


def receiver_facts(rows, entries):
    first = rows[0]
    op, operands = first['operation'], first['operands']
    if op == 'ret' and operands in ([], [('reg', 'lr')], [('reg', 'x30')]):
        return {'role': 'immediate_return', 'instruction_ordinal': 1}
    if op == 'b' and len(operands) == 1 and operands[0][0] == 'imm' and operands[0][1] in entries:
        return {'role': 'direct_tail_to_exact_original_entry_with_unchanged_incoming_slot_0', 'instruction_ordinal': 1}
    flow = loaded_consumer(rows, '0', 0)
    result = {key: value for key, value in flow.items() if key in ('first_consumer', 'instruction_ordinal', 'abi_lanes')}
    if result['first_consumer'] == 'next_memory_base':
        load = direct_load(rows[result['instruction_ordinal'] - 1])
        if load and not load[1][2]:
            result.update(fixed_receiver_load_byte_offset=load[1][3], fixed_receiver_load_byte_width=load[2])
    return result


def transfer_class(row, start, end, entries):
    op, operands = row['operation'], row['operands']
    conditional = op in CONDITIONAL or op.startswith(('b.', 'bc.'))
    if (conditional or op in ('b', 'bl')) and operands and operands[-1][0] == 'imm':
        target = operands[-1][1]
        if op == 'bl':
            return 'direct_call_to_original_entry' if target in entries else 'direct_call_with_unnamed_target'
        if start <= target < end and target % 4 == 0:
            return 'local_conditional_branch' if conditional else 'local_unconditional_branch'
        if conditional:
            return 'conditional_branch_leaving_original_owner'
        return 'direct_tail_to_original_entry' if target in entries else 'direct_branch_leaving_original_owner'
    return {'blr': 'indirect_call', 'br': 'indirect_branch', 'ret': 'return', 'svc': 'supervisor_transfer'}.get(op, 'unproved_transfer_class')


def fixed_access(row):
    if load := direct_load(row):
        _, (_, base, index, _), width = load
        return ('read', reg_name(('reg', base)), width) if not index else None
    op, operands = row['operation'], row['operands']
    stores = {'str': None, 'stur': None, 'strb': 1, 'sturb': 1, 'strh': 2, 'sturh': 2}
    if op not in stores or row['writeback'] or len(operands) != 2:
        return None
    value, memory = operands
    if value[0] != 'reg' or memory[0] != 'mem' or memory[2] or value[1][0] not in ('w', 'x'):
        return None
    return 'write', reg_name(('reg', memory[1])), stores[op] or (8 if value[1][0] == 'x' else 4)


def transfer_projection(block, entries, extent_end, *, ordinal=TRANSFER_ORDINAL):
    start = block[0]['address']
    graph, _, unsupported = control_flow(block)
    visits = reachable(graph, start)
    exact = block[ordinal - 1]
    require(exact['address'] in visits, 'The exact original transfer is outside supported local flow')
    rows = {row['address']: row for row in block}
    reverse = {at: [] for at in visits}
    for at in visits:
        for target in graph[at]:
            reverse[target].append(at)
    access_counts = {}
    for at in sorted(visits):
        access = fixed_access(rows[at])
        if access is None:
            continue
        role, base, width = access
        if base is not None and origins(rows, reverse, start, at, base, trace_fixed_base=False) == {('incoming_slot_0', None, ())}:
            key = f'{role}_{width}_bytes'
            access_counts[key] = access_counts.get(key, 0) + 1
    has_all_bytes = block[-1]['address'] + 4 == extent_end
    return {'first_transfer_class': transfer_class(exact, start, extent_end, entries), 'first_transfer_ordinal': ordinal,
            'decoded_owner_words': len(block), 'within_one_original_unwind_extent': True,
            'full_extent_within_decode_cap': has_all_bytes, 'reachable_unsupported_transfers_or_bounds': len(unsupported & visits),
            'fixed_scalar_receiver_access_counts_by_role_and_width_on_supported_paths': access_counts,
            'stack_reload_or_opaque_call_receiver_identity_proved': False}


def probe(*, trace_transfer=False):
    prior = released_report(ROLE_JOB, ROLE_SHA) if trace_transfer else None
    address = admission()
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The exact original Z-A 2.0.2 module changed')
    module, decoder, arm, capstone = cached_analyzer()
    native = module('main', path, 0, 'c')
    require(native.lo <= address and address + 4 <= native.hi and address % 4 == 0
            and len(native.nso.syms) <= 200_000, 'The exact target or bounded original symbol inventory changed')
    extents, entries = native.eh_frame_ranges(), set(native.seeds())
    require(0 < len(extents) <= 350_000 and 0 < len(entries) <= 600_000,
            'The cached original entry metadata exceeded its scope')
    enclosing = {(lo, hi) for lo, hi in extents if native.lo <= lo <= address < hi <= native.hi}
    symbol = symbol_for(native.nso.syms, native.nso.text, address)
    exact_unwind = len(enclosing) == 1 and next(iter(enclosing))[0] == address
    exact_symbol = symbol.get('site_offset_from_entry') == 0
    receiver, used = {'role': 'original_entry_extent_unproved'}, 0
    if address in entries and (exact_unwind or (not enclosing and exact_symbol)):
        end = next(iter(enclosing))[1] if exact_unwind else address + symbol['function_bytes']
        end = min(end, address + MAX_WORDS * 4)
        require(address < end <= native.hi and end % 4 == 0, 'The exact original entry window changed')
        rows = [projection_word(ins, arm) for ins in decoder.disasm(native.image[address:end], address)]
        require(len(rows) == (end - address) // 4 and all(row['address'] == address + ordinal * 4
                                                       for ordinal, row in enumerate(rows)),
                'The exact original prefix did not fully decode')
        receiver, used = receiver_facts(rows, entries), len(rows)
    report = {'kind': 'za_poco_observed_alternate_target_role', 'native_receipt_sha256': RECEIPT_SHA,
              'private_target_rows_sha256': TARGET_ROWS_SHA, 'reconciled_dispatched_target_entries_any_caller': 36,
              'after_field_dispatch_count': 0, 'exact_original_entry_seed': address in entries,
              'enclosing_unwind_extent_count': len(enclosing), 'exact_unwind_entry': exact_unwind,
              'original_enclosing_symbol': symbol, 'prefix_words_decoded': used,
              'incoming_slot_0_receiver_projection': receiver,
              'private_target_value_or_instruction_bytes_emitted': False, 'native_field_registration_verified': False}
    if trace_transfer:
        require(report == prior and exact_unwind and receiver == {
            'first_consumer': 'unsupported_control_transfer', 'instruction_ordinal': TRANSFER_ORDINAL,
        }, 'The exact previous receiver-transfer proof changed')
        _, extent_end = next(iter(enclosing))
        bounded_end = min(extent_end, address + OWNER_CAP_WORDS * 4)
        transfer_groups = {capstone.CS_GRP_JUMP, capstone.CS_GRP_CALL, capstone.CS_GRP_RET,
                           capstone.CS_GRP_INT, capstone.CS_GRP_IRET, capstone.CS_GRP_BRANCH_RELATIVE}
        owned = [projection_word(ins, arm) | {'transfer': not transfer_groups.isdisjoint(ins.groups)}
                 for ins in decoder.disasm(native.image[address:bounded_end], address)]
        require(bounded_end % 4 == 0 and len(owned) == (bounded_end - address) // 4
                and len(owned) >= TRANSFER_ORDINAL and all(row['address'] == address + i * 4 for i, row in enumerate(owned)),
                'The exact bounded original extent did not fully decode')
        report.update(exact_prior_role_receipt_sha256=ROLE_SHA,
                      owned_transfer_projection=transfer_projection(owned, entries, extent_end))
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The exact original module changed')
    return report


def self_test():
    load = {'address': 4, 'operation': 'ldr', 'operands': [('reg', 'x9'), ('mem', 'x0', None, 16)],
            'writeback': False, 'read': {'0'}, 'written': {'9'}}
    branch = {'address': 4, 'operation': 'b', 'operands': [('imm', 24)], 'read': set(), 'written': set()}
    assert receiver_facts([load], set())['fixed_receiver_load_byte_offset'] == 16
    assert receiver_facts([load], set())['fixed_receiver_load_byte_width'] == 8
    assert receiver_facts([branch], {24})['role'].startswith('direct_tail_to_exact_original_entry')
    assert 'role' not in receiver_facts([branch], set())
    exact = ('receiver', 0x12, 1, 4, 16)
    assert symbol_for([exact], (0, 64), 4)['site_offset_from_entry'] == 0
    assert symbol_for([exact], (0, 64), 8)['site_offset_from_entry'] == 4
    assert 'entry_module_offset' not in symbol_for([exact], (0, 64), 4)
    compare = branch | {'address': 0, 'operation': 'cbz', 'operands': [('reg', 'x2'), ('imm', 12)]}
    returned = branch | {'address': 12, 'operation': 'ret', 'operands': []}
    call = branch | {'address': 8, 'operation': 'bl', 'operands': [('imm', 24)]}
    result = transfer_projection([compare, load, call, returned], {24}, 16, ordinal=1)
    members = 'fixed_scalar_receiver_access_counts_by_role_and_width_on_supported_paths'
    assert result['first_transfer_class'] == 'local_conditional_branch' and result[members] == {'read_8_bytes': 1}
    overwritten = load | {'address': 0, 'operation': 'mov', 'operands': [('reg', 'x0'), ('reg', 'x2')], 'written': {'0'}}
    assert not transfer_projection([overwritten, load, call, returned], {24}, 16, ordinal=3)[members]
    assert transfer_class(call, 0, 16, {24}) == 'direct_call_to_original_entry'
    assert transfer_class(branch, 0, 16, {24}) == 'direct_tail_to_original_entry'
    print('Scoped symbols, receiver provenance, local branches, direct calls and tails passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--transfer', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps(probe(trace_transfer=args.transfer), allow_nan=False), flush=True)
