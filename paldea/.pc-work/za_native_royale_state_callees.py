"""Resolve the exact released StateMgr x0 calls and check their bounded callee prefixes."""

from time import monotonic

STARTED = monotonic()

from argparse import ArgumentParser
from collections import defaultdict
import json
from struct import unpack_from

import za_native_royale_state_writers as prior
from za_native_mega_request_caller_slice import branch_destination


JOB = 'paldea-unified-za-stock-royale-state-writers-short-01'
RECEIPT = '69a271567798bf416f6e0637bcefa3d036aeadafa77dfe8e5e437072fec3392d'
SOURCE = '0ebeb38a0f3732887a66d08bbe05244e99276bac5a1a12a7c5a08c722301ca09'
CALL_COUNT, PREFIX_WORDS, TIME_LIMIT = 18, 24, 0.82
FIELD_OFFSET = prior.SLOT - prior.MANAGER
LOADS = {'ldr', 'ldur', 'ldar'}


def admission():
    prior.pinned(prior.WORK / 'za_native_royale_state_writers.py', 128 << 10, SOURCE)
    folder = prior.PRIVATE / 'runs' / JOB
    status = folder / 'profile.json'
    prior.require(status.stat().st_size <= 16 << 10, 'The released address-use status exceeds its metadata cap')
    released = json.loads(status.read_bytes())
    baseline = json.loads(prior.pinned(folder / 'child.log', 16 << 10, RECEIPT))
    prior.require((released['label'], released['status'], released['exit_code']) == (JOB, 'passed', 0)
                  and released['lease_released'] is True and released['all_children_exited'] is True
                  and baseline['kind'] == 'za_stock_royale_state_cell_bounded_writers'
                  and baseline['stock_main_sha256'] == prior.STOCK_MAIN_SHA and baseline['exact_game_build_id'] == prior.BUILD
                  and baseline['anchor_outcomes'] == {'reviewed': 278}
                  and baseline['owner_scope'] == 'candidate_only_indexed_nonoverlapping_fde'
                  and baseline['state_cell_main_offset'] == hex(prior.SLOT) and baseline['direct_store_count'] == 0
                  and baseline['address_use_count'] == CALL_COUNT and baseline['address_use_details_capped'] is False,
                  'The exact released bounded StateMgr address-use witness changed')
    rows = baseline['address_uses']
    calls = {}
    for row in rows:
        site, lo, hi = (int(row[key], 16) for key in ('site_main_offset', 'fde_entry_main_offset', 'fde_end_exclusive_main_offset'))
        prior.require((row['use'], row['address_role'], row['argument_or_store_lane']) == ('call_argument', 'state_manager_address', 0)
                      and not (site | lo | hi) & 3 and lo <= site < hi and site not in calls,
                      'A retained site lacks its unique StateMgr x0 and caller extent')
        calls[site] = (lo, hi)
    prior.require(len(calls) == CALL_COUNT, 'Expected all 18 exact StateMgr x0 sites')
    return calls


def resolve_call(word, site):
    if word & 0xfc000000 == 0x94000000:
        return branch_destination(site, word)
    prior.require(word & 0xfffffc1f == 0xd63f0000, 'A released StateMgr x0 use is neither original BL nor BLR')
    return None


