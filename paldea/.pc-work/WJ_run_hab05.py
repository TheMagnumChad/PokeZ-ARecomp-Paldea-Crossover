"""WJ r24: twin of WJ_run_hab.py (unchanged, imported) mounting wj-habitat-time-05 (distribution bin + habitat bank,
Perrserker/Sneasler lines from SV-Compass's own habitat data) and registering seed wj-dex-seen-04 (WJ_seed04.py).
Usage: WJ_run_hab05.py <plan.json> [check]
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WJ_seed04  # noqa: E402,F401  (registers wj-dex-seen-04 in WJ_seed.SEEDS)
import WJ_run_hab as h  # noqa: E402

h.BIN_STAGE = h.BANK_STAGE = 'wj-habitat-time-05'

if __name__ == '__main__':
    import MH_module_run
    MH_module_run.log_checks = h.log_checks
    if sys.argv[2:] == ['check']:
        h.WJ_run.check(sys.argv[1])
    else:
        p, = sys.argv[1:]
        raise SystemExit(h.WJ_run.run(p))
