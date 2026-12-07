"""XW: self-check of XW_gamebuild_tier_mh.patch (A, the label version: no header edits) applied after XW_gamebuild_fast.patch (C), on host HEAD text (LF):
unique anchors, exact strip per file, new externals exactly the qa_ names + plat_proc_low_priority, no new definition
conflicts / use-before-declaration (MH_cscan; C files), string literals close on their line.
"""
import json

import XW_hfr_check as H

M = H.M
C_UNITS = ('runtime/gamebuild.c', 'runtime/main.c')
A_UNITS = ('runtime/build_cache.cpp', 'runtime/gamelib.c', 'runtime/gamebuild.c', 'runtime/main.c',
           'runtime/platform/windows.c')
EXPORTS = {'qa_gamebuild_background', 'qa_gamebuild_background_stop', 'qa_gamelib_loaded_full', 'plat_proc_low_priority'}
SHA = {
    'runtime/gamebuild.h': '42d1ec00315a0d553e8fc67fed5a31e6908f245194bfddc39169da0ca9932ed1',
    'runtime/build_cache.cpp': 'd6ed416e5bab336b05f2cb8e1e5479c66ea0d25c58ea037891e41b06e2f7f4f6',
    'runtime/gamelib.c': '2f64a12d235cd271109d9b1b0b52c2be02ee1df0d2ee63b7dda43e02d4981021',
    'runtime/gamebuild.c': '15ec1f0c5ce3c17cdaf20b4e4537ae8bebea4060bafc9cf936c7be58e15061e8',
    'runtime/main.c': 'c5b098431f58816ba8705f59132e8b18e244263d3affccddd79054a4c698c457',
    'runtime/ui/launcher.mm': '1aeacad7549367e347343866f9b5e0b8a4a38c0178465e986ee6aad98113913e',
    'runtime/platform.h': '71d187602ba6342ddce2e491fc7bd77e4a863e425f1b3819390e91cbc54c2d25',
    'runtime/platform/windows.c': 'e8069ea5a3a9807d330634bc3da3dc287d8d74a39d87edc6ac2b5cf27da57dc8',
    'runtime/platform/linux.c': 'e5fe7211b65f801b0a19def5086bf246aa20823e585f34e05c79c5a8d42f822f',
    'runtime/platform/macos.c': '5c864177b2f8196d38a230bce6627bf82cd3d553b8e5011d25c94585c6cc49b8',
}  # (host HEAD, LF)


def main():
    H.COMPOSED = (*H.COMPOSED, *A_UNITS)
    c_edits = H.read_edits((H.HERE / 'XW_gamebuild_fast.patch').read_bytes())
    a_edits = H.read_edits((H.HERE / 'XW_gamebuild_tier_mh.patch').read_bytes())
    assert set(a_edits) == set(A_UNITS), sorted(set(a_edits) ^ set(A_UNITS))
    found, report = set(), {}
    for unit in A_UNITS:
        raw = M.lf((M.clock.REPO / unit).read_bytes())
        assert SHA.get(unit) in (None, M.h(raw)), f'{unit} changed since pinned: {M.h(raw)}'
        base = H.apply(raw, c_edits[unit]) if unit in C_UNITS else raw
        cooked = H.apply(base, a_edits[unit])
        assert H.apply(cooked, a_edits[unit], reverse=True) == base, f'{unit}: no exact strip'
        r, c = base.decode('utf-8'), cooked.decode('utf-8')
        added = set(c.splitlines()) - set(r.splitlines())
        found |= M.exported({ln for ln in added if not ln.startswith('#')})
        assert all(H.literals_close(ln) for ln in added), (unit, [ln for ln in added if not H.literals_close(ln)][:2])
        if unit.endswith('.c'):
            before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
            assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], f'{unit}: conflict'
            known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
            order = [(e.kind, e.name, e.line) for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known]
            assert not order, (unit, order[:3])
        report[unit] = {'head_sha256': M.h(raw), 'hunks': len(a_edits[unit])}
    assert found <= EXPORTS | {'GameBuildOpts'}, sorted(found)
    assert not any(u.endswith(('.h', '.mm')) or 'linux' in u or 'macos' in u for u in a_edits), 'label carries .c/.cpp only'
    print(json.dumps({'self_check': 'ok', 'exports': sorted(found), 'units': report}, indent=1))


if __name__ == '__main__':
    main()
