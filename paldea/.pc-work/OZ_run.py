"""OZ runner. Wraps run_unified_za_qa for the OZ specs (static to write, native to run: lead's slot only).

    OZ_run.py --mode w6t|ek5|pg --run <plan.json>

  w6t  Arven / Penny / W6C Nemona: plan has w24_sv_ingredient {base_key 'oz_ingredient', base_layer 'OZ_layer', ...}
  ek5  EK5 opening Nemona: w24_sv_ingredient wraps the w6c_ingredient of lf-ek5-a (EK5_run layer)
  pg   PG badge Nemona: W25_run.run with PG_progression.mount (ET_replay's course-leg pattern, tf22 ET root), W16 over
       the W12 forms (EY_replay)
The flags below are the tf22 stack every OZ stage was built on; W6T / EK5 modules read them at import."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_args = sys.argv[1:]
MODE = _args[_args.index('--mode') + 1]
PLAN = Path(_args[_args.index('--run') + 1])
sys.argv = [sys.argv[0], '--stock', '--tf22', '--doubles', 'skip', '--w12', '03b']
os.environ.setdefault('BX_SV_FIXTURE', '1')
os.environ['W6_TALK'] = 'tf22'

if MODE == 'pg':
    import DI_form_slots
    import W16_mount
    _forms = DI_form_slots.mount

    def _with_behavior(data, *a, **k):
        report = _forms(data, *a, **k)
        W16_mount.mount(data)
        return report
    DI_form_slots.mount = _with_behavior
    import PG_progression as pg
    os.environ['PG_ET_ROOT'] = str(pg.w.PRIVATE / 'chatgpt/ET/r1-tf22')
    pg.W25_run.mount = pg.mount
    raise SystemExit(pg.W25_run.run(PLAN))

import run_unified_za_qa as qa  # noqa: E402

qa.LAYERS['w24_sv_ingredient'] = 'W24_sv_layer'
if MODE == 'w6t':
    qa.LAYERS['oz_ingredient'] = 'OZ_layer'
    qa.LAYERS['w6t_ingredient'] = 'W6T_trainers'
elif MODE == 'ek5':
    qa.LAYERS['w6c_ingredient'] = 'EK5_run'
else:
    raise SystemExit(f'unknown mode {MODE}')
raise SystemExit(qa.main(PLAN))
