"""W8: find code that builds the FNV-1a 64 hash of given names with MOVZ/MOVK (read-only, private image).

Trinity code looks names up by compile-time FNV-1a 64 constants (seen in the Z-A FieldPlayer param
reader). For each name, finds instruction sites whose register ends up holding fnv1a64(name).
usage: W8_hashrefs.py <title> <name> [<name> ...]     (a name starting with @ is a file of names)
"""
from array import array
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W8_xref import R, SEG
def fnv(s):
    h = 0xCBF29CE484222645
    for c in s.encode():
        h = ((h ^ c) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def scan(title, names):
    img = (R / f'{title}-main.flat').read_bytes()
    text_end = SEG[title][0]
    words = array('I')
    words.frombytes(img[:text_end])
    want = {}
    for n in names:
        h = fnv(n)
        want.setdefault(h >> 48, []).append((n, h))
    hits = {n: [] for n in names}
    N = len(words)
    for i in range(N):
        w = words[i]
        if w & 0xFFE00000 != 0xF2E00000:  # movk xD, #imm, lsl #48
            continue
        top = (w >> 5) & 0xFFFF
        if top not in want:
            continue
        rd = w & 31
        val = {3: top}
        for j in range(i - 1, max(i - 10, -1), -1):
            v = words[j]
            if v & 31 != rd:
                continue
            if v & 0xFF800000 == 0xD2800000:  # movz x
                hw = (v >> 21) & 3
                val[hw] = (v >> 5) & 0xFFFF
                break
            if v & 0xFF800000 == 0xF2800000:  # movk x
                hw = (v >> 21) & 3
                val.setdefault(hw, (v >> 5) & 0xFFFF)
        for j in range(i + 1, min(i + 6, N)):
            v = words[j]
            if v & 31 == rd and v & 0xFF800000 == 0xF2800000:
                val.setdefault((v >> 21) & 3, (v >> 5) & 0xFFFF)
        full = sum(val.get(k, 0) << (16 * k) for k in range(4))
        for n, h in want[top]:
            if h == full:
                hits[n].append(i * 4)
    return hits


def main():
    title = sys.argv[1]
    names = []
    for a in sys.argv[2:]:
        names += Path(a[1:]).read_text().split() if a.startswith('@') else [a]
    for n, sites in scan(title, names).items():
        print(f'{n:32s} {fnv(n):016x} ' + ' '.join(f'{s:#x}' for s in sites[:24]) + (f' (+{len(sites) - 24})' if len(sites) > 24 else ''))


if __name__ == '__main__':
    main()
