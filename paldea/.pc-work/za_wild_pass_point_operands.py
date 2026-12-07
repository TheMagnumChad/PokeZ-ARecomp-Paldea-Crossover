"""Verify only the observed native wild pass call and its first point-record operands."""

from hashlib import sha256
import json

from verify_za_wild_spawn_handoff import (
    BASE, ENTRIES, MAX_LOG_BYTES, QA, STOCK_MAIN_SHA, X0, bounded_bytes, cached_analyzer,
    digest, require, staged_main_path,
)
from za_hotel_selected_job_value_flow import projection_word
from za_native_station_earliest_request import origin
from za_native_trace_packs import PRIVATE


SITE, PASS = 0x425288, ENTRIES['pass']
SETUP_WORDS, ENTRY_WORDS = 16, 48
RUNS = {
    'wild-spawn-handoff-01': (146, '3c7e1bc2b0460d2896dd47c1f1da56e90fe82cb2d7ab78b379ba82f648be642d'),
    'wild-spawn-handoff-02': (81, '645a6eabe0a22d4c8afb5015825bb7142373ff7a6962fea4037b13f3a919eb7b'),
}
INCOMING_VOLATILE = {str(reg) for reg in range(19)}


def admission():
    verified = []
    for run, (count, pin) in RUNS.items():
        job = f'paldea-unified-za-{run}'
        profile = json.loads(bounded_bytes(PRIVATE / 'runs' / job / 'profile.json', 16 << 10))
        raw = bounded_bytes(QA / run / 'receipt.json', 16 << 10)
        require(sha256(raw).hexdigest() == pin and (profile['label'], profile['status'], profile['exit_code']) == (job, 'passed', 0)
                and profile['all_children_exited'] is True and profile['lease_released'] is True,
                'Expected the exact released wild pass observation')
        receipt = json.loads(raw)
        window = receipt['profile_identity']['frames']
        scoped = f'[x0] f'
        pass_address = f'{BASE + PASS:010x}'
        markers = [X0.fullmatch(line) for line in bounded_bytes(QA / run / 'game.log', MAX_LOG_BYTES).decode('utf-8').splitlines()
                   if line.startswith(scoped) and line.split()[2:3] == [pass_address]]
        require(receipt['exit_code'] == 0 and receipt['source_romfs_unchanged'] is True
                and len(markers) == count and all(match and window[0] <= int(match[1]) <= window[1]
                      and int(match[4], 16) == BASE + SITE + 4 for match in markers),
                'The exact live direct-caller witness changed')
        verified.append({'run_receipt_sha256': pin, 'exact_pass_call_count': count})
    return verified


def register(operand, prefix):
    return (operand[1] if operand[0] == 'reg' and operand[1].startswith(prefix) and operand[1][1:].isdigit() else None)


def loads(row):
    op, operands = row['operation'], row['operands']
    widths = {'x': 8, 's': 4, 'd': 8, 'q': 16}
    if row['writeback'] or op not in ('ldr', 'ldur', 'ldp', 'ldnp') or len(operands) != (3 if op in ('ldp', 'ldnp') else 2):
        return []
    memory = operands[-1]
    if memory[0] != 'mem' or memory[2] or not memory[1]:
        return []
    output = []
    base, offset = memory[1], memory[3]
    for operand in operands[:-1]:
        if operand[0] != 'reg' or operand[1][:1] not in widths or not register(operand, operand[1][0]):
            return []
        reg = operand[1]
        width = widths[reg[0]]
        output.append((reg, base, offset, width))
        offset += width
    return output


