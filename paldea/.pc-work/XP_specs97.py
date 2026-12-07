"""XP round 19: measure-first specs (clones of vhn-90h, base vhn-g-fc7562ebc9, VP_TEST_HOST=za-mh-75), each with
LARECOMP_VK_PROF=1 and VH_PROFILE over the battle. Not queued.
  97x0 control (as 90h + VK_PROF)                                   -> baseline [gpuprof] rows / VK_PROF split
  97xa LARECOMP_GFAST_ALL=1 (copy every bound storage slot)          -> do the culling rows drop?
  97xd LARECOMP_GPU_OVERLAP=1 + LARECOMP_CBUF_AT_SUBMIT=1 + LARECOMP_LOG_CBUF_AT_SUBMIT=1 + LARECOMP_CAS_RING=1
                                                                    -> fps / wait share with CPU and GPU overlapped
Not possible on this base (not allowlisted; VQ base refresh): LARECOMP_VK_GMEM_FAST=0 (no copies),
LARECOMP_VK_GMEM_MIRROR=1 (guest memory in video memory). Usage: XP_specs97.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
P = {'LARECOMP_VK_PROF': '1', 'VH_PROFILE': '12400:13800'}
for lab, extra, why in (
        ('97x0', {}, 'control: 90h + LARECOMP_VK_PROF=1 over the battle'),
        ('97xa', {'LARECOMP_GFAST_ALL': '1'}, 'GFAST_ALL=1: every bound storage slot copied to video memory for dispatches'),
        ('97xd', {'LARECOMP_GPU_OVERLAP': '1', 'LARECOMP_CBUF_AT_SUBMIT': '1', 'LARECOMP_LOG_CBUF_AT_SUBMIT': '1',
                  'LARECOMP_CAS_RING': '1'}, 'overlap ON with copy-at-submit v2 (+ its ring)')):
    print(clone('90h', lab, f'XP {lab}: measure-first (XP_pc_perf.md) - {why}; VK_PROF + VH_PROFILE 12400:13800 over the battle.',
                env={**P, **extra}))
