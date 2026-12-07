"""WH: lift Z-A's Switch-sized memory budgets (static; the lead runs the result). See WH_host_lift.md.

Z-A sizes every engine heap and GPU memory pool from romfs system/config/data/trinity_config.trowc (FlexBuffers,
read once at boot by main+0x1b2f1fc). Stock 2.0.2 values sum to ~3199 MB = the 3.2 GB pool the host reports
(kernel.c APP_MEMORY 0xCD500000 minus 64 MB). Tiers, policy, detection and FlexBuffers code: WH_memory_profile.py
(stdlib only, shippable with the launcher); this file adds the user's Z-A image as the stock source.

Usage: WH_trinity_budget.py OUT                         OUT/<tier>/romfs/...trowc + wh-overlay.json (round-1 overlays)
       WH_trinity_budget.py --auto DATA [--host EXE] [--settings INI]    install the machine-sized profile into DATA
       WH_trinity_budget.py --profile NAME DATA [--host EXE]             install a pinned tier (tests: always this)
       WH_trinity_budget.py --check                     self-check incl. decode-back on the real stock config
"""
import hashlib
import json
import sys
from pathlib import Path

import WH_memory_profile as M
from BO_moves import IMAGES, read_members


def stock():
    return read_members(IMAGES['za'], [M.REL])[M.REL]


def build(out):
    raw, report = stock(), {}
    for tier in M.TIERS:
        if tier == 'stock':
            continue
        p = M.plan(tier)
        new = M.set_heaps(raw, p['heaps_mb'], p['texture_descriptor_max'])   # (VQ78: every pool + descriptors)
        dst = Path(out) / tier / 'romfs' / M.REL
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(new)
        report[tier] = {'heaps_mb': p['heaps_mb'], 'textureDescriptorMax': p['texture_descriptor_max'],
                        'LARECOMP_APP_MEMORY_MB': p['app_memory_mb'],
                        'sha256': hashlib.sha256(new).hexdigest(), 'bytes': len(new)}
    variants = {t: {M.REL: {'sha256': r['sha256'], 'bytes': r['bytes']}} for t, r in report.items()}  # VH_EXTRA 'json|tier'
    (Path(out) / 'wh-overlay.json').write_text(json.dumps(
        {'src_sha256': hashlib.sha256(raw).hexdigest(), 'rel': M.REL, 'presets': report, 'variants': variants}, indent=1))
    return report


if __name__ == '__main__':
    a = sys.argv[1:]
    if a in ([], ['--check']):
        raw = stock()
        assert M.heaps_of(raw) == M.STOCK, 'not Z-A 2.0.2 stock'
        M.self_check(raw)
        print('WH self-check passed on the real config:', {t: M.plan(t)['app_memory_mb'] for t in M.TIERS})
    elif a[0] in ('--auto', '--profile'):
        prof, data = ('auto', a[1]) if a[0] == '--auto' else (a[1], a[2])
        rec = M.write(data, stock(), prof, M.detect(M._arg(a, '--host'), M._arg(a, '--settings')))
        print(rec['chosen']['tier'], rec['chosen']['app_memory_mb'], rec['chosen']['why'])
    else:
        print(json.dumps(build(a[0]), indent=1))
