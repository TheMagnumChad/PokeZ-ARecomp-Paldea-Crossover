"""VJ: NC_w16_run wrapper for the 881 re-unwrap revision: same exact-form replay, plus the sealed
w18-vj-881-01 overlay (VJ_build.py: new UVs, rebuilt textures, LODs on his own mesh) mounted after the W18 stage. Lead-only like NC_w16_run."""
import json
import sys
from pathlib import Path

import NC_w16_run as nc
import run_unified_za_qa as qa

VJ_MOD = 'w18-vj-881-01'


def mount(key, data):
    out = nc.mount(key, data)
    from AS_run_w18_mega import w18
    # VP 2026-12-03: the host serves the FIRST layer with a file (mods_order, then name; no mods_order here), so a
    # mod named 'vj_mod' (w18-...) sorted after w12-sv-pokemon and every 881 file both carry came from W12 (the
    # old 881 rendered). Mount the revision under a name that sorts first: it wins, as W21's install layering intends.
    out['vj_881'] = w18.W12_mount.mount(data, (VJ_MOD,), alias={VJ_MOD: '0-' + VJ_MOD})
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
    sys.modules['VJ_run'] = sys.modules[__name__]
    qa.LAYERS['nc_spawn_ingredient'] = 'VJ_run'
    raise SystemExit(qa.main(plan_path))

