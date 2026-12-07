"""XW: self-check of XW_gamebuild_giant.patch on host HEAD runtime/gamebuild.c (static): unique anchors, exact strip, no
new externals, no new definition conflicts / use-before-declaration (MH_cscan), string literals close on their line.
"""
import json

import XW_hfr_check as H

M = H.M
UNIT = 'runtime/gamebuild.c'
SHA = '15ec1f0c5ce3c17cdaf20b4e4537ae8bebea4060bafc9cf936c7be58e15061e8'  # (host HEAD, LF)


def main():
    raw = (M.clock.REPO / UNIT).read_bytes()
    sha = M.h(M.lf(raw))
    assert SHA in (None, sha), f'{UNIT} changed since pinned: {sha}'
    H.COMPOSED = (*H.COMPOSED, UNIT)
    hunks = H.read_edits((H.HERE / 'XW_gamebuild_giant.patch').read_bytes())[UNIT]
    cooked = H.apply(raw, hunks)
    assert H.apply(cooked, hunks, reverse=True) == raw, 'no exact strip'
    r, c = raw.decode('utf-8'), cooked.decode('utf-8')
    added = set(c.splitlines()) - set(r.splitlines())
    assert not M.exported(added), M.exported(added)
    assert all(H.literals_close(ln) for ln in added)
    before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
    assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], 'definition conflict'
    known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
    order = [(e.kind, e.name, e.line) for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known]
    assert not order, order[:3]
    assert '#define GIANT_INSNS 0' in c and 'giants=%ld' in c and c.index('static long giant_limit') < c.index('giant_limit(),')
    print(json.dumps({'self_check': 'ok', 'unit_sha256': sha, 'hunks': len(hunks), 'merged_sha256': M.h(cooked)}))


if __name__ == '__main__':
    main()
