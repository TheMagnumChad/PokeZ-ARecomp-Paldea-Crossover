"""Static read: the original entity setup path that appends the clerk ctx entries on the cold positive
(0x1d34ee0 -> 0x1d37eb0 -> 0x4f40b0(ctx0, ...)), and its per-frame caller. Observation only."""

import json

from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged

DUMP = {0x1d34ee0: 0x2b0, 0x1b54600: 0x140, 0x1b55450: 0x404, 0x4f40b0: 0x120, 0x1d37eb0: 0x200}


def main():
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    ranges = sorted(native.eh_frame_ranges())
    out = {}
    for at, cap in DUMP.items():
        end, = {hi for lo, hi in ranges if lo == at}
        out[hex(at)] = {'extent': end - at, 'rows': [[hex(r[0]), r[2], r[3]] for r in
                                                     decoder.disasm_lite(native.image[at:min(end, at + cap)], at)]}
    check_unchanged(path, stamp)
    print(json.dumps({'dumps': out, 'live_verified': False}), flush=True)


if __name__ == '__main__':
    main()
