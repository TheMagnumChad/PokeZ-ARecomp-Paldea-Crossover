"""W7 (Claude-2): direct callers (bl/b) of given addresses across the Z-A main. Static."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_violet_academy_plus_consumer import cached_analyzer
from za_station_transition_owner import admitted_path, check_unchanged
targets = {f'#{a.lower()}' for a in sys.argv[1:]}
path, stamp = admitted_path()
module, decoder, _, _ = cached_analyzer()
native = module('main', path, 0, 'c')
out = {t: [] for t in targets}
for lo, hi in sorted(native.eh_frame_ranges()):
    if hi - lo > 0x8000:
        continue
    for a, _, m, op in decoder.disasm_lite(native.image[lo:hi], lo):
        if m in ('bl', 'b') and op in targets:
            out[op].append([hex(lo), hex(a)])
check_unchanged(path, stamp)
print(json.dumps({k: {'count': len(v), 'sites': v[:30]} for k, v in out.items()}))
