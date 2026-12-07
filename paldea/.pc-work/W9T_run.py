"""W9T stage 2 runner: MH_module_run on the first merged host that carries W9T stage 2 (after mh-04).

This wrapper selects za-mh-05 and enables the observe, trace and tera values for LARECOMP_W9T_TERA in memory.
MH_module_run validates one <module>_host block, env keys limited to the module's switch and declared data envs,
private files only, a closed host whose merged-unit digests equal the mh-05 plan,
the boot-gate line with exactly this module's switches, its own `[w9t] installed 1` line and no other module.

usage: W9T_run.py <plan.json>            lead slot (W9T_trace-wz1-01-spec.json, then W9T_tera-absol-01-spec.json)
       W9T_run.py --check <plan.json>... static (MH_module_run --check with the stage-2 constants)
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

HOST_DIR, HOST_JOB = 'za-mh-05', 'mh-05'
MODES = {'observe', 'trace', 'tera'}


def configure():
    import MH_module_run as run
    run.HOST_DIR, run.HOST_JOB = HOST_DIR, HOST_JOB
    run.VALUES['LARECOMP_W9T_TERA'] = set(MODES)
    return run


if __name__ == '__main__':
    raise SystemExit(configure().main())
