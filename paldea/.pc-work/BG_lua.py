"""Project named constants and short Lua instruction windows for BG."""

from argparse import ArgumentParser
import re
from struct import unpack_from

from violet_mother_script_registration import parse_chunk
from za_native_dawn_script_witness import exact_payloads


def read_proto(payload, chunk, extent):
    body = memoryview(payload)[slice(*extent)]
    reader = chunk(body, [], seconds=4, max_selected=1)
    reader.string()
    reader.varint()
    reader.varint()
    reader.skip(3)
    count = reader.varint(1_000_000)
    start = reader.skip(count * 4)
    constants = []
    for _ in range(reader.varint(200_000)):
        tag = reader.byte()
        if tag in (4, 20):
            at, size = reader.string(required=True)
            value = bytes(body[at:at + size]).decode('ascii', errors='backslashreplace')
        elif tag in (3, 19):
            value = unpack_from('<q' if tag == 3 else '<d', body, reader.skip(8))[0]
        else:
            value = {0: None, 1: False, 17: True}[tag]
        constants.append(value)
    return body[start:start + count * 4], constants


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('member', choices=('main', 'event_ik'))
    cli.add_argument('pattern')
    cli.add_argument('windows', nargs='*', help='prototype:start:end, decimal, with end exclusive')
    args = cli.parse_args()
    payloads, parser = exact_payloads()
    payload = next(data for path, data in payloads.items() if path.endswith('/' + args.member + '.blua'))
    chunk = parser['Chunk']
    _, extents, _ = parse_chunk(payload, chunk, [])
    pattern = re.compile(args.pattern, re.I)
    if not args.windows:
        hits = 0
        for ordinal, extent in enumerate(extents):
            _, constants = read_proto(payload, chunk, extent)
            for idx, value in enumerate(constants):
                if isinstance(value, str) and pattern.search(value):
                    print(f'{ordinal} K{idx} {value}')
                    hits += 1
                    if hits == 80:
                        return
        return

    op_names = ('MOVE LOADI LOADF LOADK LOADKX LOADFALSE LFALSESKIP LOADTRUE LOADNIL GETUPVAL '
                'SETUPVAL GETTABUP GETTABLE GETI GETFIELD SETTABUP SETTABLE SETI SETFIELD NEWTABLE SELF '
                'ADDI ADDK SUBK MULK MODK POWK DIVK IDIVK BANDK BORK BXORK SHRI SHLI ADD SUB MUL MOD POW '
                'DIV IDIV BAND BOR BXOR SHL SHR MMBIN MMBINI MMBINK UNM BNOT NOT LEN CONCAT CLOSE TBC JMP '
                'EQ LT LE EQK EQI LTI LEI GTI GEI TEST TESTSET CALL TAILCALL RETURN RETURN0 RETURN1 '
                'FORLOOP FORPREP TFORPREP TFORCALL TFORLOOP SETLIST CLOSURE VARARG VARARGPREP EXTRAARG').split()
    for spec in args.windows:
        ordinal, lo, hi = (int(part) for part in spec.split(':'))
        words, constants = read_proto(payload, chunk, extents[ordinal])
        assert 0 <= lo < hi <= len(words) // 4 and hi - lo <= 95
        for pc in range(lo, hi):
            word = unpack_from('<I', words, pc * 4)[0]
            op = op_names[word & 127]
            a, k, b, c = word >> 7 & 255, word >> 15 & 1, word >> 16 & 255, word >> 24
            bx = word >> 15
            idx = {'LOADK': bx, 'GETTABUP': c, 'GETFIELD': c, 'SETTABUP': b,
                   'SETFIELD': b, 'EQK': b}.get(op)
            detail = '' if idx is None else f' K{idx}={constants[idx]!r}'
            if op == 'JMP':
                detail = f' -> {pc + 1 + (word >> 7) - 16777215}'
            elif op in ('LOADI', 'LOADF'):
                detail = f' {bx - 65535}'
            elif op == 'CLOSURE':
                detail = f' child {bx}'
            print(f'{ordinal}:{pc} {op:9} {a:3} {k} {b:3} {c:3}{detail}')


if __name__ == '__main__':
    main()
