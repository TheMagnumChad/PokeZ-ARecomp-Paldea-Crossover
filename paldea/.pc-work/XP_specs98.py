"""XP round 23: stage-2 proof pair (lifted pool, all scenery, LOG_VAMM), clones of vhn-122r (teaser on base vhn-g-9787c544e2)
+ vy25 scenery 'all' + vq-wh-pc 'pc6g' (85vp's lift) + LARECOMP_APP_MEMORY_MB=6144. Host placeholder: za-mh-80 (the label
carrying XP_pc_mem2). Not queued.
  98va  after:  stage-2 default (lifted -> pool counted as used)
  98vb  before: LARECOMP_PHYS_ACCOUNT=0 (today's accounting) - needs that key allowlisted (VQ base refresh)
Usage: XP_specs98.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
ADD = ['vy25-scenery/vy25-variants.json|all', 'vq-wh-pc/vq-wh-pc.json|pc6g']
ENV = {'LARECOMP_LOG_VAMM': '1', 'LARECOMP_LOG_XFB_READS': '1', 'LARECOMP_APP_MEMORY_MB': '6144', 'VP_TEST_HOST': 'za-mh-80'}
print(clone('122r', '98va', 'XP 98va: stage 2 AFTER - all scenery, pc6g lift (6144), LOG_VAMM: every MapPhysicalMemory inside the '
            'pool, one LimitReached, no 4 MB pieces elsewhere; LOG_XFB_READS: no outside sessions. Host za-mh-80 (placeholder).',
            add=ADD, env=ENV))
print(clone('122r', '98vb', 'XP 98vb: stage 2 BEFORE - as 98va with LARECOMP_PHYS_ACCOUNT=0 (today\'s accounting): expect 4 MB '
            'pieces outside the pool in LOG_VAMM. Host za-mh-80 (placeholder).', add=ADD, env={**ENV, 'LARECOMP_PHYS_ACCOUNT': '0'}))
