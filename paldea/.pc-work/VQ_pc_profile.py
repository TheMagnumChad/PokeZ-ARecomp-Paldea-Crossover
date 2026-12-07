"""VQ77: PC memory profiles for Z-A's trinity_config (every engine heap + GPU pool + textureDescriptorMax), written with
WH_memory_profile's FlexBuffers slot writer (imported, not edited) into private/vq-wh-pc/<name>/romfs/... with a
wh-overlay-style vq-wh-pc.json (presets: heaps, LARECOMP_APP_MEMORY_MB, host caps check).

  VQ_pc_profile.py build [NAME ...]          write the named presets (default: all) and the json
  VQ_pc_profile.py make NAME APP_MB [k=MB ...] [tdm=N]   any size: start from pc6g's split, override keys, check caps
  VQ_pc_profile.py --check                    print each preset's sums and cap verdicts (no write)

Caps (host facts; see VQ77 reply):
  heap   each value is an int32 byte count in the config: <= 2047 MB
  pool   the config's pools must fit the physical pool the host reports: sum <= APP_MB - 64
  addr   the pool's END is fixed at 0x7740000000 and it grows down (window log lines); Z-A's other mappings sit at
         0x7400000000-0x7485000000, so the pool can reach ~11,184 MB (APP_MB <= ~11,248) - inferred, see XP_pc_memory.md
  gwin   APP_MB <= 7168 today (LARECOMP_APP_MEMORY_MB lift cap + GWIN_PHYS_MAX); 12,288 with XP_pc_mem1.patch
A preset over gwin is written but flagged needs_host (it cannot boot until XP_pc_mem1's caps are in the host).
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WH_memory_profile as WH  # noqa: E402

OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/vq-wh-pc')
STOCK_RAW = Path('D:/Games/Paldea/temp/wh/trinity_config.trowc').read_bytes()
MB = 1 << 20
KEYS = {'object': ('appHeap', 'object'), 'gfx2': ('appHeap', 'gfx2'), 'fs': ('appHeap', 'fs'),
        'physics': ('appHeap', 'physics'), 'sound': ('appHeap', 'sound'), 'vfx2': ('appHeap', 'vfx2'),
        'ui2d': ('appHeap', 'ui2d'), 'lua': ('appHeap', 'lua'),
        'ic': ('graphics', 'memorySize_CpuInvisible_GpuCached'), 'ucc': ('graphics', 'memorySize_CpuUncached_GpuCached'),
        'ucuc': ('graphics', 'memorySize_CpuUncached_GpuUncached'), 'firmware': ('graphics', 'firmwareMemorySize')}
TDM = ('graphics', 'textureDescriptorMax')
# VQ89: streamingConfig distances (stock 2.0.2; each an inline int8 in the config, so an in-place edit is -128..127):
#   gridStreamingRealize/UnrealizeOffset 30/30        grid scene groups (terrain/detail sub-cells) realise / drop within
#   conditionalStreamingRealize/UnrealizeOffset 70/70 condition-gated groups (events, time/weather variants)
#   overrideSensorRealize/UnrealizeOffset 30/30       sensor-volume overrides (towns, special areas)
STREAM_KEYS = ('gridStreamingRealizeOffset', 'gridStreamingUnrealizeOffset', 'conditionalStreamingRealizeOffset',
               'conditionalStreamingUnrealizeOffset', 'overrideSensorRealizeOffset', 'overrideSensorUnrealizeOffset')
STOCK_APP, HEAP_CAP, ADDR_CAP, GWIN_CAP = 3285, 2047, (0x7740000000 - 0x7485000000) // MB + 64, 7168
# measured (VQ75, [wh-heap] size - min free, court teaser + heavy scenery runs): object 307-327, ic 383, ucc 283-378,
# ucuc 49, physics 60-64, vfx2 ~60 of 72, ui2d ~18 of 32, fs: fills any size (cache), gfx2: not reported by the trace
PRESETS = {
    # fits today's hosts (addr cap): every pool at or above the plus2g / lift-everything sizes that ran
    'pc6g': {'app': 6144, 'tdm': 49152, 'mb': {'object': 768, 'gfx2': 1462, 'fs': 1156, 'physics': 160, 'sound': 88,
                                               'vfx2': 144, 'ui2d': 64, 'lua': 16, 'ic': 1258, 'ucc': 501, 'ucuc': 128,
                                               'firmware': 18}},
    # VQ78: pc6g with GPU buffers 704 (VY budget: dense southern tiles ~445 MB forced + 40+ wild Pokemon) and Physics
    # 384 (XU: ~11 KB per collider block + 23 MB; Poco 3x3 resident ~225, 340 with headroom); from the unassigned 317
    # and Fs 1156 -> 950 (a cache: fills any size); same app memory
    'pc6gb': {'app': 6144, 'tdm': 49152, 'mb': {'object': 768, 'gfx2': 1462, 'fs': 950, 'physics': 384, 'sound': 88,
                                                'vfx2': 144, 'ui2d': 64, 'lua': 16, 'ic': 1258, 'ucc': 704, 'ucuc': 128,
                                                'firmware': 18}},
    # VQ81: pc6gb with Physics 576 (XU route: heaviest 3x3 window ~360 MB = 29,100 terrain + 2,200 town blocks x 11 KB
    # + 23 MB); Fs already at 950 (stock 900), so the +192 MB raises app memory 6144 -> 6336 (still <= the 7168 cap)
    'pc6gc': {'app': 6336, 'tdm': 49152, 'mb': {'object': 768, 'gfx2': 1462, 'fs': 950, 'physics': 576, 'sound': 88,
                                                'vfx2': 144, 'ui2d': 64, 'lua': 16, 'ic': 1258, 'ucc': 704, 'ucuc': 128,
                                                'firmware': 18}},
    # VQ89 test profile: pc6gc + grid realise/unrealise 127 (the int8 maximum; stock 30) so the court's neighbouring
    # groups (04_01 / 05_01) realise every run: makes the FULL loading class deterministic for perf comparisons
    'pc6gc-full': {'app': 6336, 'tdm': 49152, 'stream': {'gridStreamingRealizeOffset': 127, 'gridStreamingUnrealizeOffset': 127},
                   'mb': {'object': 768, 'gfx2': 1462, 'fs': 950, 'physics': 576, 'sound': 88, 'vfx2': 144, 'ui2d': 64,
                          'lua': 16, 'ic': 1258, 'ucc': 704, 'ucuc': 128, 'firmware': 18}},
    # the PC target: needs the 7168 MB lift cap / GWIN_PHYS_MAX raised (XP_pc_mem1.patch: 12 GiB)
    'pc8g': {'app': 8192, 'tdm': 65536, 'mb': {'object': 1024, 'gfx2': 1536, 'fs': 1280, 'physics': 192, 'sound': 88,
                                               'vfx2': 144, 'ui2d': 64, 'lua': 16, 'ic': 2047, 'ucc': 768, 'ucuc': 192,
                                               'firmware': 18}},
}


def stream_slots(raw):
    """{streamingConfig key: (at, width, type)} (WH.slots covers appHeap/graphics only)."""
    w, t = raw[-1], raw[-2]
    p = len(raw) - 2 - w
    for name, at, vw, vt in WH._map(raw, p - WH._rd(raw, p, w), 1 << (t & 3)):
        if name == 'streamingConfig':
            return {k: (kat, kw, kt) for k, kat, kw, kt in WH._map(raw, at - WH._rd(raw, at, vw), 1 << (vt & 3))}
    return {}


def slot_map(raw):
    """(section, key) -> (at, width, type) for appHeap/graphics, via WH's FlexBuffers reader."""
    return WH.slots(raw)


