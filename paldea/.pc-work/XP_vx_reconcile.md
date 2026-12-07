# XP / VX reconcile for mh-79 / mh-80 / mh-81 (round 28; the file to apply from)
Proof: `python .pc-work/XP_vx_reconcile.py --self-test`.
- It applies every patch below, in this order, to mh-78's text (mh-74 + XP 1-3 + XW_hfr_stage0; mh-76 / mh-77 change
  only runtime/main.c, per VX's modules) and strips back byte for byte. It also tries the other in-label orders.
- Result: OK.

## Read this first: what VX's build patches actually contain (files on disk, 2026-12-04)
- MH_mh79_build.patch -> MH_mh79_pcmem.py:
  - mh-79 = **mh-77** + XP_pc_mem1 (patch 4) + MH_mh79_mark.patch (pc8g marker, kernel.c);
  - it does NOT carry XP patches 5-8, and no list census / cv-sidecar / wh-memory fopen module.
  - Base: mh-77, not mh-75. That is fine: mh-75 = XP 1-3 is inside it via mh-78 -> mh-76 -> mh-77.
- MH_mh80_build.patch -> MH_mh80_present.py: mh-80 = mh-79 + XW_present + XW_ui_gate + XW_cores. No XP 9-15.
- MH_mh81_build.patch -> MH_mh81_trace.py: mh-81 = mh-80 + wild-cap + wwise-trace + xg-travel (main.c modules). No XP
  16-17.
- So as written, VX's labels would build WITHOUT patches 5-17. The fix is to add XP's patch files to each PostEdit list,
  in the order below.

## The single order (each label on the previous one)
| Label | # | Patch (sha256 prefix) | Units |
|---|---|---|---|
| mh-79 | 4 | XP_pc_mem1 f1ff62b4 | exec.c, kernel.c |
| | VX | MH_mh79_mark d865ce3d | kernel.c (anchors on patch 4's text: must come after it) |
| | 5-8 | XP_set_ways a460c3cd, XP_compute_slots a606d062, XP_translate_memo c3b49249, XP_compute_mirror 92eed1b4 | exec.c |
| mh-80 | XW | XW_present c5d7613a, XW_ui_gate efe3312a, XW_cores c104347d | framepace.c, device.c, objects.c; kernel.c (cores) |
| | 9-15 | XP_pc_mem2 ac24cf37, XP_pc_caps 7e4c3c90, XP_xfb_defer_log 66742c3e, XP_xfb_defer e8eec3b3, XP_overlap_safe 95cfc376, XP_prof_pre 24250f9a, XP_prof_pass 6d5ab7e1 | kernel.c (9), exec.c (10-15) |
| mh-81 | VX | wild-cap, wwise-trace, xg-travel (composed modules) | main.c only |
| | 16-17 | XP_vc_merge 2cc874f0, XP_dynres c0d07655 | exec.c; output_scale.c (NEW unit) |

## Unit union per label, and what both sides touch
- mh-79: exec.c, kernel.c. Shared unit: kernel.c (patch 4 + VX mark). Order forced: 4 before the mark. "VX first"
  FAILS (the mark's anchor is patch 4's text); "XP first" = the same result.
- mh-80: device.c, exec.c, framepace.c, kernel.c, objects.c. Shared unit: kernel.c (XW_cores + patch 9), disjoint
  text. Either order applies with an identical result.
- mh-81: main.c (VX), exec.c, output_scale.c (XP). Nothing shared.
- Nothing in VX's / XW's patches fails to apply after mine in the order above.

## What VX has to add (static edits to VX's own modules; not done by XP)
- MH_mh79_pcmem.py: patches = [XP_pc_mem1, MH_mh79_mark, XP_set_ways, XP_compute_slots, XP_translate_memo,
  XP_compute_mirror].
  - Its switches tuple: LARECOMP_VK_SET_WAYS, _VK_COMPUTE_COPY, _VK_GFAST_MB, _VK_PM_WAYS, _VK_COMPUTE_MIRROR,
    _VK_COMPUTE_MIRROR_MB (PostEdit checks each one is read).
  - Its sources: the XP_*.py generators.
  - The audit() asserts still hold.
- MH_mh80_present.py: append XP_pc_mem2 .. XP_prof_pass (7 files) after XW_cores.
  - Switches: LARECOMP_PHYS_ACCOUNT, _VK_PC_CAPS, _LOG_XFB_DEFER, _XFB_DEFER.
- mh-81: MH_mh81_trace is a module composition, not a PostEdit. Add a post step after its prepared() that applies
  XP_vc_merge to exec.c and XP_dynres to output_scale.c, taken as a NEW unit from host HEAD with the sha256 of its LF
  text pinned: 5da98459dfa3a5266a15591679376710f558cfd25956c69c85ef36cd7fd154ae. Same as mh-78's objects.c.
  - Or make it mh-82 = PostEdit('mh-81', ...) with new_units = {output_scale.c: that sha}. This is simpler, and
    MH_postedit already supports it.
- Every retained manifest after mh-79 changes (the exec.c sha), so the self-tests rewrite them.

## Allowlist keys (VH_nemona.host_switches) per label
- mh-79: SET_WAYS, COMPUTE_COPY, GFAST_MB, PM_WAYS, COMPUTE_MIRROR(_MB): present.
- mh-80: PHYS_ACCOUNT, VK_PC_CAPS, LOG_XFB_DEFER, XFB_DEFER: present. XW's HFR_* / CORE_MASK / LOG_THREADS: present.
- mh-81: MISSING LARECOMP_VC_MERGE_PAGES (16..4096), LARECOMP_DYN_TARGET_HZ (30..360), LARECOMP_DYN_FLOOR_LINES
  (240..4320). Also VX's own W5R_ALIVE_CAP / _RADIUS, LOG_WWISE(_EXTRA), XG_TRAVEL_LIST_TRACE if not there.
- Later (if adopted):
  - LARECOMP_DYN_CEIL_LINES (patch 18, XP_dynres_ceil 2c44bedd, after 17);
  - LARECOMP_LOG_LIST_REPEAT (XP_list_repeat 279ff96b, exec.c after 16).
