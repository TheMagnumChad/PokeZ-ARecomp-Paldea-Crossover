"""XR: find whole-file reads of REPLACED (overlay) files in a romfs-reads.log. The host logs reads past the RomFS
image end (a mod's replacement for a file the game has) with path '?' and absolute offsets (romfs_file_base does
not map the overlay); merge contiguous '?' spans and match their lengths against known file sizes.
Usage: XR_overlay_reads.py SIZE[,SIZE] run_dir [run_dir ...]   -> per run: sizes found as one contiguous span"""
import sys
from pathlib import Path


def spans(log):
    rows = []
    for line in open(log, errors='replace'):
        f = line.split()
        if len(f) >= 3 and f[0] == '?':
            rows.append((int(f[1], 16), int(f[2], 16)))
    rows.sort()
    out, cur = [], None
    for a, n in rows:
        if cur and a <= cur[1] + 16:                  # reads are 4/16-byte aligned: allow the padding gap
            cur[1] = max(cur[1], a + n)
        else:
            if cur:
                out.append(tuple(cur))
            cur = [a, a + n]
    if cur:
        out.append(tuple(cur))
    return out


def found(log, sizes):
    """A replaced file read whole = some '?' read ends exactly SIZE bytes after the start of a merged span
    (a following replaced file can continue the same span after alignment padding)."""
    rows = [(int(f[1], 16), int(f[2], 16)) for f in (l.split() for l in open(log, errors='replace'))
            if len(f) >= 3 and f[0] == '?']
    ends = {a + n for a, n in rows}
    starts = [a for a, _ in spans(log)]
    starts += [a for a, _ in rows]                       # a file can also start mid-span (after another file)
    return {s: any((a + s) in ends for a in starts) for s in sizes}


if __name__ == '__main__':
    sizes = [int(x) for x in sys.argv[1].split(',')]
    for d in sys.argv[2:]:
        log = Path(d) / 'romfs-reads.log'
        if log.is_file():
            print(Path(d).name, found(str(log), sizes))
