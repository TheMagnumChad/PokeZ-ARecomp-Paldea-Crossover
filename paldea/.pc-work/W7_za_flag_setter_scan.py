"""W7 (Claude-2): scan a code range for flag-setter candidates: functions that store a byte at
node +0x18 and read a bucket count at +0x50/+0x88/+0xc0, or that call the FNV name hasher
neighbours. Static, observation only."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged

LO, HI = (int(a, 16) for a in sys.argv[1:3])


def main():
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    image = native.image
    out = []
    for lo, hi in sorted(native.eh_frame_ranges()):
        if not (LO <= lo < HI) or hi - lo > 0x3000:
            continue
        rows = list(decoder.disasm_lite(image[lo:hi], lo))
        strb18 = [hex(a) for a, _, m, op in rows if m == 'strb' and op.endswith(', #0x18]')]
        counts = {o for _, _, m, op in rows if m == 'ldr' for o in ('#0x50]', '#0x88]', '#0xc0]') if op.endswith(o)}
        fnv = any(m == 'movk' and '#0xcbf2, lsl #48' in op for _, _, m, op in rows)
        calls = {op for _, _, m, op in rows if m == 'bl'}
        hits_getter = '#0x393b8' in calls or '#0x391fc' in calls
        if (strb18 and len(counts) >= 2) or hits_getter or (fnv and strb18):
            out.append({'start': hex(lo), 'extent': hi - lo, 'strb_0x18': strb18[:4], 'counts': sorted(counts),
                        'fnv': fnv, 'calls_getter': hits_getter, 'n_calls': len(calls)})
    check_unchanged(path, stamp)
    print(json.dumps(out))


if __name__ == '__main__':
    main()
