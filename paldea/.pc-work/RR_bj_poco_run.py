"""BJ Poco rerun under a fresh label (bj-poco-r02) after the W4V p1_wrld restore.

Wraps BJ_poco_run.py unchanged: only its hardcoded LABEL is swapped, so the used run directory bj-poco-r01 is never
touched. The BJ stage pins W4 manifest a106be... (the current p1_wrld manifest; the W4V restore does not change it),
so no pin changes are needed.

  RR_bj_poco_run.py --check RR_bj-poco-r02.json   static preflight (stage seal, W4 root patches, travel tables)
  RR_bj_poco_run.py --run   RR_bj-poco-r02.json   lead slot only (hidden, muted, private save copy)
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import BJ_poco_run  # noqa: E402  (same module object the QA runner imports for the bj_poco_ingredient layer)

BJ_poco_run.LABEL = 'bj-poco-r02'

if __name__ == '__main__':
    raise SystemExit(BJ_poco_run.main())
