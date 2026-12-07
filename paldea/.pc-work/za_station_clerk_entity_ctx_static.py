"""Static read (part 2): ctx source inside 0x1d37eb0 before 0x4f40b0, 0x1d36b00 and the dependency check, for the original entity setup path that appends the clerk ctx entries on the cold positive
(0x1d34ee0 -> 0x1d37eb0 -> 0x4f40b0(ctx0, ...)), and its per-frame caller. Observation only."""

import json

from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged

DUMP = {0x1d38e80: 0x160, 0x1d36b00: 0x200, 0x3c95b0: 0x100, 0x4f40b0: 0x120}


def main():
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    ranges = sorted(native.eh_frame_ranges())
    out = {}
    for at, cap in DUMP.items():
        end = next(hi for lo, hi in ranges if lo <= at < hi)
        out[hex(at)] = {'extent': end - at, 'rows': [[hex(r[0]), r[2], r[3]] for r in
                                                     decoder.disasm_lite(native.image[at:min(end, at + cap)], at)]}
    check_unchanged(path, stamp)
    print(json.dumps({'dumps': out, 'live_verified': False}), flush=True)


if __name__ == '__main__':
    main()
