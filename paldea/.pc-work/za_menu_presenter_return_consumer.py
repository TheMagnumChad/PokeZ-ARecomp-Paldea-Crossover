"""Project the first use of the observed native menu-opening result."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import za_menu_presenter_return as live
from build_za_hotel_host_clock import digest, require
from verify_violet_academy_plus_consumer import cached_analyzer, instructions
from verify_violet_academy_plus_holder import NONVOLATILE, OWNER_LIMIT, entry_to_store, register_name, update
from za_hotel_2f_producer_links import STOCK_MAIN_SHA
from za_menu_presenter_edge import CALLEE, EXPECTED_LR, SOURCE
from za_native_archive_audit import BASE, staged_main_path
from za_native_hotel_saved_pose_compare import released_report
from za_native_station_profile_diff import MAX_LOG_BYTES, bounded_bytes


JOB = 'paldea-unified-za-menu-return-driver-confirm-01'
RUN_SHA = 'e66e67b0fd1b716fad6edaf912fb8cddd35424457cbf29429699d0a88cf2b3f9'
NATIVE_SHA = '9137b677945fa41f9e25897ea9f31914a7e214346e8615b2681bb0cd8d651dd7'
BUILD_SHA = '1cc3ba77693c3202de65e95c7372cd5f30274f264b95d426b5fdabb1db4e9062'
RETURN, OWNER, TARGET = EXPECTED_LR - BASE, SOURCE - BASE, CALLEE - BASE
POST_WORDS = 16
EXACT = {'entry_frame': 3664, 'return_frame': 3664, 'return_state_proved': True,
         'returned_before_confirm_frame': True, 'x0_result_class': 'guest_address', 'capsule_16_bytes_changed': False}


def admission():
    record = released_report(JOB, RUN_SHA)
    control, reference_sha, _ = live.reference('driver-confirm')
    run = live.QA / live.label_for('driver-confirm')
    native = bounded_bytes(run / 'receipt.json', 64 << 10)
    build = bounded_bytes(live.OUT / 'receipt.json', 16 << 10)
    log = bounded_bytes(run / 'game.log', MAX_LOG_BYTES).decode('utf-8', errors='replace')
    require(record['kind'] == live.MODE and record['case'] == 'driver-confirm'
            and record['replay_receipt_sha256'] == sha256(native).hexdigest() == NATIVE_SHA
            and record['build_receipt_sha256'] == sha256(build).hexdigest() == BUILD_SHA
            and record['reference_receipt_sha256'] == reference_sha
            and record['entries'] == live.observations(log, 'driver-confirm', control['stop_frame'])['entries'] == [EXACT]
            and record['receipt_carries_native_selection_binding'] is False,
            'The exact before-confirm native result did not reproduce')


def owner_kind(base, origins):
    if base == 'sp':
        return {'destination_base': 'current_stack_pointer'}
    origin = origins.get(base)
    if origin is None:
        return {'destination_base': 'unresolved_incoming_register'}
    if origin.entry == 'sp':
        return {'destination_base': 'caller_stack_derived', 'base_displacement_from_entry_sp': origin.offset}
    return {'destination_base': 'entry_argument_pointer' if origin.loaded_at is None else 'pointer_loaded_from_entry_argument',
            'entry_argument_ordinal': int(origin.entry[1:]), 'pointer_field_displacement': origin.field,
            'base_adjustment': origin.offset}


def continuation(words, entry, arm, cs, origins=None):
    """Keep full-width aliases and follow only the known non-null local branch."""
    current = entry
    ops = {op.address: op for op in words}
    aliases, origins, checks = {'x0': 0}, (origins or {}).copy(), []

    def report(kind, **metadata):
        return {'effect': kind, 'words_after_return': (current - entry) // 4, 'observed_non_null_checks': checks} | metadata

    for _ in range(POST_WORDS):
        ins = ops.get(current)
        if ins is None:
            break
        args = ins.operands
        names = [register_name(ins, arg.reg) if arg.type == arm.ARM64_OP_REG else None for arg in args]
        reads, writes = (set(register_name(ins, reg) for reg in regs) for regs in ins.regs_access())
        if (ins.mnemonic in ('cbz', 'cbnz') and len(args) == 2 and names[0] in aliases
                and aliases[names[0]] == 0 and ins.reg_name(args[0].reg).startswith('x') and args[1].type == arm.ARM64_OP_IMM):
            target = args[1].imm if ins.mnemonic == 'cbnz' else current + 4
            checks.append({'word': (current - entry) // 4, 'followed_non_null_successor': True})
            if target not in ops or target <= current:
                return report('known_non_null_successor_outside_bound')
            current = target
            continue
        if ins.group(cs.CS_GRP_CALL):
            forwarded = [index for index in range(8) if f'x{index}' in aliases]
            return report('call_with_returned_value_live_in_argument' if forwarded else 'call_before_proved_use',
                          call_shape='direct' if ins.mnemonic == 'bl' else 'indirect', argument_ordinals_live=forwarded,
                          returned_value_is_indirect_target=bool(reads & aliases.keys()))
        if ins.group(cs.CS_GRP_RET):
            return report('returned_in_x0' if aliases.get('x0') == 0 else 'return_before_proved_use')
        if any(ins.group(kind) for kind in (cs.CS_GRP_JUMP, cs.CS_GRP_INT)):
            return report('unclassified_control_transfer')

        memory = next((arg.mem for arg in args if arg.type == arm.ARM64_OP_MEM), None)
        if memory is not None:
            base = register_name(ins, memory.base)
            index = register_name(ins, memory.index)
            if base in aliases or index in aliases:
                return report('returned_value_used_for_memory_address', as_base=base in aliases, as_index=index in aliases,
                              fixed_field_displacement=aliases[base] + memory.disp if base in aliases and not memory.index
                              and not ins.writeback else None)
            if ins.mnemonic in ('str', 'stur', 'stp', 'strb', 'strh', 'sturb', 'sturh'):
                vals = args[:-1]
                carriers = [ordinal for ordinal, name in enumerate(names[:-1]) if name in aliases]
                if carriers:
                    ordinal = carriers[0]
                    lane = ins.reg_name(vals[ordinal].reg)
                    if len(carriers) != 1 or not lane.startswith('x') or memory.index or ins.writeback:
                        return report('stored_alias_with_unproved_width_or_location')
                    return report('full_width_return_value_store',
                                  destination_displacement=memory.disp + 8 * ordinal,
                                  returned_pointer_adjustment=aliases[names[ordinal]], **owner_kind(base, origins))

        value = None
        if len(args) in (2, 3) and names[0] and names[1] in aliases and ins.reg_name(args[0].reg).startswith('x') and not args[1].shift.value:
            value = aliases[names[1]]
            if ins.mnemonic != 'mov' or len(args) != 2:
                if (ins.mnemonic not in ('add', 'sub') or len(args) != 3 or args[2].type != arm.ARM64_OP_IMM or args[2].shift.value):
                    value = None
                else:
                    value += args[2].imm if ins.mnemonic == 'add' else -args[2].imm
        if value is None and reads & aliases.keys():
            return report('other_explicit_return_value_use', operation=ins.mnemonic)
        for reg in writes:
            aliases.pop(reg, None)
        if value is not None:
            aliases[names[0]] = value
        if not aliases:
            return report('all_return_aliases_overwritten')
        origins = update(ins, origins, arm, cs)
        current += 4
    return report('bounded_window_exhausted')


def probe():
    admission()
    path = staged_main_path()
    start = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The exact staged Z-A main changed')
    Module, decoder, arm, cs = cached_analyzer()
    module = Module('main', path, 0, 'c')
    extents = module.eh_frame_ranges()
    require(0 < len(extents) <= 350_000, 'The original unwind inventory is outside its bound')
    owners = {(lo, hi) for lo, hi in extents if lo <= RETURN - 4 < RETURN < hi}
    require(len(owners) == 1 and next(iter(owners))[0] == OWNER, 'The original call/return owner changed')
    _, end = next(iter(owners))
    call, = instructions(module, decoder, RETURN - 4, RETURN)
    require(call.mnemonic == 'bl' and len(call.operands) == 1 and call.operands[0].type == arm.ARM64_OP_IMM
            and call.operands[0].imm == TARGET, 'The original direct native call edge changed')
    post = instructions(module, decoder, RETURN, min(end, RETURN + 4 * POST_WORDS))
    roots, state_status = None, 'withheld_owner_extent'
    if end - OWNER <= 4 * OWNER_LIMIT:
        owner = instructions(module, decoder, OWNER, end)
        state, state_status = entry_to_store(owner, call.address, arm, cs)
        if state is not None:
            roots = {reg: value for reg, value in state.items() if reg in NONVOLATILE or reg == 'sp'}
    effect = continuation(post, RETURN, arm, cs, roots)
    after = path.stat()
    require((start.st_size, start.st_mtime_ns, start.st_ino) == (after.st_size, after.st_mtime_ns, after.st_ino),
            'The exact stock source changed during the read')
    return {'kind': 'za_exact_menu_opening_return_consumer', 'retained_native_return_sha256': RUN_SHA,
            'return_site_main_offset': hex(RETURN), 'proved_direct_edge': True, 'maximum_post_words': POST_WORDS,
            'owning_function_bytes': end - OWNER, 'preserved_caller_origin_flow': state_status,
            'first_return_effect': effect, 'durable_menu_handle_or_selection_binding_proved': False}


def self_test():
    from struct import pack

    _, decoder, arm, cs = cached_analyzer()
    pc = 0x1000

    def shot(*words):
        return continuation(list(decoder.disasm(pack(f'<{len(words)}I', *words), pc)), pc, arm, cs)

    assert shot(0xaa0003f3, 0xf90007f3)['destination_base'] == 'current_stack_pointer'
    pointer = shot(0xb4000040, 0xf9400408, 0xd65f03c0)
    assert pointer['effect'] == 'returned_value_used_for_memory_address' and pointer['fixed_field_displacement'] == 8
    assert pointer['observed_non_null_checks'] == [{'word': 0, 'followed_non_null_successor': True}]
    assert shot(0xaa0003e1, 0x94000001)['argument_ordinals_live'] == [0, 1]
    assert shot(0xaa0103e0, 0xd65f03c0)['effect'] == 'all_return_aliases_overwritten'


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--preflight', action='store_true')
    if parser.parse_args().preflight:
        self_test()
        admission()
        print('Exact live return, stack store, non-null dereference and transfer tests passed.')
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
