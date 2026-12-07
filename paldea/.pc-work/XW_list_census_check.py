"""XW: self-check of XW_list_census.patch in its stated order (static, no compiler):
mh-74 composed exec.c (D:/Games/Paldea/temp/xw/exec.c, verified against MH_mh-74-manifest.json) -> XP_pc_mem1.chain
(cbuf_at_submit2, xfb_heap, xfb_reads) -> XP_pc_mem1.patch -> XP_set_ways.patch -> XW_list_census.patch.
Unique anchors, exact strip, no new externals, no new definition conflicts / use-before-declaration (MH_cscan), string
literals close on their line, the switch is read; and none of the mh-78 / mh-80 chain patches touches exec.c.
"""
import json
from pathlib import Path

import XW_hfr_check as H
import XP_cbuf_at_submit2 as V
import XP_pc_mem1 as P

M = H.M
EXEC = 'runtime/nvn/vulkan/exec.c'
TEXT = Path('D:/Games/Paldea/temp/xw/exec.c')
CHAIN80 = ('XW_hfr_stage0.patch', 'XW_present.patch', 'XW_ui_gate.patch', 'XW_cores.patch', 'XW_klock.patch')


def main():
    raw = TEXT.read_bytes()
    man = json.loads((H.HERE / 'MH_mh-74-manifest.json').read_bytes())
    assert M.h(raw) == man['units'][EXEC]['merged_sha256'], 'exec.c is not mh-74 built text'
    base = P.chain(raw)
    for p in ('XP_pc_mem1.patch', 'XP_set_ways.patch'):
        base = V.apply(base, V.read_edits((H.HERE / p).read_text(encoding='utf-8'))[EXEC])
    for p in CHAIN80:
        assert f'--- a/{EXEC}' not in (H.HERE / p).read_text(encoding='utf-8'), f'{p} touches exec.c'
    H.COMPOSED = (*H.COMPOSED, EXEC)
    hunks = H.read_edits((H.HERE / 'XW_list_census.patch').read_bytes())[EXEC]
    cooked = H.apply(base, hunks)
    assert H.apply(cooked, hunks, reverse=True) == base, 'no exact strip'
    r, c = base.decode('utf-8'), cooked.decode('utf-8')
    added = set(c.splitlines()) - set(r.splitlines())
    assert not M.exported(added), M.exported(added)
    assert all(H.literals_close(ln) for ln in added), [ln for ln in added if not H.literals_close(ln)][:2]
    before, after = M.cscan.conflicts(M.cscan.scan(r)), M.cscan.conflicts(M.cscan.scan(c))
    assert not [k for k, rows in after.items() if len(before.get(k, ())) < len(rows)], 'definition conflict'
    known = {(e.kind, e.name) for e in M.cscan.order_errors(r)}
    order = [(e.kind, e.name, e.line) for e in M.cscan.order_errors(c) if (e.kind, e.name) not in known]
    assert not order, order[:3]
    assert c.count('ENV("LARECOMP_LOG_LISTS")') == 1 and c.index('static void list_census(') < c.index('list_census(handle, dt)')
    mh75 = json.loads((H.HERE / 'MH_mh-75-manifest.json').read_bytes())['units'][EXEC]['merged_sha256']
    print(json.dumps({'self_check': 'ok', 'hunks': len(hunks), 'base_is_mh75_exec': M.h(P.chain(raw)) == mh75,
                      'merged_sha256': M.h(cooked)}))


if __name__ == '__main__':
    main()
