"""Static read: list the virtual methods of the 0x3c2ae98 component (primary vptr at +0 and the secondary vptr at
object+0x20, which is the pointer stored in the clerk ctx list), plus the 0x4f40b0 component factory body.
Observation only."""

import json

from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged

RELATIVE = 1027
VPTRS = {'primary': 0x3c2ae98, 'list_entry_0x20': 0x3c2ae88 + 0x180}


def main():
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    relocs = {at: value for at, kind, _, value in native.nso.relocs if kind == RELATIVE}
    starts = {lo for lo, _ in native.eh_frame_ranges()}
    tables = {}
    for name, vptr in VPTRS.items():
        rows = []
        for i in range(48):
            target = relocs.get(vptr + 8 * i)
            if target is None:
                break
            rows.append([i, hex(target), target in starts])
        tables[name] = rows
    ranges = sorted(native.eh_frame_ranges())
    end, = {hi for lo, hi in ranges if lo == 0x4f40b0}
    factory = [[hex(r[0]), r[2], r[3]] for r in decoder.disasm_lite(native.image[0x4f40b0:end], 0x4f40b0)
               if r[2] in ('bl', 'blr', 'br', 'b') or r[2].startswith('b.')]
    check_unchanged(path, stamp)
    print(json.dumps({'vtables': tables, 'factory_0x4f40b0_branches': factory, 'live_verified': False}), flush=True)


if __name__ == '__main__':
    main()
