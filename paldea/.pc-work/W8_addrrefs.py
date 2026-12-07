"""W8: find code references (ADRP + ADD/LDR/STR imm) to an address range in a private main image (read-only).

usage: W8_addrrefs.py <title> <lo_hex> <hi_hex> [--text-lo hex --text-hi hex]
Prints 'site target kind' per reference. Module offsets (guest base 0x7000000000). Also finds BL/B callers
of a function when lo == hi (direct branch scan).
"""
from argparse import ArgumentParser
from array import array
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W8_xref import R, SEG


def scan(title, lo, hi, text_hi=None):
    img = (R / f'{title}-main.flat').read_bytes()
    end = text_hi or SEG[title][0]
    words = array('I', img[:end - end % 4])
    out = []
    for i, w in enumerate(words):
        pc = i * 4
        if lo == hi and (w & 0x7c000000) == 0x14000000:          # B / BL
            imm = w & 0x3ffffff
            if imm & 0x2000000:
                imm -= 0x4000000
            if pc + imm * 4 == lo:
                out.append((pc, lo, 'bl' if w & 0x80000000 else 'b'))
            continue
        if (w & 0x9f000000) != 0x90000000:                       # ADRP
            continue
        rd = w & 31
        imm = ((w >> 29) & 3) | (((w >> 5) & 0x7ffff) << 2)
        if imm & (1 << 20):
            imm -= 1 << 21
        page = (pc & ~0xfff) + (imm << 12)
        if not (page <= hi and page + 0x1000 > lo - 0x1000):
            continue
        for j in range(i + 1, min(i + 6, len(words))):
            n = words[j]
            rn = (n >> 5) & 31
            if rn != rd:
                continue
            if (n & 0xffc00000) == 0x91000000:                   # ADD imm (64-bit, no shift)
                t, kind = page + ((n >> 10) & 0xfff), 'add'
            elif (n & 0x3b000000) == 0x39000000:                 # LDR/STR unsigned imm
                size = n >> 30
                t, kind = page + (((n >> 10) & 0xfff) << size), ('ldr' if n & 0x400000 else 'str')
            else:
                continue
            if lo <= t <= hi:
                out.append((j * 4, t, kind))
            break
    return out


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('title')
    cli.add_argument('lo')
    cli.add_argument('hi')
    a = cli.parse_args()
    for site, t, kind in scan(a.title, int(a.lo, 16), int(a.hi, 16)):
        print(f'{site:08x} {t:08x} {kind}')
