"""XW: self-check of XW_prepare.patch and XW_layer_index.patch (static). tools/crossover.py on host HEAD: unique anchors,
exact strip, parses, prepare() before main(), the patched module compiles. runtime/main.c on top of
XW_gamebuild_fast.patch and WG2_fs_index.c (.pc-work): unique anchors, exact strip, no new externals, no new definition
conflicts / use-before-declaration (MH_cscan), string literals close on their line. Then XW_layer_index.py's self-test
(writes and reads back an index on a temp tree, D:/Games/Paldea/temp/xw/li-selftest, removed after).
  XW_prepare_check.py
"""
import ast
import json
import subprocess
import sys

import XW_hfr_check as H

M = H.M
CROSS, MAIN, WG2 = 'tools/crossover.py', 'runtime/main.c', 'WG2_fs_index.c'


def c_unit(name, base, hunks):
    cooked = H.apply(base, hunks)
    assert H.apply(cooked, hunks, reverse=True) == base, f'{name}: no exact strip'
    r, c = base.decode('utf-8'), cooked.decode('utf-8')
    added = set(c.splitlines()) - set(r.splitlines())
    assert not M.exported(added), f'{name}: new externals'
    assert all(H.literals_close(ln) for ln in added), f'{name}: open string literal'
    before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
    assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], f'{name}: conflict'
    known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
    assert not [e for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known], f'{name}: use ahead of declaration'
    return {'base_sha256': M.h(base), 'hunks': len(hunks)}


def main():
    import XW_gamebuild_tier_check as T
    H.COMPOSED = (*H.COMPOSED, CROSS, MAIN, WG2, *T.A_UNITS)
    out = {}
    edits = H.read_edits((H.HERE / 'XW_prepare.patch').read_bytes())
    assert set(edits) == {CROSS, MAIN}
    raw = M.lf((M.clock.REPO / CROSS).read_bytes())
    cooked = H.apply(raw, edits[CROSS])
    assert H.apply(cooked, edits[CROSS], reverse=True) == raw, 'crossover.py: no exact strip'
    tree = ast.parse(cooked.decode('utf-8'))
    names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert names.index('prepare') < names.index('main')
    compile(cooked, CROSS, 'exec')
    out[CROSS] = {'head_sha256': M.h(raw), 'hunks': len(edits[CROSS])}
    main_c = M.lf((M.clock.REPO / MAIN).read_bytes())
    main_c = H.apply(main_c, H.read_edits((H.HERE / 'XW_gamebuild_fast.patch').read_bytes())[MAIN])
    out[MAIN] = c_unit(MAIN, main_c, edits[MAIN])
    wedits = H.read_edits((H.HERE / 'XW_layer_index.patch').read_bytes())
    assert set(wedits) == {WG2}
    out[WG2] = c_unit(WG2, M.lf((H.HERE / WG2).read_bytes()), wedits[WG2])
    st = subprocess.run([sys.executable, '-B', str(H.HERE / 'XW_layer_index.py'), 'check'], capture_output=True, text=True)
    assert st.returncode == 0 and '"ok"' in st.stdout, st.stderr[-400:]
    out['layer_index_selftest'] = json.loads(st.stdout)
    print(json.dumps({'self_check': 'ok', **out}, indent=1))


if __name__ == '__main__':
    main()
