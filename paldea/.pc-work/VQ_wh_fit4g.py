"""VQ75: fit4g memory preset in private/vq-wh-fit4g (wh-overlay layout, WH_memory_profile's own FlexBuffers writer).
Pool sizes = measured peak use (plus2g teaser runs vhn-84a/84b/73t4/90r: size - min free from [wh-heap]) + 15%, at
least +32 MB; pools whose use cannot be measured keep stock (gfx2: not reported by the trace; fs: fills to 0 at every
size, a cache) and physics/ucuc as noted. App memory = stock 3285 + the net pool change (WH's rule: the extra is the
pools' extra), import = app - 64 <= 4095. WH_memory_profile.py is imported, not edited (KEYS/STOCK extended in memory
for the GPU-only pool)."""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import WH_memory_profile as WH  # noqa: E402

OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/vq-wh-fit4g')
STOCK_RAW = Path('D:/Games/Paldea/temp/wh/trinity_config.trowc').read_bytes()
WH.KEYS['ucuc'] = ('graphics', 'memorySize_CpuUncached_GpuUncached')
WH.STOCK['ucuc'] = 36
PEAK = {'object': 307, 'ic': 383, 'ucc': 283, 'ucuc': 49}      # ucuc: 5909 runs (292 MB pool) used 49; 36 MB saturates
FIT = {k: max(round(v * 1.15), v + 32) for k, v in PEAK.items()}
HEAPS = {'object': FIT['object'], 'gfx2': WH.STOCK['gfx2'], 'ic': FIT['ic'], 'ucc': FIT['ucc'], 'ucuc': FIT['ucuc']}
APP = WH.STOCK_APP_MB + sum(HEAPS[k] - WH.STOCK[k] for k in HEAPS)

if __name__ == '__main__':
    assert WH.heaps_of(STOCK_RAW) == {k: WH.STOCK[k] for k in WH.KEYS}, WH.heaps_of(STOCK_RAW)
    raw = WH.set_heaps(STOCK_RAW, HEAPS)
    assert WH.heaps_of(raw) == HEAPS and len(raw) == len(STOCK_RAW)
    assert APP - 64 <= 4095, APP
    dst = OUT / 'fit4g/romfs' / WH.REL
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    meta = {'src_sha256': hashlib.sha256(STOCK_RAW).hexdigest(), 'rel': WH.REL,
            'presets': {'fit4g': {'heaps_mb': HEAPS, 'LARECOMP_APP_MEMORY_MB': APP, 'measured_peak_mb': PEAK,
                                  'sha256': sha, 'bytes': len(raw)}},
            'variants': {'fit4g': {WH.REL: {'sha256': sha, 'bytes': len(raw)}}}}
    (OUT / 'vq-wh-fit4g.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print(json.dumps(meta['presets']))
