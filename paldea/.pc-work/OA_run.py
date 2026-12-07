"""OA: za-mh-28 (sv-camera) runner for the OA SV house (OA_house.py layer instead of KL's KA_bedroom).

KL_run.py is the mh-28 capture runner (svc_host block, W7 arrival, log checks). It hard-codes the KA_bedroom layer; this
wrapper swaps that one entry in its LAYERS dict (same object plan_rules/check/runner read) and delegates everything.
usage: OA_run.py <plan.json>            lead slot
       OA_run.py --check <plan.json>    static: plan rules, label, KL build check, merge/host state. No game.
OA_LIGHT (wd|we) in the spec env picks the oa-house stage, as for OA_house.py.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import KL_run  # noqa: E402

KL_run.LAYERS['w6c_ingredient'] = 'OA_house'

if __name__ == '__main__':
    sys.exit(KL_run.main(sys.argv[1:]))
