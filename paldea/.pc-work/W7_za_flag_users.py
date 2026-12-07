"""W7 (Claude-2): find every function that loads the flag-manager singleton
([page 0x3ec3000 + 0x328], ready word +0x200) and report which call the getter and which
store a byte at +0x18. Static, observation only."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged

PAGE, OFF = '#0x3ec3000', '#0x328]'


def main():
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    image = native.image
    print(json.dumps({'bytes_at_0x3d818b8': bytes(image[0x3d818b8:0x3d818f8]).hex()}))
    users = []
    for lo, hi in sorted(native.eh_frame_ranges()):
        if hi - lo > 0x6000:
            continue
        rows = list(decoder.disasm_lite(image[lo:hi], lo))
        regs = {op.split(',')[0] for _, _, m, op in rows if m == 'adrp' and op.endswith(PAGE)}
        if not regs:
            continue
        if not any(m == 'ldr' and op.endswith(OFF) and any(f'[{r},' in op for r in regs) for _, _, m, op in rows):
            continue
        calls = sorted({op for _, _, m, op in rows if m == 'bl'})
        users.append({'start': hex(lo), 'extent': hi - lo, 'calls_getter': '#0x393b8' in calls,
                      'strb_0x18': any(m == 'strb' and op.endswith('#0x18]') for _, _, m, op in rows),
                      'calls': calls[:10]})
    check_unchanged(path, stamp)
    print(json.dumps(users))


if __name__ == '__main__':
    main()
