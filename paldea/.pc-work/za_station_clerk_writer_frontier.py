"""Find the original control-flow entry to the live-proved clerk completion block."""

from hashlib import sha256
import json
from struct import unpack_from
import sys

from verify_violet_academy_plus_consumer import cached_analyzer
from za_native_station_profile_diff import bounded_bytes
from za_station_transition_owner import admitted_path, check_unchanged
from za_native_archive_audit import PRIVATE


ROOT, TARGET, WRITE = 0x28d7300, 0x28d7f44, 0x28d7fb4
BRANCHES = {'b', 'cbz', 'cbnz', 'tbz', 'tbnz'}
TERMINATORS = {'b', 'br', 'ret', 'udf', 'brk'}


def incoming(rows, target):
    result = []
    for index, (at, size, op, args) in enumerate(rows):
        if (op in BRANCHES or op.startswith('b.')) and args.rsplit(', ', 1)[-1] == f'#{target:#x}':
            result.append((index, 'direct_branch'))
        elif at + size == target and op not in TERMINATORS:
            result.append((index, 'fallthrough'))
    return result


def main():
    report = PRIVATE / 'runs/paldea-unified-za-cl-wcp-w1'
    lease = json.loads(bounded_bytes(report / 'profile.json', 16 << 10))
    raw = bounded_bytes(report / 'child.log', 64 << 10)
    if (not lease['all_children_exited'] or not lease['lease_released'] or lease['status'] != 'passed'
            or sha256(raw).hexdigest() != 'a43877e722a3339a8b60f13d01b68c1f6ce8a5b5785090b4acd2bd71ec33c14a'):
        raise ValueError('The completed actor-bound train observation changed')
    warm = json.loads(raw.splitlines()[-1])
    if warm['clerk_calls'] != 986 or any(row['row_borrow'] or row['linked_borrow'] for row in warm['samples']):
        raise ValueError('The exact warm completion branch comparison changed')
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    end, = {hi for lo, hi in native.eh_frame_ranges() if lo == ROOT}
    if end - ROOT != 11172:
        raise ValueError('The exact native completion owner changed')
    rows = list(decoder.disasm_lite(native.image[ROOT:end], ROOT))
    if [row[0] for row in rows] != list(range(ROOT, end, 4)):
        raise ValueError('The exact native completion owner did not fully decode')
    indexed = {row[0]: row[2:] for row in rows}
    if indexed[TARGET] != ('ldr', 'x0, [sp, #0x60]') or indexed[WRITE] != ('strb', 'w26, [x24]'):
        raise ValueError('The native completion branch entry or store changed')
    found = incoming(rows, TARGET)
    if len(found) > 12:
        raise ValueError('Too many exact original completion edges')
    result = [{'site': hex(rows[index][0]), 'kind': kind, 'predicate_neighborhood': rows[max(0, index - 12):index + 2]}
              for index, kind in found]
    check_unchanged(path, stamp)
    print(json.dumps({'completion_block': hex(TARGET), 'incoming_edges': result,
                      'indirect_edges_included': False, 'live_edge_verified': False}), flush=True)


def predicate():
    path = PRIVATE / 'runs/paldea-unified-za-clerk-writer-frontier-01/child.log'
    raw = bounded_bytes(path, 64 << 10)
    if sha256(raw).hexdigest() != '3cfdf3476bf3e36c0374902785e807b4dd5a831abd073983f302823f90fa324b':
        raise ValueError('The exact original completion entry changed')
    edge, = json.loads(raw)['incoming_edges']
    if edge['site'] != '0x28d7d44':
        raise ValueError('Expected the exact original nonzero branch')
    path, stamp = admitted_path()
    module, decoder, arm, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    branch = 0x28d7d44
    rows = list(decoder.disasm(native.image[ROOT:branch + 4], ROOT))
    writers = [i for i, row in enumerate(rows)
               if {arm.ARM64_REG_W23, arm.ARM64_REG_X23}.intersection(row.regs_access()[1])]
    if not 0 < len(writers) <= 16 or rows[-1].address != branch:
        raise ValueError('The original branch input writer scope changed')
    text_at = 0x32d3901
    literal = native.image[text_at:text_at + 14]
    if not all(32 <= value < 127 for value in literal):
        raise ValueError('The checked call no longer has its exact ASCII label shape')
    result = [[(row.address, row.mnemonic, row.op_str) for row in rows[max(0, i - 8):i + 6]] for i in writers]
    check_unchanged(path, stamp)
    print(json.dumps({'possible_w23_writes': result, 'original_request_label': literal.decode('ascii'),
                      'live_predicate_verified': False}), flush=True)


