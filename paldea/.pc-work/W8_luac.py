"""W8: Lua 5.4 bytecode chunk reader (stripped chunks as shipped in SV / Z-A .blua). Read-only.

Parses every function prototype (code, constants, upvalues, child protos) and gives each a path id
(0, 0.3, 0.3.12 ...). Used to find the SV ride functions and the identifiers they use.

usage: W8_luac.py <chunk.bin> --grep <regex> [--out file.json]
  lists protos whose string constants match regex, with all their string constants.
"""
import json
from pathlib import Path
import re
import struct
import sys

OPNAMES = ('MOVE LOADI LOADF LOADK LOADKX LOADFALSE LFALSESKIP LOADTRUE LOADNIL GETUPVAL SETUPVAL GETTABUP GETTABLE '
           'GETI GETFIELD SETTABUP SETTABLE SETI SETFIELD NEWTABLE SELF ADDI ADDK SUBK MULK MODK POWK DIVK IDIVK BANDK '
           'BORK BXORK SHRI SHLI ADD SUB MUL MOD POW DIV IDIV BAND BOR BXOR SHL SHR MMBIN MMBINI MMBINK UNM BNOT NOT LEN '
           'CONCAT CLOSE TBC JMP EQ LT LE EQK EQI LTI LEI GTI GEI TEST TESTSET CALL TAILCALL RETURN RETURN0 RETURN1 '
           'FORLOOP FORPREP TFORPREP TFORCALL TFORLOOP SETLIST CLOSURE VARARG VARARGPREP EXTRAARG').split()


class Reader:
    def __init__(self, data):
        self.d = data
        self.p = 0

    def byte(self):
        b = self.d[self.p]
        self.p += 1
        return b

    def varint(self):
        x = 0
        while True:
            b = self.byte()
            x = (x << 7) | (b & 0x7F)
            if b & 0x80:
                return x

    def string(self):
        n = self.varint()
        if n == 0:
            return None
        s = self.d[self.p:self.p + n - 1]
        self.p += n - 1
        return s.decode('utf-8', 'replace')

    def func(self, path):
        f = {'path': path, 'source': self.string(), 'line': self.varint(), 'lastline': self.varint(),
             'nparams': self.byte(), 'vararg': self.byte(), 'maxstack': self.byte()}
        n = self.varint()
        f['code'] = struct.unpack_from(f'<{n}I', self.d, self.p)
        self.p += 4 * n
        n = self.varint()
        k = []
        for _ in range(n):
            t = self.byte()
            if t in (0, 1, 17):
                k.append({0: None, 1: False, 17: True}[t])
            elif t == 19:
                k.append(struct.unpack_from('<d', self.d, self.p)[0]); self.p += 8
            elif t == 3:
                k.append(struct.unpack_from('<q', self.d, self.p)[0]); self.p += 8
            elif t in (4, 20):
                k.append(self.string())
            else:
                raise ValueError(f'constant type {t} at {self.p}')
        f['k'] = k
        n = self.varint()
        f['upvalues'] = [(self.byte(), self.byte(), self.byte()) for _ in range(n)]
        n = self.varint()
        f['protos'] = [self.func(f'{path}.{i}') for i in range(n)]
        n = self.varint(); self.p += n                      # lineinfo
        n = self.varint()
        for _ in range(n):
            self.varint(); self.varint()                   # abslineinfo
        n = self.varint()
        f['locals'] = []
        for _ in range(n):
            f['locals'].append(self.string()); self.varint(); self.varint()
        n = self.varint()
        f['upnames'] = [self.string() for _ in range(n)]
        return f


def load(data):
    assert data[:5] == b'\x1bLuaT', 'not a Lua 5.4 chunk'
    r = Reader(data)
    r.p = 4 + 1 + 1 + 6 + 3 + 8 + 8
    r.byte()  # main upvalue count
    return r.func('0')


def walk(f):
    yield f
    for c in f['protos']:
        yield from walk(c)


def op(i):
    return OPNAMES[i & 0x7F] if (i & 0x7F) < len(OPNAMES) else f'OP{i & 0x7F}'


def field_names(f):
    """string constants used as GETFIELD/SETFIELD/SELF/GETTABUP/SETTABUP keys (method and field names)."""
    out = []
    for i in f['code']:
        o = op(i)
        c = (i >> 24) & 0xFF
        b = (i >> 16) & 0xFF
        if o in ('GETFIELD', 'GETTABUP') and c < len(f['k']) and isinstance(f['k'][c], str):
            out.append(f['k'][c])
        elif o in ('SETFIELD', 'SETTABUP') and b < len(f['k']) and isinstance(f['k'][b], str):
            out.append(f['k'][b])
        elif o == 'SELF' and (i >> 15) & 1 and c < len(f['k']) and isinstance(f['k'][c], str):
            out.append(f['k'][c])
    return out


def main():
    data = Path(sys.argv[1]).read_bytes()
    root = load(data)
    args = sys.argv[2:]
    rx = re.compile(args[args.index('--grep') + 1]) if '--grep' in args else None
    out = args[args.index('--out') + 1] if '--out' in args else None
    rows = []
    total = 0
    for f in walk(root):
        total += 1
        strs = [k for k in f['k'] if isinstance(k, str)]
        if rx is None or any(rx.search(s) for s in strs):
            rows.append({'path': f['path'], 'ninstr': len(f['code']), 'nprotos': len(f['protos']),
                         'strings': strs, 'fields': sorted(set(field_names(f)))})
    print(f'protos {total}, matched {len(rows)}')
    if out:
        Path(out).write_text(json.dumps(rows, indent=1), encoding='utf-8')
    else:
        for r in rows[:50]:
            print(r['path'], r['ninstr'], r['strings'][:40])


if __name__ == '__main__':
    main()
