"""XW: self-check of XW_rt_helper_a.patch in its stated order (static, no compiler).
exec.c: mh-74 composed (D:/Games/Paldea/temp/xw/exec.c, manifest-verified) -> XP chain -> XP_pc_mem1 -> XP_set_ways ->
XW_list_census -> this. record.c: host repo working tree, LF sha256 pinned below (no label composes it).
Unique anchors, exact strip per unit, new externals exactly the qa_ list, no new definition conflicts / use-before-
declaration (MH_cscan), string literals close on their line, the switch is read, default path unchanged
(rh_exec's first line hands the list to exec_list when the switch is unset).
"""
import json

import XW_hfr_check as H
import XW_list_census_check as LC

M, V, P = H.M, LC.V, LC.P
EXEC, REC = LC.EXEC, 'runtime/nvn/vulkan/record.c'
REC_SHA = 'fcc7015999d6face87091e5205145d9a5a69de00bd99f35333ed8acfc207437d'  # (host HEAD, LF)
EXPORTS = {'qa_rec_segment_begin', 'qa_rec_segment_end', 'qa_rec_segment_joins'}


def checked(unit, base, hunks):
    cooked = H.apply(base, hunks)
    assert H.apply(cooked, hunks, reverse=True) == base, f'{unit}: no exact strip'
    r, c = base.decode('utf-8'), cooked.decode('utf-8')
    added = set(c.splitlines()) - set(r.splitlines())
    assert all(H.literals_close(ln) for ln in added), [ln for ln in added if not H.literals_close(ln)][:2]
    before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
    assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], f'{unit}: definition conflict'
    known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
    order = [(e.kind, e.name, e.line) for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known]
    assert not order, (unit, order[:3])
    return cooked, M.exported(added)


def main():
    raw = LC.TEXT.read_bytes()
    man = json.loads((H.HERE / 'MH_mh-74-manifest.json').read_bytes())
    assert M.h(raw) == man['units'][EXEC]['merged_sha256'], 'exec.c is not mh-74 built text'
    base = P.chain(raw)
    for p in ('XP_pc_mem1.patch', 'XP_set_ways.patch'):
        base = V.apply(base, V.read_edits((H.HERE / p).read_text(encoding='utf-8'))[EXEC])
    H.COMPOSED = (*H.COMPOSED, EXEC, REC)
    base = H.apply(base, H.read_edits((H.HERE / 'XW_list_census.patch').read_bytes())[EXEC])
    rec = (M.clock.REPO / REC).read_bytes()
    sha = M.h(M.lf(rec))
    assert REC_SHA in (None, sha), f'record.c changed since pinned: {sha}'
    edits = H.read_edits((H.HERE / 'XW_rt_helper_a.patch').read_bytes())
    assert set(edits) == {EXEC, REC}
    exec_c, ex1 = checked(EXEC, base, edits[EXEC])
    rec_c, ex2 = checked(REC, rec, edits[REC])
    assert not ex1 and ex2 == EXPORTS, (ex1, ex2)
    e = exec_c.decode('utf-8')
    assert e.count('ENV("LARECOMP_RT_HELPER")') == 1 and 'if (!rh_mode()) { exec_list(handle, 0); return; }' in e
    assert e.index('static bool rh_state_only;') < e.index('static void exec_list(') < e.index('static void rh_exec(')
    print(json.dumps({'self_check': 'ok', 'hunks': {u: len(h) for u, h in edits.items()}, 'record_c_sha256': sha,
                      'exec_merged_sha256': M.h(exec_c), 'record_merged_sha256': M.h(rec_c)}))


if __name__ == '__main__':
    main()
