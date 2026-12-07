"""W17: code references to data ranges (ADRP followed by ADD, LDR or LDP into the range), read-only.

usage: W17_xref.py <title> <start_hex>-<end_hex> [...]
Prints module offsets of each instruction that forms an address inside a range.
"""
from array import array
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W8_xref import R, SEG, relocate  # noqa: E402


def scan(img, text_end, ranges):
    words = array('I')
    words.frombytes(img[:text_end - text_end % 4])
    pages = {}
    for lo, hi in ranges:
        for p in range(lo & ~0xfff, (hi & ~0xfff) + 0x1000, 0x1000):
            pages[p] = True
    hits = []
    n = len(words)
    for i in range(n):
        w = words[i]
        if w & 0x9F000000 != 0x90000000:
            continue
        pc = i * 4
        imm = ((w >> 29) & 3) | (((w >> 5) & 0x7FFFF) << 2)
        if imm & (1 << 20):
            imm -= 1 << 21
        page = (pc & ~0xfff) + (imm << 12)
        if page not in pages:
            continue
        rd = w & 31
        for j in range(i + 1, min(i + 16, n)):
            v = words[j]
            base = (v >> 5) & 31
            if base != rd:
                continue
            if v & 0xFFC00000 == 0x91000000:          # add xd, xn, #imm
                off = (v >> 10) & 0xFFF
            elif v & 0x3B000000 == 0x39000000:          # ldr/str (unsigned imm), any size
                size = v >> 30
                off = ((v >> 10) & 0xFFF) << size
            elif v & 0x3E000000 == 0x28000000:          # ldp/stp signed offset
                scale = 2 + (v >> 31)
                imm7 = (v >> 15) & 0x7F
                off = (imm7 - 128 if imm7 & 64 else imm7) << scale
            else:
                continue
            t = page + off
            if any(lo <= t <= hi for lo, hi in ranges):
                hits.append((j * 4, t))
            break
    return hits


if __name__ == '__main__':
    title = sys.argv[1]
    ranges = [tuple(int(x, 16) for x in a.split('-')) for a in sys.argv[2:]]
    img, _ = relocate((R / f'{title}-main.flat').read_bytes())
    for at, t in scan(img, SEG[title][0], ranges):
        print(hex(at), '->', hex(t))


def callers(img, text_end, targets):
    """Module offsets of every BL/B to one of targets: {target: [sites]}."""
    words = array('I')
    words.frombytes(img[:text_end - text_end % 4])
    want = set(targets)
    out = {t: [] for t in targets}
    for i, w in enumerate(words):
        if w & 0x7C000000 == 0x14000000:      # b / bl imm26
            imm = w & 0x3FFFFFF
            if imm & (1 << 25):
                imm -= 1 << 26
            t = i * 4 + imm * 4
            if t in want:
                out[t].append(('bl ' if w >> 31 else 'b ') + hex(i * 4))
    return out
