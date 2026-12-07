"""XW: self-check of XW_gamebuild_fast.patch on host HEAD runtime/gamebuild.c + runtime/main.c (static): unique anchors,
exact strip, no new externals, no new definition conflicts / use-before-declaration (MH_cscan), string literals close on
their line, and the four pieces present (level stems, largest-first, compile-times.tsv, the --build-game job rule).
"""
import json

import XW_hfr_check as H

M = H.M
UNITS = ('runtime/gamebuild.c', 'runtime/main.c')
SHA = {'runtime/gamebuild.c': '15ec1f0c5ce3c17cdaf20b4e4537ae8bebea4060bafc9cf936c7be58e15061e8',
       'runtime/main.c': 'c5b098431f58816ba8705f59132e8b18e244263d3affccddd79054a4c698c457'}  # (host HEAD, LF)


def main():
    H.COMPOSED = (*H.COMPOSED, *UNITS)
    edits = H.read_edits((H.HERE / 'XW_gamebuild_fast.patch').read_bytes())
    assert set(edits) == set(UNITS)
    out = {}
    for unit in UNITS:
        raw = M.lf((M.clock.REPO / unit).read_bytes())  # (main.c has mixed line ends; MH composes LF text)
        sha = M.h(raw)
        assert SHA.get(unit) in (None, sha), f'{unit} changed since pinned: {sha}'
        cooked = H.apply(raw, edits[unit])
        assert H.apply(cooked, edits[unit], reverse=True) == raw, f'{unit}: no exact strip'
        r, c = raw.decode('utf-8'), cooked.decode('utf-8')
        added = set(c.splitlines()) - set(r.splitlines())
        assert not M.exported(added), M.exported(added)
        assert all(H.literals_close(ln) for ln in added), [ln for ln in added if not H.literals_close(ln)][:2]
        before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
        assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], f'{unit}: definition conflict'
        known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
        order = [(e.kind, e.name, e.line) for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known]
        assert not order, (unit, order[:3])
        out[unit] = {'unit_sha256': sha, 'hunks': len(edits[unit]), 'merged_sha256': M.h(cooked)}
        if unit.endswith('gamebuild.c'):
            assert 'cold_giant' not in c and c.index('static int giant_level') < c.index('u->level = giant_level(src)')
            assert '"%s_o%d"' in c and 'compile-times.tsv' in c and 'units.u[best] = swap;' in c
        else:
            assert 'SDL_GetSystemRAM() / 1024' in c and '{.jobs = 4}' not in c
    print(json.dumps({'self_check': 'ok', 'units': out}, indent=1))


if __name__ == '__main__':
    main()
