"""Mount one WK3 delta above the known-good VJ replay."""
import json
import os
from pathlib import Path
import sys

import VJ_run as vj


def mount(key, data):
    from AS_run_w18_mega import w18
    out = vj.mount(key, data)
    mod = os.environ['WK3_MOD']
    out['wk3'] = w18.W12_mount.mount(data, (mod,), alias={mod: '0-0-' + mod})
    return out


if __name__ == '__main__':
    plan = Path(sys.argv[1])
    control = json.loads(plan.read_bytes())
    key = control['nc_spawn_ingredient']
    if control['w16_behavior_ingredient'] != 'full' or control['overworld_encounter']['species_form'] != key:
        raise ValueError('Expected full W16 and matching exact-form encounter')
    vj.nc.check(key)
    sys.modules['WK3_run'] = sys.modules[__name__]
    vj.qa.LAYERS['nc_spawn_ingredient'] = 'WK3_run'
    raise SystemExit(vj.qa.main(plan))
