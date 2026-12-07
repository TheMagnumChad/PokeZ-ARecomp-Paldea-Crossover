"""XP round 26: owed runs, clones of vhn-91f0 (base vhn-g-84f11e411e, pc6gc-full = FULL loading class, VK_PROF). Not queued.
  92xa  mh-75: the 83a2 question - GPU overlap at its default (on), LARECOMP_CBUF_AT_SUBMIT=0, the big lift (6336):
        does overlap + a > 5.9 GB lift boot without v1? (83a2 stopped at boot with v1 on)
  92xb  za-mh-79 defaults (+ LARECOMP_LOG_LISTS=1)        -> forecast 50-65 fps battle median
  92xc  za-mh-79 + LARECOMP_VK_COMPUTE_COPY=0               -> the compute copy's share
  92xd  za-mh-79 + LARECOMP_VK_COMPUTE_MIRROR=0             -> the compute mirror's share
Usage: XP_specs92.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
print(clone('91f0', '92xa', 'XP 92xa: 83a2 question on mh-75 - 91f0 with GPU overlap at its default (on) and LARECOMP_CBUF_AT_SUBMIT=0, '
            'lift 6336 (FULL class). Boots and plays = 83a2 stop was v1; stops = overlap + big lift.',
            env={'LARECOMP_GPU_OVERLAP': None, 'LARECOMP_CBUF_AT_SUBMIT': '0'}))
M79 = {'VP_TEST_HOST': 'za-mh-79', 'LARECOMP_LOG_LISTS': '1'}
for lab, extra, why in (('92xb', {}, 'mh-79 defaults (compute copy + mirror + set_ways + memo on): forecast 50-65 fps battle median; '
                                     'falsified by cs 744d562500 >= 6 ms or median < 48'),
                        ('92xc', {'LARECOMP_VK_COMPUTE_COPY': '0'}, 'mh-79 with compute copies off: their share'),
                        ('92xd', {'LARECOMP_VK_COMPUTE_MIRROR': '0'}, 'mh-79 with the compute-output mirror off: its share')):
    print(clone('91f0', lab, f'XP {lab}: {why}. Host za-mh-79 (placeholder until built). FULL class (pc6gc-full), VK_PROF, LOG_LISTS.',
                env={**M79, **extra}))
