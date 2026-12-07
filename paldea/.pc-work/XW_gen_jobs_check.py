"""XW: self-check of XW_gen_jobs.patch (static): tools/gen.py on host HEAD (LF) - unique anchors, exact strip, the result
parses (ast) and defines read_bounds / parallel_scan before main; runtime/gamebuild.c after C (XW_gamebuild_fast.patch)
and A (XW_gamebuild_tier.patch) - unique anchors, exact strip, no new externals, no new definition conflicts /
use-before-declaration (MH_cscan), string literals close on their line. Also parses the shipped bounds files' headers.
  XW_gen_jobs_check.py [BOUNDS_DIR]     (default D:/Games/Paldea/temp/xw/bounds)
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

import XW_hfr_check as H

M = H.M
GEN, GB = 'tools/gen.py', 'runtime/gamebuild.c'
SHA = {'tools/gen.py': '71291a9dee7e6c26618ff71a355d7913b4fdbed11104f0048283e26a2d95d0f7',
       'runtime/gamebuild.c': '15ec1f0c5ce3c17cdaf20b4e4537ae8bebea4060bafc9cf936c7be58e15061e8'}  # (host HEAD, LF)


def main(argv):
    import XW_gamebuild_tier_check as T  # (the earlier patches touch more files: accept all of them)
    H.COMPOSED = (*H.COMPOSED, GEN, *T.A_UNITS)
    edits = H.read_edits((H.HERE / 'XW_gen_jobs.patch').read_bytes())
    assert set(edits) == {GEN, GB}
    out = {}
    raw = M.lf((M.clock.REPO / GEN).read_bytes())
    assert SHA.get(GEN) in (None, M.h(raw)), f'{GEN} changed since pinned: {M.h(raw)}'
    gen = H.apply(raw, edits[GEN])
    assert H.apply(gen, edits[GEN], reverse=True) == raw, 'gen.py: no exact strip'
    tree = ast.parse(gen.decode('utf-8'))
    names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert names.index('read_bounds') < names.index('main') and names.index('parallel_scan') < names.index('main')
    out[GEN] = {'head_sha256': M.h(raw), 'hunks': len(edits[GEN])}
    graw = M.lf((M.clock.REPO / GB).read_bytes())
    assert SHA.get(GB) in (None, M.h(graw)), f'{GB} changed since pinned: {M.h(graw)}'
    base = graw
    for p in ('XW_gamebuild_fast.patch', 'XW_gamebuild_tier.patch'):
        base = H.apply(base, H.read_edits((H.HERE / p).read_bytes())[GB])
    cooked = H.apply(base, edits[GB])
    assert H.apply(cooked, edits[GB], reverse=True) == base, 'gamebuild.c: no exact strip'
    r, c = base.decode('utf-8'), cooked.decode('utf-8')
    added = set(c.splitlines()) - set(r.splitlines())
    assert not M.exported(added) and all(H.literals_close(ln) for ln in added)
    before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
    assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], 'conflict'
    known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
    assert not [e for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known], 'use ahead of declaration'
    out[GB] = {'head_sha256': M.h(graw), 'hunks': len(edits[GB])}
    bdir = Path(argv[0] if argv else 'D:/Games/Paldea/temp/xw/bounds')
    for mod in ('main', 'sdk'):  # (the same checks read_bounds makes)
        lines = (bdir / f'zabounds-{mod}.txt').read_text(encoding='ascii')
        head, body = lines.split('\n', 1)[0].split(), lines.split('\n', 1)[1]
        assert head[0] == 'ZABND1' and head[2] == mod and int(head[3]) == len(body.split()) and \
            hashlib.sha256(body.encode()).hexdigest() == head[4], mod
        out[f'zabounds-{mod}'] = {'build': head[1], 'starts': int(head[3])}
    print(json.dumps({'self_check': 'ok', **out}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
