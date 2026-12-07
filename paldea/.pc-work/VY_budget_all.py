"""VY: "lift everything liftable" trinity_config for the scenery/blow-up test (vy26-lift). Uses WH's FlexBuffers helpers
(WH_memory_profile.slots, in-place int32 edits; file size and every other byte unchanged); WH's files are not edited.
Evidence (vhn-36e heap trace, plus2g): GPU-only pool CpuUncached_GpuUncached 3-4 MB free of 36 when the planes peaked
(f15523-16073); Fs heap 0 free of 900 after load; Physics 7 free of 96; Gfx2 0 free of 1462 (Fs/Gfx2 may be caches
that fill by design: inference). plus2g raises only object/gfx2/textures/buffers.
Tier 'all' = plus2g + GPU-only +256, Fs +256, Physics +64 (extra 2624 MB <= WH EXTRA_CAP 2900; each <= HEAP_CAP 2047).
Not liftable here: textureDescriptorMax (a descriptor count, sized against the host's Vulkan descriptor heap: left
24576), streamingConfig (realize/unrealize distance offsets, not throughput), anything in game code (no config key for
concurrent loads, per-frame load budget, resident groups or instance counts exists in this file).
Usage: VY_budget_all.py OUT | --check
"""
import hashlib, json, struct, sys
from pathlib import Path

import WH_memory_profile as M
from WH_trinity_budget import stock

MB = 1 << 20
LIFT = {('appHeap', 'object'): 256 + 512, ('appHeap', 'gfx2'): 950 + 512, ('appHeap', 'fs'): 900 + 256,
        ('appHeap', 'physics'): 96 + 64,
        ('graphics', 'memorySize_CpuInvisible_GpuCached'): 490 + 768,
        ('graphics', 'memorySize_CpuUncached_GpuCached'): 245 + 256,
        ('graphics', 'memorySize_CpuUncached_GpuUncached'): 36 + 256}
STOCK_MB = {('appHeap', 'object'): 256, ('appHeap', 'gfx2'): 950, ('appHeap', 'fs'): 900, ('appHeap', 'physics'): 96,
            ('graphics', 'memorySize_CpuInvisible_GpuCached'): 490, ('graphics', 'memorySize_CpuUncached_GpuCached'): 245,
            ('graphics', 'memorySize_CpuUncached_GpuUncached'): 36}
EXTRA = sum(LIFT[k] - STOCK_MB[k] for k in LIFT)
APP_MB = M.STOCK_APP_MB + EXTRA


def lifted():
    raw = stock(); s = M.slots(raw); b = bytearray(raw)
    for k, mb in LIFT.items():
        at, w, t = s[k]
        assert t >> 2 == 1 and w == 4, k
        assert M._rd(raw, at, 4, True) // MB == STOCK_MB[k], (k, M._rd(raw, at, 4, True) // MB)
        assert 0 < mb <= M.HEAP_CAP
        struct.pack_into('<i', b, at, mb * MB)
    out = bytes(b)
    s2 = M.slots(out)
    assert len(out) == len(raw) and all(M._rd(out, s2[k][0], 4, True) // MB == v for k, v in LIFT.items())
    assert EXTRA <= M.EXTRA_CAP and APP_MB - 64 + M.RING <= M.GWIN_CAP
    return out


if __name__ == '__main__':
    body = lifted()
    if sys.argv[1:] in ([], ['--check']):
        print('VY26 self-check passed: extra', EXTRA, 'MB, LARECOMP_APP_MEMORY_MB', APP_MB); sys.exit()
    root = Path(sys.argv[1]); assert not root.exists()
    d = root / 'all' / 'romfs' / M.REL; d.parent.mkdir(parents=True); d.write_bytes(body)
    (root / 'vy26-lift.json').write_text(json.dumps({'presets': {'all': {'heaps_mb': {'.'.join(k): v for k, v in LIFT.items()},
        'LARECOMP_APP_MEMORY_MB': APP_MB}}, 'variants': {'all': {M.REL: {'sha256': hashlib.sha256(body).hexdigest(),
        'bytes': len(body)}}}}, indent=1))
    print(root / 'vy26-lift.json', APP_MB)
