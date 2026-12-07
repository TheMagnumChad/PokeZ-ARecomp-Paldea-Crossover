"""VI: NC_w16_run wrapper for the 881 texture revision: same exact-form replay, plus the sealed
w18-vi-textures-01 overlay (VI_textures.py) mounted after the W18 stage. Lead-only like NC_w16_run."""
import json
import sys
from pathlib import Path

import NC_w16_run as nc
import run_unified_za_qa as qa

VI_MOD = 'w18-vi-textures-01'


def mount(key, data):
    out = nc.mount(key, data)
    from AS_run_w18_mega import w18
    out['vi_textures'] = w18.W12_mount.mount(data, (VI_MOD,))
    return out


if __name__ == '__main__':
    plan_path = Path(sys.argv[1])
    plan = json.loads(plan_path.read_bytes())
    key = plan['nc_spawn_ingredient']
    if plan['w16_behavior_ingredient'] != 'full' or plan['overworld_encounter']['species_form'] != key:
        raise ValueError('Expected full W16 and matching exact-form encounter')
    nc.check(key)
    if sys.argv[2:]:
        raise ValueError('Expected only a plan path')
    sys.modules['VI_run'] = sys.modules[__name__]
    qa.LAYERS['nc_spawn_ingredient'] = 'VI_run'
    raise SystemExit(qa.main(plan_path))
