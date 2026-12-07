"""Static read: find original functions that append to the clerk ctx lists at ctx[0]+0x128/+0x148
(vector end at +0x130/+0x150) under the byte lock at +0x122. Observation only."""

import bisect
import json
from struct import unpack_from

from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged
from za_station_clerk_entry_classes import evidence, callers


def main():
    evidence()
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    image = native.image
    ranges = sorted(native.eh_frame_ranges())
    found = []
    for lo, hi in ranges:
        if hi - lo > 0x4000:
            continue
        lock = end128 = end148 = load128 = load148 = 0
        for at in range(lo, hi, 4):
            word, = unpack_from('<I', image, at)
            if (word & 0xffc00000) == 0x91000000 and ((word >> 10) & 0xfff) in (0x122, 0x120):
                lock += 1
            if (word & 0xffc00000) == 0xf9000000:
                off = ((word >> 10) & 0xfff) * 8
                end128 += off == 0x130
                end148 += off == 0x150
            if (word & 0xffc00000) == 0xf9400000:
                off = ((word >> 10) & 0xfff) * 8
                load128 += off == 0x130
                load148 += off == 0x150
        if lock and (end128 or end148) and (load128 or load148):
            found.append((lo, hi, lock, end128, end148))
    found = found[:40]
    rows = callers(image, ranges[0][0], max(h for _, h in ranges), [f[0] for f in found])
    starts = [r[0] for r in ranges]

    def owner(at):
        i = bisect.bisect_right(starts, at) - 1
        return hex(ranges[i][0]) if i >= 0 and ranges[i][0] <= at < ranges[i][1] else None

    result = []
    for lo, hi, lock, e128, e148 in found:
        rows_ = list(decoder.disasm_lite(image[lo:min(hi, lo + 0x200)], lo))
        result.append({'function': hex(lo), 'extent': hi - lo, 'lock_refs': lock, 'stores_0x130': e128,
                       'stores_0x150': e148, 'callers': sorted({owner(a) for a in rows[lo]})[:16],
                       'prefix': [[hex(r[0]), r[2], r[3]] for r in rows_]})
    check_unchanged(path, stamp)
    print(json.dumps({'registrar_candidates': result, 'live_verified': False}), flush=True)


if __name__ == '__main__':
    main()
