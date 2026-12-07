r"""XP: checks the packaging helper's mh-79 patch list (MH_mh79_pcmem.PATCHES) against XP_vx_reconcile.md: same order for
XP 4-8 + the VX mark, and every extra patch (XW_list_census) applies after them on mh-78's text and strips back.
Usage: XP_mh79_check.py --self-test"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XP_vx_reconcile as R
import MH_mh79_pcmem as H

if __name__ == '__main__':
    assert sys.argv[1:] == ['--self-test'], __doc__
    mine = [p[:-6] for l, _, p in R.ORDER if l == 'mh-79']
    got = H.PATCHES
    extra = [p for p in got if p not in mine]
    assert [p for p in got if p in mine] == mine, ('order differs', got, mine)
    print('mh-79 list: reconcile order', mine, '+ extra', extra)
    import MH_build as M
    with M.quiet():
        _, merged, _ = M.prepared('mh-74')
    units = dict(merged)
    for u in (R.OS_UNIT, 'runtime/kernel.c', 'runtime/nvn/rqueue.c', 'runtime/nvn/objects.c', 'runtime/hle/framepace.c',
              'runtime/hle/vi.c', 'runtime/nvn/vulkan/device.c'):
        units.setdefault(u, (R.HOST / u).read_bytes())
    base = R.run(units, [(0, 0, p) for p in ('XP_cbuf_at_submit2.patch', 'XP_xfb_heap.patch', 'XP_xfb_reads.patch', 'XW_hfr_stage0.patch')])
    seq = [(0, 0, p + '.patch') for p in got]
    end = R.run(base, seq)
    back = dict(end)
    for _, _, p in reversed(seq):
        for u, h in R.edits(p).items():
            back[u] = R.PE.apply(back[u], h, p, reverse=True)
    assert back == base
    # and the rest of the chain (mh-80 / mh-81 XP + XW patches) still applies after the extra patch
    R.run(end, [o for o in R.ORDER if o[0] != 'mh-79'])
    print('OK: helper mh-79 list applies on mh-78 text, strips back exactly, and mh-80/81 patches still apply after it')
