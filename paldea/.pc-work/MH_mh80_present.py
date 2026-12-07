"""mh-80 = mh-79b + XW's HFR presentation (XW_present.patch) + UI tick gate (XW_ui_gate.patch) + core count (XW_cores.patch).
All switches default off. Then XP patches 9-15 (XP_apply_order.md): pc_mem2 (kernel.c; on when lifted,
LARECOMP_PHYS_ACCOUNT=0 restores), pc_caps / xfb_defer_log / xfb_defer (off), overlap_safe (on only with GPU overlap on
and LARECOMP_CBUF_AT_SUBMIT unset), prof_pre / prof_pass (VK_PROF only). kernel.c: XW_cores + XW_klock (LARECOMP_KLOCK_FAST, off) + 9, disjoint text.

On mh-79, not straight on mh-78: XW touches framepace.c / objects.c / device.c only, which mh-76/77/79 do not, so the
anchors (XW_present_check.py: mh-78 HFR text) hold and one shared build carries everything.
  switches  LARECOMP_HFR_PRESENT (device.c), LARECOMP_HFR_PACE / HFR_MIN / HFR_FALLBACK, LARECOMP_HFR_TICK_GATE (framepace.c)
            LARECOMP_CORE_MASK (hex 0x7..0xFFFF; unset = 0xF as before), LARECOMP_LOG_THREADS (kernel.c; XW_cores_check.py)
  external  qa_hfr_vsync_gate (private, relink-excluded)
VH: XW_vh_switches.patch adds these to VH_nemona.host_switches(); that is VQ's frozen VH base, not this label.
  MH_mh80_present.py --self-test
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from MH_postedit import PostEdit  # noqa: E402

SWITCHES = ('LARECOMP_HFR_PRESENT', 'LARECOMP_HFR_PACE', 'LARECOMP_HFR_MIN', 'LARECOMP_HFR_FALLBACK', 'LARECOMP_HFR_TICK_GATE',
            'LARECOMP_CORE_MASK', 'LARECOMP_LOG_THREADS', 'LARECOMP_KLOCK_FAST',
            'LARECOMP_PHYS_ACCOUNT', 'LARECOMP_VK_PC_CAPS', 'LARECOMP_LOG_XFB_DEFER', 'LARECOMP_XFB_DEFER')
PATCHES = ['MH_mh80_xa_hfr', 'XW_present', 'XW_ui_gate', 'XW_cores', 'XW_klock', 'XP_pc_mem2', 'XP_pc_caps', 'XP_xfb_defer_log', 'XP_xfb_defer',
           'XP_overlap_safe', 'XP_prof_pre', 'XP_prof_pass']
P = PostEdit('mh-79b', 'mh-80', [HERE / f'{n}.patch' for n in PATCHES], ['qa_hfr_vsync_gate'], SWITCHES,
             public=['rt_za_hfr_f60', 'rt_za_hfr_frame_inc'],
             gate_line=lambda M: M.LINEAR_GATES['mh-76'], plan_key='hfr_present',
             note='XA HFR fix 1 (framepace.c; acts only under LARECOMP_HFR) + XW HFR presentation + UI tick gate + core mask (off) + XP 9-15',
             sources=(HERE / 'XW_present_check.py', HERE / 'XW_cores_check.py', HERE / 'XW_klock_check.py',
                      *(HERE / f'{n}.py' for n in PATCHES if n.startswith('XP_') and (HERE / f'{n}.py').exists()),
                      HERE / 'XP_apply_order.py', HERE / 'XP_vx_reconcile.py', HERE / 'XA_hfr_fix1.patch',
                      HERE / 'XA_hfr_fix1_check.py', Path(__file__)))
prepared = P.prepared
self_test = P.self_test

if __name__ == '__main__':
    self_test() if sys.argv[1:] == ['--self-test'] else print(__doc__)