def state_accesses(rows):
    offsets = {'x0': 0}
    x1_incoming = True
    reads, stores = [], []
    plain_steps = []
    plain_return = False
    for row in rows:
        site, op, args = (row[key] for key in ('address', 'operation', 'operands'))
        if op in prior.TERMINATORS or op.startswith(('b.', 'bc.', 'bra', 'bla', 'ret')):
            plain_return = op == 'ret' and tuple(args) in ((), (('reg', 'lr'),), (('reg', 'x30'),))
            break
        plain = not row['writeback'] and not any(any(part) for part in row['transforms'])
        memory = args[-1] if args and args[-1][0] == 'mem' else None
        registers = [arg[1] for arg in args[:-1] if arg[0] == 'reg'] if memory else []
        exact_words = plain and memory and not memory[2] and memory[1] in offsets
        exact_words = exact_words and len(registers) == len(args) - 1 and all(reg.startswith('x') or reg in ('fp', 'lr') for reg in registers)
        if exact_words:
            position = offsets[memory[1]] + memory[3]
            if op in LOADS and len(registers) == 1 and position == FIELD_OFFSET:
                reads.append((site, registers[0]))
            elif prior.INTEGER_STORES.get(op) == len(registers):
                for lane, register in enumerate(registers):
                    if position + 8 * lane == FIELD_OFFSET:
                        source = 'zero' if register == 'xzr' else 'incoming_x1' if register == 'x1' and x1_incoming else 'other_x_register'
                        stores.append({'site_main_offset': hex(site), 'store_lane': lane, 'source_shape': source})

        value = None
        if plain and op in ('add', 'sub') and len(args) == 3 and args[0][0] == args[1][0] == 'reg' and args[2][0] == 'imm':
            if args[1][1] in offsets:
                value = offsets[args[1][1]] + (args[2][1] if op == 'add' else -args[2][1])
        elif plain and op == 'mov' and len(args) == 2 and args[0][0] == args[1][0] == 'reg':
            value = offsets.get(args[1][1])
        for changed in row['written']:
            offsets.pop(f'x{changed}' if changed.isdecimal() else changed, None)
        if '1' in row['written']:
            x1_incoming = False
        if value is not None and args[0][1].startswith('x') and args[0][1] != 'xzr':
            offsets[args[0][1]] = value
        if op not in ('bti', 'nop'):
            plain_steps.append(site)
        if not offsets and not (reads == [(site, 'x0')] and plain_steps == [site]):
            break
    direct_getter = plain_return and len(reads) == 1 and reads[0][1] == 'x0' and plain_steps == [reads[0][0]]
    if stores:
        role = 'state_cell_store_prefix'
    elif direct_getter:
        role = 'direct_state_cell_getter'
    elif reads:
        role = 'state_cell_read_prefix'
    else:
        role = 'no_exact_access_in_prefix'
    return {'role': role, 'state_cell_read_sites': [hex(site) for site, _ in reads], 'state_cell_stores': stores}


def classify(native, calls, tools, deadline):
    _, _, read_encoded, decoder, arm, project = tools
    text_low, text_size = native.text
    text_high = text_low + text_size
    by_target, indirect = defaultdict(list), []
    for site, caller in calls.items():
        prior.require(monotonic() < deadline and text_low <= caller[0] <= site < caller[1] <= text_high
                      and prior.extent(native.image, native.eh_start, native.eh_end, site, read_encoded) == caller,
                      'A retained callsite or its exact unwind owner changed')
        target = resolve_call(unpack_from('<I', native.image, site)[0], site)
        row = {'site_main_offset': hex(site), 'caller_fde_main_offsets': [hex(bound) for bound in caller]}
        if target is None:
            indirect.append(row)
        else:
            by_target[target].append(row)

    groups = []
    for target, sites in sorted(by_target.items()):
        prior.require(monotonic() < deadline, 'The bounded StateMgr callee projection reached its deadline')
        result = {'target_main_relative_offset': hex(target), 'original_direct_call_sites': sites}
        if not text_low <= target < text_high:
            groups.append(result | {'role': 'direct_target_outside_main_text'})
            continue
        try:
            owner = prior.extent(native.image, native.eh_start, native.eh_end, target, read_encoded)
        except ValueError:
            groups.append(result | {'role': 'direct_target_without_checked_fde'})
            continue
        result['callee_fde_main_offsets'] = [hex(bound) for bound in owner]
        if owner[0] != target or owner[1] > text_high:
            groups.append(result | {'role': 'direct_target_without_exact_fde_entry'})
            continue
        end = min(owner[1], target + 4 * PREFIX_WORDS)
        instructions = list(decoder.disasm(native.image[target:end], target))
        if len(instructions) * 4 != end - target:
            groups.append(result | {'role': 'callee_prefix_decode_incomplete'})
            continue
        groups.append(result | state_accesses(project(ins, arm) for ins in instructions))
    return {'original_direct_call_count': sum(len(sites) for sites in by_target.values()),
            'original_indirect_call_count': len(indirect), 'original_indirect_call_sites': indirect,
            'direct_callee_count': len(groups), 'direct_callees': groups}


