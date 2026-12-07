"""XF: Driver offer before/after the opening's real end (SX/W1 d9 talk route: fresh Continue in the Academy,
walk to the Driver, A). Needs the merged host with XF_merge.md applied (the lead assigns the label).
  before: LARECOMP_XF_SET_0300 unset  -> FSYS_UI_SCHOOLMAP_COMMON_0300 false -> no trip offer
  after:  LARECOMP_XF_SET_0300=1      -> host writes the flag as common_0300 does; Academy settle derives the gate
usage: XF_trip.py before|after [plan]"""
import sys


MODE = sys.argv[1] if len(sys.argv) > 1 else ''
if MODE not in ('before', 'after'):
    raise SystemExit(__doc__)

import W1_d9 as d9  # noqa: E402

d9.RUN = f'cl-xf-{MODE}'
d9.EXPECTED = dict(d9.EXPECTED, label=d9.RUN)
if MODE == 'after':
    orig = d9.d7.unpause.flags
    d9.d7.unpause.flags = lambda m: orig(m) | {'LARECOMP_XF_SET_0300': '1'}
sys.argv = [sys.argv[0]] + sys.argv[2:]
if sys.argv[1:] == ['plan']:
    with d9.selection():
        d9.d7.write_plan()
else:
    d9.main()
