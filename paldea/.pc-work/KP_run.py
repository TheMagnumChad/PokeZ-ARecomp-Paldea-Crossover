"""KP runner: MH_module_run on the first merged host that carries `kp-tera` (mh-30), module switch LARECOMP_KP_TERA.

Same shape as W9T_run.py. The host is not built yet, so `--check` (static plan rules) is the only mode that works until
mh-30 is merged and passes (MH_label_order.md). usage: KP_run.py <plan.json> | KP_run.py --check <plan.json>...
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

HOST_DIR, HOST_JOB = 'za-mh-30', 'mh-30'
MODES = {'qa', '1'}


def configure():
    import MH_module_run as run
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    run.VALUES['LARECOMP_KP_TERA'] = set(MODES)
    run.INSTALL_LINES['kp-tera'] = r'\[kp-tera\] installed'
    return run


if __name__ == '__main__':
    raise SystemExit(configure().main())