def probe():
    deadline = STARTED + TIME_LIMIT
    calls = admission()
    tools = prior.short_tools()
    from_exact_bytes, nso, *_ = tools
    prior.require(monotonic() < deadline, 'The one-second StateMgr deadline expired before input')
    path = prior.staged_main_path()
    before = path.stat()
    native = from_exact_bytes(nso, path, prior.pinned(path, 40 << 20, prior.STOCK_MAIN_SHA))
    prior.require(native.build_id == prior.BUILD.rstrip('0'), 'The authenticated exact NSO build changed')
    result = classify(native, calls, tools, deadline)
    after = path.stat()
    prior.require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns) and monotonic() < deadline,
                  'The exact stock main changed or the one-second StateMgr callee deadline expired')
    return {'kind': 'za_stock_royale_state_manager_direct_callees', 'prior_address_use_receipt_sha256': RECEIPT,
            'stock_main_sha256': prior.STOCK_MAIN_SHA, 'state_cell_offset_from_manager': hex(FIELD_OFFSET),
            'max_fallthrough_words_per_direct_callee': PREFIX_WORDS,
            'live_state_store_verified': False, 'trainer_owner_verified': False, **result}


def self_test():
    from struct import pack_into
    from types import SimpleNamespace

    def row(at, op, *args, writes=()):
        return {'address': at, 'operation': op, 'operands': list(args), 'writeback': False,
                'transforms': (), 'written': set(writes)}

    assert resolve_call(0x94000008, 0x100) == 0x120 and resolve_call(0x97fffffc, 0x100) == 0xf0
    assert resolve_call(0xd63f0100, 0x100) is None
    try:
        resolve_call(0xd61f0100, 0x100)
    except ValueError:
        pass
    else:
        raise AssertionError('A non-call branch passed as an exact invocation')
    ret = row(8, 'ret')
    read = row(0, 'ldr', ('reg', 'x0'), ('mem', 'x0', None, FIELD_OFFSET), writes=('0',))
    assert state_accesses([read, ret])['role'] == 'direct_state_cell_getter'
    alias = row(0, 'add', ('reg', 'x8'), ('reg', 'x0'), ('imm', FIELD_OFFSET), writes=('8',))
    store = row(4, 'str', ('reg', 'x1'), ('mem', 'x8', None, 0))
    assert state_accesses([alias, store, ret])['state_cell_stores'] == [
        {'site_main_offset': '0x4', 'store_lane': 0, 'source_shape': 'incoming_x1'}]
    assert state_accesses([alias, row(2, 'mov', ('reg', 'w1'), ('imm', 0), writes=('1',)), store, ret])[
        'state_cell_stores'][0]['source_shape'] == 'other_x_register'
    assert state_accesses([alias, row(2, 'bl'), store, ret])['role'] == 'no_exact_access_in_prefix'
    assert state_accesses([alias, row(2, 'mov', ('reg', 'w8'), ('imm', 0), writes=('8',)), store, ret])[
        'role'] == 'no_exact_access_in_prefix'

    fixture = SimpleNamespace(image=bytearray(0x300), text=(0, 0x200), eh_start=0x200, eh_end=0x22c)
    fixture.image[0x200:0x204] = bytes((1, 3, 3, 3))
    pack_into('<II', fixture.image, 0x204, 0, 4)
    calls = {0x104: (0x100, 0x110), 0x124: (0x120, 0x130), 0x144: (0x140, 0x150)}
    for index, (lo, hi) in enumerate([*calls.values(), (0x180, 0x188)]):
        at = 0x240 + 16 * index
        pack_into('<II', fixture.image, 0x20c + 8 * index, lo, at)
        pack_into('<IIiI', fixture.image, at, 12, 4, lo - at - 8, hi - lo)
    pack_into('<I', fixture.image, 0x104, 0x94000000 | ((0x180 - 0x104) >> 2))
    pack_into('<I', fixture.image, 0x124, 0x94000000 | ((0x180 - 0x124) >> 2))
    pack_into('<I', fixture.image, 0x144, 0xd63f0100)
    pack_into('<II', fixture.image, 0x180, 0xf9000001 | ((FIELD_OFFSET >> 3) << 10), 0xd65f03c0)
    result = classify(fixture, calls, prior.short_tools(), monotonic() + 1)
    assert (result['original_direct_call_count'], result['original_indirect_call_count'], result['direct_callee_count']) == (2, 1, 1)
    group, = result['direct_callees']
    assert group['role'] == 'state_cell_store_prefix' and group['state_cell_stores'] == [
        {'site_main_offset': '0x180', 'store_lane': 0, 'source_shape': 'incoming_x1'}]
    print('Exact original calls, grouped indexed FDEs, direct getter, rooted store and alias/call boundaries passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check-inputs', action='store_true')
    mode.add_argument('--probe', action='store_true')
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(probe()), flush=True)
    elif args.check_inputs:
        print(json.dumps({'prior_address_use_receipt_sha256': RECEIPT, 'exact_callsites': len(admission())}), flush=True)
    else:
        self_test()
