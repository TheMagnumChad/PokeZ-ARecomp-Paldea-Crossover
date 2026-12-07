"""W7 (Claude-2): static read of the Z-A named-flag getter 0x393b8, its owner 0x391fc and
outer owner 0x39154, plus one level of direct callees. Observation only, not live-verified."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged

HEADS = [int(a, 16) for a in (sys.argv[1:] or ['0x393b8', '0x391fc', '0x39154'])]
CAP = 0x800


def dump(native, decoder, ranges, at):
    hit = [(lo, hi) for lo, hi in ranges if lo <= at < hi]
    lo, hi = hit[0] if hit else (at, at + 0x200)
    rows = [[hex(r[0]), r[2], r[3]] for r in decoder.disasm_lite(native.image[lo:min(hi, lo + CAP)], lo)]
    return {'start': hex(lo), 'extent': hi - lo, 'rows': rows}


def main():
    path, stamp = admitted_path()
    module, decoder, _, _ = cached_analyzer()
    native = module('main', path, 0, 'c')
    ranges = sorted(native.eh_frame_ranges())
    out, callees = {}, set()
    for at in HEADS:
        out[hex(at)] = d = dump(native, decoder, ranges, at)
        for _, m, op in d['rows']:
            if m == 'bl':
                callees.add(int(op.lstrip('#'), 16))
    for at in sorted(callees - set(HEADS))[:24]:
        out['callee ' + hex(at)] = dump(native, decoder, ranges, at)
    check_unchanged(path, stamp)
    print(json.dumps(out, indent=0))


if __name__ == '__main__':
    main()
