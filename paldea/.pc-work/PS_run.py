"""PS runner (task PS). Wraps run_unified_za_qa for the city + W6T composite specs (static to write; native = lead's slot only).

    PS_run.py --run <plan.json>

The plan's `w24_sv_ingredient` = {base_key 'ps_ingredient', base_layer 'PS_layer', base {oz, w6t, city}, sv '<W24 -sv stage>'}.
Layers: PS_w24 = W24_sv_layer over PS_layer (DY city-02 over CE doors-01, then the W6T tf22 stack and OZ delta over that world, then
Penny's city-root links), then the six-table row merge. Before the QA run it requires DY's own gates: the ci-mesa-a01 and ce-mesa-south-a01 native receipts
(the city has to be proven to load and to cross its gate before a trainer is hung in it). `--no-gates` skips that check
(lead only). The flags below are the tf22 stack every OZ/PM stage was built on; W6T / DI modules read them at import."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_args = sys.argv[1:]
PLAN = Path(_args[_args.index('--run') + 1])
GATES = '--no-gates' not in _args
sys.argv = [sys.argv[0], '--stock', '--tf22', '--doubles', 'skip', '--w12', '03b']
os.environ.setdefault('BX_SV_FIXTURE', '1')
os.environ['W6_TALK'] = 'tf22'

import DY_mesagoza as dy  # noqa: E402
import run_unified_za_qa as qa  # noqa: E402

if GATES:
    dy.gates()
qa.LAYERS['w24_sv_ingredient'] = 'PS_w24'
raise SystemExit(qa.main(PLAN))
