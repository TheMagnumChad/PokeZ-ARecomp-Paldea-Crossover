"""W8: list named-field param readers in a code window: each string load and the next struct store.

usage: W8_param_fields.py <title> <start_hex> <length_hex>
Prints `pc  "Name"  -> store [base, #off] (type)` rows, the layout of a reflected param struct.
"""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W8_disasm import disasm


def fields(title, start, length):
    rows = []
    pending = None
    for line in disasm(title, start, length).splitlines():
        m = re.search(r'"([^"]+)"', line)
        if ' add ' in line and m:
            pending = (line[:8], m.group(1))
            continue
        sm = re.match(r'(\w+)\s+(str|strb|strh|stur)\s+(\w+), \[(x\d+), #(0x[0-9a-f]+|\d+)\]', line)
        if pending and sm and sm.group(4) not in ('x29', 'sp'):
            reg = sm.group(3)
            kind = {'s': 'f32', 'w': 'u32', 'x': 'u64', 'd': 'f64', 'b': 'u8', 'h': 'u16', 'q': 'v128'}.get(reg[0], reg)
            if sm.group(2) == 'strb':
                kind = 'u8/bool'
            rows.append((pending[0], pending[1], sm.group(4), int(sm.group(5), 0), kind))
            pending = None
    return rows


if __name__ == '__main__':
    for pc, name, base, off, kind in fields(sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16)):
        print(f'{pc}  {name:40s} [{base}+{off:#x}] {kind}')
