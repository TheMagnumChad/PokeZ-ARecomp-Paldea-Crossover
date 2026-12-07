"""XP round 28: the skinning copy-back log run (row 5 of the court ranking). Clone of vhn-91f0 (base vhn-g-84f11e411e,
pc6gc-full = FULL class, VK_PROF, overlap 0 as 91f0 / 92xb) on za-mh-80 (patch 11, XP_xfb_defer_log, is in mh-80).
  92xe  za-mh-80 defaults + LARECOMP_LOG_XFB_DEFER=1 -> "[xfbdefer] last 10 s: N copy-backs, F would-be flushes
        (S sessions each); forced by draw / dispatch / copy / xfb-storage / list end"
Forecast (inf.): ~20 copy-backs a frame; >= 3 sessions per would-be flush (each group of skinned characters is read by
its draws only after all of its sessions); "forced by draw" the main reader. Falsified if sessions per flush < 1.5
(deferral saves < a third of the breaks: patch 12 not worth turning on).
Usage: XP_specs99.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
print(clone('91f0', '92xe', 'XP 92xe: skinning copy-back census on za-mh-80 (LARECOMP_LOG_XFB_DEFER=1, log only). '
            '91f0 setup (FULL class, VK_PROF, overlap 0). Read [xfbdefer] sessions per would-be flush: >= 3 -> run 92xf '
            '(LARECOMP_XFB_DEFER=1); < 1.5 -> drop patch 12. Host za-mh-80 (placeholder until built).',
            env={'VP_TEST_HOST': 'za-mh-80', 'LARECOMP_LOG_XFB_DEFER': '1'}))
print(clone('91f0', '92xf', 'XP 92xf: 92xe + LARECOMP_XFB_DEFER=1 (patch 12 on). Queue only if 92xe shows >= 3 sessions per '
            'would-be flush. Compare battle median fps and [gpuprof] pass count vs 92xe; any character plane / T-pose = stop.',
            env={'VP_TEST_HOST': 'za-mh-80', 'LARECOMP_LOG_XFB_DEFER': '1', 'LARECOMP_XFB_DEFER': '1'}))
