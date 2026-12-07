"""Superseded by MH18_run.py (MH_module_run rules on za-mh-18; the plans carry an fz_host block). Kept as a redirect.
usage: FZ_btl_run.py [--check] <fz-bi.json|fz-sp.json>
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

if __name__ == '__main__':
    import MH18_run
    raise SystemExit(MH18_run.main(sys.argv[1:]))
