"""Mount shops-02 with the OV restaurant triggers and the OV W7 flag revision.
MH_module_run.EXTRA_LAYERS entry `dy_ingredient: OV_layer` (set by OV_run.py).
The plan names the pins; OV_RUN_PLAN (env) points at the plan file because HM_shops2.mount reads its module-level PLAN."""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import HC_shop_menus as hc  # noqa: E402
import HM_shops2 as hm  # noqa: E402
import OV_eat_rows as rows  # noqa: E402
import OV_w7_table as w7  # noqa: E402

OUT = rows.HC_ROOT / rows.STAGE_NAME
SHOPS_FLAG_SHA = '164e9dcde6373c0a5d7eae18985f1fd807f68b35eea9f1e7797df65ec0a6059f'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def mount_flags(data, body):
    data = Path(data)
    target = data / hc.MOD / w7.MEMBER
    providers = [mod / 'romfs' / w7.MEMBER for mod in (data / 'mods').iterdir()
                 if hc.long(mod / 'romfs' / w7.MEMBER).is_file()]
    require(providers == [target], 'Expected shops-02 as the sole mounted flag provider')
    require(hc.digest(hc.long(target).read_bytes()) == SHOPS_FLAG_SHA, 'Mounted shops-02 flag table changed')
    hc.replace(target, body)
    require(hc.digest(hc.long(target).read_bytes()) == w7.TABLE_SHA, 'OV flag table failed mount readback')


def mount(value, data):
    plan = json.loads(Path(os.environ['OV_RUN_PLAN']).read_bytes().decode('utf-8-sig'))
    info = json.loads((OUT / 'manifest.json').read_bytes())
    pin = plan['ov_ingredient']
    require(pin['trigger_sha256'] == info['trigger_sha256'] and info['rows'] == 20 and info['charge'] == pin['charge'],
            'OV plan pins a different ov-eat layer')
    require(plan['ov_w7'] == w7.PIN and os.environ['OV_W7_LAYER'] == w7.LAYER, 'OV W7 layer pin differs')
    flags = w7.checked_table()
    hm.PLAN = plan
    result = hm.mount(value, data)                      # shops-02 + the GQ/DY composition
    path = Path(data) / hc.MOD / rows.MAP_TRIGGER
    body = hc.long(OUT / 'romfs' / rows.MAP_TRIGGER).read_bytes()
    require(hc.digest(body) == info['trigger_sha256'], 'ov-eat trigger table changed')
    require(hc.digest(hc.long(path).read_bytes()) == info['base_trigger_sha256'], 'mounted trigger table is not shops-02')
    hc.replace(path, body)
    mount_flags(data, flags)
    return {**result, 'ov_w7': w7.PIN,
            'ov_eat': {'rows': info['rows'], 'charge': info['charge'], 'trigger_sha256': info['trigger_sha256']}}
