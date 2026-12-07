"""XP round 29: proof specs for XP_proof_table.md (clones of vhn-91f0: FULL class, lift 6336, VK_PROF, overlap 0). Not queued.
  92xg  za-mh-80 + LARECOMP_VK_PC_CAPS=1                           (patch 10)
  92xh  za-mh-80, GPU overlap at its default (on)                  (patch 13: v2 level 2 + 64 KB ranges under overlap)
  92xj  za-mh-81 defaults                                          (16 / 17 off: = mh-80; the mh-81 baseline)
  92xk  za-mh-81 + LARECOMP_VC_MERGE_PAGES=256                     (patch 16 A/B vs 92xj)
  92xl  za-mh-82 (placeholder: mh-81 + XP_list_repeat + XP_depth_census) + both logs   (census patches 19 / 20)
Usage: XP_specs100.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
H80, H81 = {'VP_TEST_HOST': 'za-mh-80'}, {'VP_TEST_HOST': 'za-mh-81'}
for lab, env, why in (
        ('92xg', {**H80, 'LARECOMP_VK_PC_CAPS': '1'}, 'patch 10 pc_caps on (VC 2 GB, ranges x4, GFAST 256, CM 512): median >= 92xe and no device-memory failure'),
        ('92xh', {**H80, 'LARECOMP_GPU_OVERLAP': None}, 'patch 13 overlap_safe: overlap on at its default; median 70-90, no planes, VK_PROF sets below 92xe'),
        ('92xj', H81, 'mh-81 defaults: = mh-80 (92xe) +/- 2 fps'),
        ('92xk', {**H81, 'LARECOMP_VC_MERGE_PAGES': '256'}, 'patch 16 A/B: vcache queries per frame and their ms below 92xj, fps not lower'),
        ('92xl', {'VP_TEST_HOST': 'za-mh-82', 'LARECOMP_LOG_LIST_REPEAT': '1', 'LARECOMP_LOG_DEPTH_CENSUS': '1'},
         'census: [lrep] repeat share (forecast D1/D < 0.2) and [dcen] depth-only draws by vertex program')):
    print(clone('91f0', lab, f'XP {lab}: {why}. Host placeholder until built. 91f0 setup (FULL class, lift 6336, VK_PROF).', env=env))