def write_config(mb, tdm, stream=None):
    raw, s = bytearray(STOCK_RAW), slot_map(STOCK_RAW)
    for k, v in mb.items():
        at, w, t = s[KEYS[k]]
        assert t >> 2 == 1 and w == 4 and 0 < v <= HEAP_CAP, (k, v, t, w)
        struct.pack_into('<i', raw, at, v * MB)
    at, w, t = s[TDM]
    assert t >> 2 == 1 and w == 4, ('textureDescriptorMax slot', t, w)
    struct.pack_into('<i', raw, at, tdm)
    ss = stream_slots(STOCK_RAW)
    for k, v in (stream or {}).items():
        at, w, t = ss[k]
        assert t >> 2 == 1 and -(1 << (8 * w - 1)) <= v < 1 << (8 * w - 1), (k, v, w)
        raw[at:at + w] = int(v).to_bytes(w, 'little', signed=True)
    raw = bytes(raw)
    back = WH.decode(raw)
    for k, v in mb.items():
        sec, key = KEYS[k]
        assert back[sec][key] == v * MB, (k, back[sec][key])
    assert back['graphics']['textureDescriptorMax'] == tdm and len(raw) == len(STOCK_RAW)
    for k, v in (stream or {}).items():
        assert back['streamingConfig'][k] == v, (k, back['streamingConfig'][k])
    return raw


