"""XW: self-check of XW_klock.patch on mh-74's composed runtime/kernel.c, alone and after XW_cores.patch (static).
Same rules as XW_cores_check.py (text from D:/Games/Paldea/temp/xw/kernel.c, verified against the mh-74 manifest).
"""
import json

import XW_cores_check as C

H, M = C.H, C.M


def check(base, patch):
    hunks = H.read_edits(patch.read_bytes())[C.UNIT]
    cooked = H.apply(base, hunks)
    assert H.apply(cooked, hunks, reverse=True) == base, f'{patch.name}: no exact strip'
    r, c = base.decode('utf-8'), cooked.decode('utf-8')
    added = set(c.splitlines()) - set(r.splitlines())
    assert not M.exported(added), M.exported(added)
    assert all(H.literals_close(ln) for ln in added)
    before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
    assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], 'conflict'
    known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
    order = [(e.kind, e.name, e.line) for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known]
    assert not order, order[:3]
    return cooked, len(hunks)


def main():
    base = C.TEXT.read_bytes()
    manifest = json.loads((H.HERE / 'MH_mh-74-manifest.json').read_bytes())
    assert M.h(base) == manifest['units'][C.UNIT]['merged_sha256'], 'kernel.c is not mh-74 built text'
    H.COMPOSED = (*H.COMPOSED, C.UNIT)
    klock = H.HERE / 'XW_klock.patch'
    alone, n = check(base, klock)
    cores, _ = check(base, C.PATCH)
    both, _ = check(cores, klock)
    assert 'getenv("LARECOMP_KLOCK_FAST")' in alone.decode('utf-8')
    print(json.dumps({'self_check': 'ok', 'hunks': n, 'alone_sha256': M.h(alone), 'after_cores_sha256': M.h(both)}))


if __name__ == '__main__':
    main()
