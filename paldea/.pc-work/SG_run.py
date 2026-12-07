"""SG runner: MH_module_run on the host that carries the kp-tera chef front end (label requested in SG_merge.md), module kp-tera.

usage: SG_run.py <plan.json> | SG_run.py --check <plan.json>...  (same shape as KP_run.py; the host is not built yet)
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

HOST_DIR, HOST_JOB = 'za-mh-49', 'mh-49'
MODES = {'qa', '1'}


def configure():
    import MH_module_run as run
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    run.VALUES['LARECOMP_KP_TERA'] = set(MODES)
    run.VALUES['LARECOMP_KP_TERA_CHEF'] = set(MODES)
    run.INSTALL_LINES['kp-tera'] = r'\[kp-tera\] chef installed 1'
    return run


if __name__ == '__main__':
    raise SystemExit(configure().main())