def entry_flow(rows):
    provenance = {'x2': ('vector', 0)}
    endpoints, scalar_lanes, covered_lanes = set(), set(), set()
    compare = stride = False
    fallthrough_branches = visits = 0
    for row in rows:
        op, ops = row['operation'], row['operands']
        if op in ('b', 'br', 'ret', 'svc', 'brk'):
            break
        if op.startswith(('b.', 'bc.', 'cb', 'tb')):
            fallthrough_branches += 1
        visits += 1
        writes = {}
        if (op in ('mov', 'add', 'sub') and len(ops) == (2 if op == 'mov' else 3)
                and (dst := register(ops[0], 'x')) and (src := register(ops[1], 'x')) in provenance
                and (op == 'mov' or ops[-1][0] == 'imm' and row['transforms'][-1] == (0, 0, 0))):
            role, at = provenance[src]
            extra = 0 if op == 'mov' else ops[-1][1] * (-1 if op == 'sub' else 1)
            writes[dst] = (role, at + extra)
            stride |= role == 'begin' and at == 0 and extra == 0x90
        for reg, base, offset, width in loads(row):
            role, at = provenance.get(base, (None, 0))
            offset += at
            if role == 'vector' and width == 8 and reg.startswith('x') and offset in (0, 8):
                kind = 'begin' if offset == 0 else 'end'
                writes[reg] = (kind, 0)
                endpoints.add(kind)
            if role == 'begin':
                covered_lanes.update(lane for lane in (0x50, 0x54, 0x58) if offset <= lane and lane + 4 <= offset + width)
                if width == 4 and reg.startswith('s') and offset in (0x50, 0x54, 0x58):
                    scalar_lanes.add(offset)
        if op == 'cmp' and len(ops) == 2:
            compare |= {provenance.get(register(operand, 'x')) for operand in ops} == {('begin', 0), ('end', 0)}
        killed = row['written'] | (INCOMING_VOLATILE if op in ('bl', 'blr') else set())
        for reg in killed:
            provenance.pop('x' + reg, None)
        provenance.update(writes)
    return {'words_in_supported_entry_fallthrough': visits, 'conditional_fallthroughs': fallthrough_branches,
            'vector_begin_end_load_pair': endpoints == {'begin', 'end'}, 'endpoint_comparison': compare,
            'full_position_span_access': len(covered_lanes) == 3, 'scalar_float_position_lane_count': len(scalar_lanes),
            'exact_record_stride_advance': stride,
            'full_record_layout_shape_verified': endpoints == {'begin', 'end'} and compare and len(covered_lanes) == 3 and stride}


def inspect(native, decoder, arm):
    extents = native.eh_frame_ranges()
    require(0 < len(extents) <= 350_000, 'Expected bounded stock unwind metadata')
    caller = {(lo, hi) for lo, hi in extents if native.lo <= lo <= SITE < hi <= native.hi}
    callee = {(lo, hi) for lo, hi in extents if native.lo <= lo == PASS < hi <= native.hi}
    require(len(caller) == len(callee) == 1, 'The exact pass or caller owner is ambiguous')
    (start, end), = caller
    (_, pass_end), = callee
    require(SITE + 4 <= end, 'The known pass call crossed its unique caller')

    def words(lo, hi):
        rows = [projection_word(ins, arm) for ins in decoder.disasm(native.image[lo:hi], lo)]
        require(len(rows) * 4 == hi - lo, 'The exact operand slice did not fully decode')
        return rows

    setup = words(max(start, SITE - SETUP_WORDS * 4), SITE + 4)
    require((setup[-1]['address'], setup[-1]['operation'], setup[-1]['operands']) == (SITE, 'bl', [('imm', PASS)]),
            'The observed caller does not directly invoke the known spawn pass')
    rows = words(PASS, min(pass_end, PASS + ENTRY_WORDS * 4))
    return {'exact_direct_pass_call': True, 'caller_entry_candidate': f'{start:x}', 'call_setup_words': len(setup) - 1,
            'pass_entry_words': len(rows), 'call_arguments': {arg: origin(setup[:-1], arg) for arg in ('x0', 'x1', 'x2')},
            'point_record_shape': entry_flow(rows)}


def main():
    observed = admission()
    path = staged_main_path()
    before = path.stat()
    require(digest(path) == STOCK_MAIN_SHA, 'The exact staged Z-A 2.0.2 program changed')
    module, decoder, arm, _ = cached_analyzer()
    findings = inspect(module('main', path, 0, 'c'), decoder, arm)
    after = path.stat()
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'The stock source changed')
    print(json.dumps({'stock_main_sha256': STOCK_MAIN_SHA, 'sealed_normal_callers': observed, **findings,
                      'integrated_poco_point_observed': False, 'guest_operands_or_code_exported': False}), flush=True)


if __name__ == '__main__':
    main()
