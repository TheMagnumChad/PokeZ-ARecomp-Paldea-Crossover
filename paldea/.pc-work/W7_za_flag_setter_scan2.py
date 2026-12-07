"""W7 (Claude-2): whole-image scan for hash-map writers shaped like the flag getter: a popcount
bucket probe (`cnt v0.8b`) on a map at +0x48/+0x80/+0xb8 (or +0xf0/+0x128) and a byte store at
+0x18 on a non-stack base. Static, observation only."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged


def main():
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    image = native.image
    out = []
    for lo, hi in sorted(native.eh_frame_ranges()):
        if hi - lo > 0x2000:
            continue
        rows = list(decoder.disasm_lite(image[lo:hi], lo))
        if not any(m == 'cnt' for _, _, m, _ in rows):
            continue
        maps = {o for _, _, m, op in rows if m == 'ldr' for o in ('#0x48]', '#0x80]', '#0xb8]', '#0xf0]', '#0x128]') if op.endswith(o)}
        stores = [hex(a) for a, _, m, op in rows if m == 'strb' and op.endswith('#0x18]') and '[sp' not in op]
        if maps and stores:
            out.append({'start': hex(lo), 'extent': hi - lo, 'maps': sorted(maps), 'strb_0x18': stores[:4],
                        'calls': sorted({op for _, _, m, op in rows if m == 'bl'})[:8]})
    check_unchanged(path, stamp)
    print(json.dumps(out))


if __name__ == '__main__':
    main()
