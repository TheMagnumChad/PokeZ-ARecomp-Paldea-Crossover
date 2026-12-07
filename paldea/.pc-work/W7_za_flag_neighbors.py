"""W7 (Claude-2): list functions near the Z-A flag getter that hash a name with FNV-1a 64 and
touch the same three hash maps (+0x48/+0x80/+0xb8 bucket arrays). Static, observation only."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged

LO, HI = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x30000, int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x48000


def main():
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    out = []
    for lo, hi in sorted(native.eh_frame_ranges()):
        if not (LO <= lo < HI) or hi - lo > 0x4000:
            continue
        rows = list(decoder.disasm_lite(native.image[lo:hi], lo))
        text = [(m, op) for _, _, m, op in rows]
        fnv = any(m == 'movk' and '#0xcbf2, lsl #48' in op for m, op in text)
        maps = {o for m, op in text for o in ('#0x48]', '#0x80]', '#0xb8]', '#0x50]', '#0x88]', '#0xc0]') if m in ('ldr', 'str') and op.endswith(o)}
        calls = sorted({op for m, op in text if m == 'bl'})
        if fnv or len(maps) >= 4:
            out.append({'start': hex(lo), 'extent': hi - lo, 'fnv1a64': fnv, 'map_offsets': sorted(maps),
                        'stores_byte_0x18': any(m == 'strb' and op.endswith('#0x18]') for m, op in text),
                        'calls': calls[:12]})
    check_unchanged(path, stamp)
    print(json.dumps(out, indent=0))


if __name__ == '__main__':
    main()
