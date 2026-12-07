r"""XP: checks the packaging helper's mh-79 -> mh-79b -> mh-80 -> mh-81 patch lists against XP_vx_reconcile.md: XP's
patches in reconcile order inside each list, every list applying in sequence on mh-78's text (mh-74 + XP 1-3 +
XW_hfr_stage0; main.c taken as mh-74's, enough for XW_gamebuild_fast's one main.c hunk), strip back exactly.
Usage: XP_mh80_81_check.py --self-test"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XP_vx_reconcile as R
import MH_mh79_pcmem as L79
import MH_mh80_present as L80
import MH_mh81_trace as L81

if __name__ == '__main__':
    assert sys.argv[1:] == ['--self-test'], __doc__
    want = {lab: [p[:-6] for l, _, p in R.ORDER if l == lab and p.startswith('XP_')] for lab in ('mh-79', 'mh-80', 'mh-81')}
    got = {'mh-79': L79.PATCHES, 'mh-80': L80.PATCHES, 'mh-81': L81.XP_POST}
    for lab in want:
        mine = [p for p in got[lab] if p.startswith('XP_')]
        print(lab, 'XP order', 'MATCHES' if mine == want[lab] else f'DIFFERS {mine} vs {want[lab]}',
              '| others:', [p for p in got[lab] if not p.startswith('XP_')])
    import MH_build as M
    with M.quiet():
        _, merged, _ = M.prepared('mh-74')
    units = dict(merged)
    for u in (R.OS_UNIT, 'runtime/kernel.c', 'runtime/nvn/rqueue.c', 'runtime/nvn/objects.c', 'runtime/hle/framepace.c',
              'runtime/hle/vi.c', 'runtime/nvn/vulkan/device.c', 'runtime/gamebuild.c'):
        units.setdefault(u, (R.HOST / u).read_bytes())
    base = R.run(units, [(0, 0, p) for p in ('XP_cbuf_at_submit2.patch', 'XP_xfb_heap.patch', 'XP_xfb_reads.patch', 'XW_hfr_stage0.patch')])
    seq = [(0, 0, p + '.patch') for p in [*L79.PATCHES, 'XW_gamebuild_fast', *L80.PATCHES, *L81.XP_POST]]
    end = R.run(base, seq)
    back = dict(end)
    for _, _, p in reversed(seq):
        for u, h in R.edits(p).items():
            back[u] = R.PE.apply(back[u], h, p, reverse=True)
    assert back == base, 'does not strip back'
    print('OK: mh-79 + mh-79b + mh-80 + mh-81 (XP post) lists apply in sequence on mh-78 text and strip back exactly;',
          len(seq), 'patches')