def verdict(p):
    total = sum(p['mb'].values())
    caps = {'heap': all(v <= HEAP_CAP for v in p['mb'].values()), 'pool': total <= p['app'] - 64,
            'addr': p['app'] <= ADDR_CAP, 'gwin': p['app'] <= GWIN_CAP}
    return {'config_sum_mb': total, 'unassigned_mb': p['app'] - 64 - total, 'caps_ok': caps,
            'needs_host': [k for k in ('addr', 'gwin') if not caps[k]], 'boots_today': all(caps.values()),
            'import_over_4095': p['app'] - 64 > 4095}


def build(names):
    meta_p = OUT / 'vq-wh-pc.json'
    meta = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else \
        {'src_sha256': hashlib.sha256(STOCK_RAW).hexdigest(), 'rel': WH.REL, 'presets': {}, 'variants': {}}
    for n in names:
        p = PRESETS[n]
        v = verdict(p)
        if not (v['caps_ok']['heap'] and v['caps_ok']['pool']):
            raise SystemExit(f'{n}: config does not fit: {v}')
        raw = write_config(p['mb'], p['tdm'], p.get('stream'))
        dst = OUT / n / 'romfs' / WH.REL
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        sha = hashlib.sha256(raw).hexdigest()
        meta['presets'][n] = {'heaps_mb': p['mb'], 'textureDescriptorMax': p['tdm'], 'LARECOMP_APP_MEMORY_MB': p['app'],
                              **({'streamingConfig': p['stream']} if p.get('stream') else {}),
                              **v, 'sha256': sha, 'bytes': len(raw)}
        meta['variants'][n] = {WH.REL: {'sha256': sha, 'bytes': len(raw)}}
    meta_p.write_text(json.dumps(meta, indent=1), encoding='utf-8')
    return {n: meta['presets'][n] for n in names}


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--check']:
        print(json.dumps({n: verdict(p) for n, p in PRESETS.items()}, indent=1))
    elif a[:1] == ['make']:
        name, app = a[1], int(a[2])
        mb, tdm = dict(PRESETS['pc6g']['mb']), PRESETS['pc6g']['tdm']
        for kv in a[3:]:
            k, v = kv.split('=')
            if k == 'tdm':
                tdm = int(v)
            else:
                assert k in KEYS, k
                mb[k] = int(v)
        PRESETS[name] = {'app': app, 'tdm': tdm, 'mb': mb}
        print(json.dumps(build([name]), indent=1))
    elif a[:1] == ['build']:
        print(json.dumps(build(a[1:] or list(PRESETS)), indent=1))
    else:
        raise SystemExit(__doc__)
