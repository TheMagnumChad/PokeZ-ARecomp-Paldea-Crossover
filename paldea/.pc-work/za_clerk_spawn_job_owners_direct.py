"""Static read (direct adrp+add vtable materialization, v2): who constructs the spawn-job node class (vtable 0x3bdee78) whose completion closure
0x1117ff0 builds the clerk's character on the cold Continue (f1002-1003), plus the two node classes created in the
same frame (0x3d0dec8, 0x3bd9fc0). Lists referencing functions, two caller levels, and dumps each referencing function.
Observation only; not live-verified."""

import bisect
import json

from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged
from za_station_clerk_entry_classes import callers, cstring
from za_station_clerk_entry_owners import RELATIVE, got_loads

CLASSES = [0x3bdee78, 0x3d0dec8, 0x3bd9fc0]


def main():
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    image = native.image
    relocs, by_value = {}, {}
    for at, kind, _, value in native.nso.relocs:
        if kind == RELATIVE:
            relocs[at] = value
            by_value.setdefault(value, []).append(at)
    ranges = sorted(native.eh_frame_ranges())
    starts = [r[0] for r in ranges]
    lo, hi = ranges[0][0], max(h for _, h in ranges)

    def owner(at):
        i = bisect.bisect_right(starts, at) - 1
        return ranges[i] if i >= 0 and ranges[i][0] <= at < ranges[i][1] else None

    out, cells = {}, {}
    for vptr in CLASSES:
        info = relocs.get(vptr - 8)
        holders = by_value.get(vptr - 0x10, []) + by_value.get(vptr, []) + [vptr - 0x10, vptr]
        cells[vptr] = holders
        out[hex(vptr)] = {'rtti_name': cstring(image, relocs.get(info + 8, 0)) if info else None,
                          'pointer_cells': [hex(c) for c in holders[:8]]}
    loads = got_loads(image, lo, hi, sorted({c for v in cells.values() for c in v}))
    dumped = set()
    out['dumps'] = {}
    for vptr in CLASSES:
        fns = sorted({owner(a) for c in cells[vptr] for a in loads.get(c, []) if owner(a)})
        out[hex(vptr)]['referencing_functions'] = [hex(f[0]) for f in fns[:12]]
        lvl1 = callers(image, lo, hi, [f[0] for f in fns[:6]])
        out[hex(vptr)]['callers'] = {}
        l2 = []
        for fn, sites in lvl1.items():
            owners = sorted({owner(a)[0] for a in sites if owner(a)})
            l2 += owners[:6]
            out[hex(vptr)]['callers'][hex(fn)] = {'sites': [hex(a) for a in sites[:12]], 'owners': [hex(o) for o in owners[:12]]}
        lvl2 = callers(image, lo, hi, sorted(set(l2)))
        out[hex(vptr)]['second_level'] = {hex(fn): sorted({hex(owner(a)[0]) for a in sites if owner(a)})[:12]
                                          for fn, sites in lvl2.items()}
        if vptr == CLASSES[0]:
            for f in fns[:4]:
                if f[0] in dumped:
                    continue
                dumped.add(f[0])
                out['dumps'][hex(f[0])] = [[hex(r[0]), r[2], r[3]] for r in
                                           decoder.disasm_lite(image[f[0]:min(f[1], f[0] + 0x600)], f[0])]
    check_unchanged(path, stamp)
    out['live_verified'] = False
    print(json.dumps(out), flush=True)


if __name__ == '__main__':
    main()
