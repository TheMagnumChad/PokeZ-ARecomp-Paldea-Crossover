"""Classify the immediate continuation of the sealed native Violet polling edge."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import verify_violet_academy_plus_holder_lr_caller as outer
from za_hotel_selected_job_value_flow import projection_word


JOB = 'paldea-violet-academy-plus-holder-lr-caller-01'
SEAL = 'db707ecefe4b2b90abb8a775a8cdcb07ebcb41d0276c69b81018f22662d3f57d'
OWNER, SIZE, BOUND = 0x2A7D398, 128, 16
POLL = 0x2A7D3D4
ARGUMENTS = tuple(str(i) for i in range(8))
CONDITIONAL = {'cbz', 'cbnz', 'tbz', 'tbnz', 'cmp', 'cmn', 'tst'}


def admission():
    from hashlib import sha256

    path = outer.captured.base.completed(JOB).with_name('child.log')
    raw, _ = outer.bounded(path, 8 << 10)
    old = json.loads(raw)
    outer.require(sha256(raw).hexdigest() == SEAL and old['kind'] == 'violet_academy_exact_holder_lr_caller'
                  and old['native_receipt_sha256'] == outer.NATIVE_SHA and old['caller_entry_main_offset'] == hex(OWNER)
                  and old['caller_site_main_offset'] == hex(POLL) and old['caller_extent_bytes'] == SIZE
                  and old['holder_owner_starts_at_exact_entry_and_contains_full_key_poll'] is True
                  and old['call_kind'] == 'indirect_register_call' and old['local_suffix_instructions'] == 4
                  and old['x0_from_local_suffix_entry'] == {'root_register': 'x20', 'pointer_load_field_offsets': [1216], 'final_pointer_adjustment': 0}
                  and old['target_from_local_suffix_entry'] == {'root_register': 'x20', 'pointer_load_field_offsets': [1216, 0, 104],
                                                                'final_pointer_adjustment': 0},
                  'The released Violet FullKey-containing holder edge changed')
    return old


def frame_only(word):
    op, args = word['operation'], word['operands']
    if op == 'nop' and not args:
        return True
    if op == 'add':
        return (len(args) == 3 and args[:2] == [('reg', 'sp'), ('reg', 'sp')] and args[2][0] == 'imm'
                and args[2][1] >= 0 and not any(any(transform) for transform in word['transforms']))
    if op not in ('ldr', 'ldp'):
        return False
    mem = [part for part in args if part[0] == 'mem']
    return (len(mem) == 1 and mem[0][1] == 'sp' and not mem[0][2]
            and all(part[0] in ('reg', 'mem', 'imm') for part in args))


def continuation(rows):
    aliases, pure = {'0'}, True
    for ordinal, word in enumerate(rows, 1):
        op, args = word['operation'], word['operands']
        result = {'ordinal_after_poll': ordinal}
        if op == 'ret' and args in ([], [('reg', 'lr')], [('reg', 'x30')]):
            return result | {'role': 'normal_return', 'only_frame_restore_after_poll': pure,
                             'original_abi_x0_carrier_visible_at_return': '0' in aliases}
        if op in ('bl', 'blr') and len(args) == 1:
            lanes = [i + 1 for i, lane in enumerate(ARGUMENTS) if lane in aliases]
            return result | {'role': 'direct_call' if op == 'bl' else 'indirect_call', 'visible_abi_result_argument_ordinals': lanes,
                             'direct_target_main_offset': hex(args[0][1]) if op == 'bl' and args[0][0] == 'imm' else None}
        reads = word['read'] & aliases
        if (op == 'mov' and len(args) == 2 and all(arg[0] == 'reg' and arg[1].startswith('x') and arg[1][1:].isdigit() for arg in args)
                and not any(any(transform) for transform in word['transforms'])):
            dest, source = (arg[1][1:] for arg in args)
            aliases = (aliases - {dest}) | ({dest} if source in aliases else set())
            pure = False
            continue
        if reads:
            if op in CONDITIONAL:
                return result | {'role': 'abi_result_tested'}
            memory = [arg for arg in args if arg[0] == 'mem']
            if len(memory) == 1:
                if any(name and name.startswith('x') and name[1:] in reads for name in memory[0][1:3]):
                    return result | {'role': 'abi_result_used_in_memory_address'}
                if op in ('str', 'stur', 'stp', 'strb', 'strh'):
                    return result | {'role': 'abi_result_stored'}
            return result | {'role': 'other_explicit_abi_result_use'}
        if word['transfer']:
            return result | {'role': 'other_local_control_transfer'}
        if not frame_only(word):
            return result | {'role': 'local_effect_without_proved_poll_result_relation'}
        aliases -= word['written']
    return {'role': 'bounded_continuation_exhausted'}


def project(owner, site, arm, cs):
    outer.require(owner and owner[0].address == OWNER and len(owner) * 4 == SIZE and site == POLL,
                  'The unique 32-word outer caller changed')
    groups = {cs.CS_GRP_JUMP, cs.CS_GRP_CALL, cs.CS_GRP_RET, cs.CS_GRP_IRET, cs.CS_GRP_INT, cs.CS_GRP_BRANCH_RELATIVE}
    words = [projection_word(ins, arm) | {'transfer': not groups.isdisjoint(ins.groups)}
             for ins in owner if site < ins.address <= site + BOUND * 4]
    outer.require(words and words[0]['address'] == outer.RETURN, 'The immediate original continuation is absent')
    return {'bounded_poll_continuation': continuation(words)}


def probe():
    previous = admission()
    report = outer.verify(continuation=project)
    # JSON converts tuples from the authenticated decoder to lists before the metadata comparison.
    report = json.loads(json.dumps(report))
    outer.require(all(report.get(key) == value for key, value in previous.items()), 'The exact released original edge changed')
    row = report['bounded_poll_continuation']
    return {'kind': 'violet_academy_original_poll_continuation', 'outer_caller_report_sha256': SEAL,
            'known_fullkey_poll_reached_at_live_holder': True, 'word_cap': BOUND, 'continuation': row,
            'ride_action_or_attachment_verified': False}


def self_test():
    def row(op, *args, reads=(), writes=(), transfer=False):
        return dict(operation=op, operands=list(args), read=set(reads), written=set(writes), transforms=[], transfer=transfer)

    stack = row('ldp', ('reg', 'x29'), ('reg', 'x30'), ('mem', 'sp', None, 0), writes=('29', '30'))
    end = row('ret', transfer=True)
    assert continuation([stack, end]) == {'ordinal_after_poll': 2, 'role': 'normal_return',
                                          'only_frame_restore_after_poll': True, 'original_abi_x0_carrier_visible_at_return': True}
    conditional = row('cbz', ('reg', 'w0'), ('imm', 40), reads=('0',), transfer=True)
    assert continuation([conditional])['role'] == 'abi_result_tested'
    copy = row('mov', ('reg', 'x1'), ('reg', 'x0'), reads=('0',), writes=('1',))
    call = row('bl', ('imm', 40), transfer=True)
    assert continuation([copy, call])['visible_abi_result_argument_ordinals'] == [1, 2]
    assert continuation([row('opaque')])['role'] == 'local_effect_without_proved_poll_result_relation'
    print('Exact poll epilogue, return test, immediate handoff and unproved-effect checks passed.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(probe(), allow_nan=False), flush=True)