def phases():
    import re

    raw = bounded_bytes(PRIVATE / 'runs/paldea-unified-za-clerk-writer-predicate-01/child.log', 64 << 10)
    if sha256(raw).hexdigest() != '147167902f2c1325ffad145a0571ec0af1d30f6148eeba8216c95356baa94ef2':
        raise ValueError('The exact CharacterSetup predicate changed')
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    stop = ROOT + 11172
    rows = list(decoder.disasm_lite(native.image[ROOT:stop], ROOT))
    by_address = {row[0]: row[2:] for row in rows}
    if (len(rows) * 4 != 11172 or by_address[0x28d75e8] != ('ldr', 'w8, [x8, #0x14c]')
            or by_address[0x28d75f8] != ('ldrh', 'w10, [x26, x8, lsl #1]')):
        raise ValueError('The exact phase jump changed')
    candidates = []
    for index, (address, _, op, args) in enumerate(rows):
        if address >= 0x28d75f8:
            break
        tail = re.fullmatch(r'x26, #(0x[0-9a-f]+)', args)
        if op == 'adr' and tail:
            candidates.append(int(tail[1], 16))
        if not tail or op != 'adrp':
            continue
        for _, _, later, operands in rows[index + 1:index + 5]:
            delta = re.fullmatch(r'x26, x26, #(0x[0-9a-f]+)', operands)
            if later == 'add' and delta:
                candidates.append(int(tail[1], 16) + int(delta[1], 16))
                break
    tables = []
    for table in sorted(set(candidates)):
        if table + 22 > len(native.image):
            continue
        targets = [0x28d7608 + 4 * offset for offset in unpack_from('<11H', native.image, table)]
        if all(ROOT <= at < stop for at in targets):
            tables.append({'table': hex(table), 'phase_targets': [hex(at) for at in targets],
                           'distinct_case_prefixes': {hex(at): [by_address[at + 4 * i] for i in range(8)]
                                                      for at in sorted(set(targets))}})
    stores = [row for row in rows if row[2] == 'str' and re.fullmatch(r'w\d+, \[x\d+, #0x14c\]', row[3])]
    check_unchanged(path, stamp)
    print(json.dumps({'candidate_tables': tables, 'immediate_phase_stores': stores,
                      'live_phase_table_verified': False}), flush=True)


def phase_gate():
    raw = bounded_bytes(PRIVATE / 'runs/paldea-unified-za-clerk-writer-phases-01/child.log', 64 << 10)
    if sha256(raw).hexdigest() != '432ddb872cafb17d2c3786e6d7aba903d24b1bb79a47886cd21b17e7d99abb4f':
        raise ValueError('The exact phase table changed')
    table, = json.loads(raw)['candidate_tables']
    if table['phase_targets'][7] != '0x28d7608' or table['distinct_case_prefixes']['0x28d7608'][3:5] != [
            ['bl', '#0x330168'], ['tbz', 'w0, #0, #0x28d7c74']]:
        raise ValueError('The exact phase-seven predicate changed')
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    entry = 0x330168
    end, = {hi for lo, hi in native.eh_frame_ranges() if lo == entry}
    stop = min(end, entry + 0x300)
    rows = list(decoder.disasm_lite(native.image[entry:stop], entry))
    if [row[0] for row in rows] != list(range(entry, stop, 4)):
        raise ValueError('The original phase predicate did not fully decode')
    check_unchanged(path, stamp)
    print(json.dumps({'phase_gate': hex(entry), 'extent': end - entry, 'prefix': rows,
                      'body_complete': stop == end, 'live_inputs_verified': False}), flush=True)


def linked_gate():
    raw = bounded_bytes(PRIVATE / 'runs/paldea-unified-za-clerk-writer-phase-gate-01/child.log', 64 << 10)
    if sha256(raw).hexdigest() != '473455c405fffcc58a128ef016613281a1e8090ed43fc76684862b2ba5af4ecd':
        raise ValueError('The exact prior phase gate changed')
    prior = {at: (op, args) for at, _, op, args in json.loads(raw)['prefix']}
    if prior[0x3301ac] != ('ldr', 'x0, [x19, #0x2038]') or prior[0x3301b8] != ('bl', '#0x331918'):
        raise ValueError('The exact linked actor input changed')
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    entry = 0x331918
    end, = {hi for lo, hi in native.eh_frame_ranges() if lo == entry}
    stop = min(end, entry + 0x280)
    rows = list(decoder.disasm_lite(native.image[entry:stop], entry))
    if [at for at, _, _, _ in rows] != list(range(entry, stop, 4)):
        raise ValueError('The original linked actor gate did not fully decode')
    check_unchanged(path, stamp)
    print(json.dumps({'linked_gate': hex(entry), 'extent': end - entry, 'prefix': rows,
                      'body_complete': stop == end, 'live_inputs_verified': False}), flush=True)


def selected_helper_input():
    report = PRIVATE / 'runs/paldea-unified-za-cl-wcp-w3'
    lease = json.loads(bounded_bytes(report / 'profile.json', 16 << 10))
    raw = bounded_bytes(report / 'child.log', 64 << 10)
    if (lease['status'] != 'passed' or not lease['all_children_exited'] or not lease['lease_released']
            or sha256(raw).hexdigest() != '0b857aa5e404e50324208235b5f701cf3c09bda4e01120042be6415f00003d04'):
        raise ValueError('The completed train gate evidence changed')
    warm = json.loads(raw.splitlines()[-1])
    selected = [row for row in warm['samples'] if row['wrapper_phase'] == [7, 7]]
    if not selected or any((row['phase_gate'], row['linked_gate'], row['linked_actor_handle'],
                            row['selected_helper'], row['helper_result']) != (1, 1, 2, 2, 1) for row in selected):
        raise ValueError('Expected the failed flag-one helper on the live linked actor')
    return 0x1c8bbc


def selected_helper():
    entry = selected_helper_input()
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    end, = {hi for lo, hi in native.eh_frame_ranges() if lo == entry}
    stop = min(end, entry + 0x480)
    rows = list(decoder.disasm_lite(native.image[entry:stop], entry))
    if [at for at, _, _, _ in rows] != list(range(entry, stop, 4)):
        raise ValueError('The selected live helper prefix did not fully decode')
    check_unchanged(path, stamp)
    print(json.dumps({'selected_helper': hex(entry), 'extent': end - entry, 'prefix': rows,
                      'body_complete': stop == end, 'live_operands_verified': False}), flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--predicate']:
        predicate()
    elif sys.argv[1:] == ['--phases']:
        phases()
    elif sys.argv[1:] == ['--phase-gate']:
        phase_gate()
    elif sys.argv[1:] == ['--linked-gate']:
        linked_gate()
    elif sys.argv[1:] == ['--selected-helper']:
        selected_helper()
    else:
        main()
