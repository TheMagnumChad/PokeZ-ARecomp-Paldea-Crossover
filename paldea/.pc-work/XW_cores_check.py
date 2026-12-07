"""XW: self-check of XW_cores.patch on mh-74's composed runtime/kernel.c (static). The text comes from
D:/Games/Paldea/temp/xw/kernel.c, accepted only when it equals MH_mh-74-manifest.json's merged_sha256 (dump it with
MH_build.prepared('mh-74') as XW_hfr_check.py does). Unique anchors, exact strip, no new externals, no new definition
conflicts / use-before-declaration (MH_cscan), string literals close on their line, both switches read.
"""
import json
from pathlib import Path

import XW_hfr_check as H

M = H.M
UNIT = 'runtime/kernel.c'
TEXT = Path('D:/Games/Paldea/temp/xw/kernel.c')
PATCH = H.HERE / 'XW_cores.patch'


def main():
    base = TEXT.read_bytes()
    manifest = json.loads((H.HERE / 'MH_mh-74-manifest.json').read_bytes())
    assert M.h(base) == manifest['units'][UNIT]['merged_sha256'], 'kernel.c is not mh-74 built text'
    H.COMPOSED = (*H.COMPOSED, UNIT)                 # (read_edits accepts the composed units only)
    hunks = H.read_edits(PATCH.read_bytes())[UNIT]
    cooked = H.apply(base, hunks)
    assert H.apply(cooked, hunks, reverse=True) == base, 'no exact strip'
    r, c = base.decode('utf-8'), cooked.decode('utf-8')
    added = set(c.splitlines()) - set(r.splitlines())
    assert not M.exported(added), M.exported(added)
    assert all(H.literals_close(ln) for ln in added)
    before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
    assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], 'conflict'
    known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
    assert not [e for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known], 'use ahead of declaration'
    assert 'getenv("LARECOMP_CORE_MASK")' in c and 'getenv("LARECOMP_LOG_THREADS")' in c
    print(json.dumps({'self_check': 'ok', 'unit': UNIT, 'hunks': len(hunks), 'merged_sha256': M.h(cooked)}))


if __name__ == '__main__':
    main()
