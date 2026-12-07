"""mh-83b = mh-83 + the UR League Points ledger revision (MH_mh83b_lp.patch; vx-starfall-host.md 5).

The Starfall clears PLD_XS_LP_CLEAR1..5 grant 5000 / 6000 / 7000 / 10000 / 20000 LP once each. They are CV-sidecar aliases
(xg-flags-03, mh-83), so the ledger reads them through the sidecar's latched state (cvs_index / cvs_state, composed
earlier in main.c), not through w7_scan_flags. The saved ledger's `credited` field becomes a bitmask: bit 0 =
PLD_TZ_LP_0210 (today's value 1), bits 1-5 = the clears, so every saved ledger loads unchanged; the record layout (16 bytes)
is untouched. Default off as before (LARECOMP_UR_LP); the clears also need LARECOMP_CV_SIDECAR (the sidecar latches them).
The cafe adapter follows as its own label once mh-84's cafe trace has run.
  MH_mh83b_lp.py --self-test
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from MH_postedit import PostEdit  # noqa: E402

P = PostEdit('mh-83', 'mh-83b', [HERE / 'MH_mh83b_lp.patch'], [], (),
             gate_line=lambda M: __import__('MH_mh83_gameplay').gate_line(M), plan_key='lp_83b',
             note='UR League Points: Starfall clears 1-5 through the CV sidecar; credited bitmask (default off)',
             sources=(HERE / 'UR_lp.c', HERE / 'UR_lp_build.py', Path(__file__)))
prepared = P.prepared
self_test = P.self_test

if __name__ == '__main__':
    self_test() if sys.argv[1:] == ['--self-test'] else print(__doc__)
