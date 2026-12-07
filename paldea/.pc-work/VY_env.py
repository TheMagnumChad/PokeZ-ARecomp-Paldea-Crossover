"""VY round 13: bind W11's BC3 outdoor light profile to p1_wrlv for the Nemona runs (vy13-env).
Why: VH runs read no light/env file; p1_wrlv's registry row has an empty light selector, so Z-A lights it from
master.trlgt alone, whose diffuse ambient is blue (W11_lighting_fix.md) -> sand reads brown, scene grey-green.
Reuses W11 as-is: the staged env_bc_wrld3.trlgt (BC3_build stage) + BC3_assets.registry_with_light on the
shared build's registry (the one VH mounts; RF wins it). No new lighting values are authored here.
Usage: VY_env.py OUT_DIR | --check
"""
import hashlib
import json
import sys
from pathlib import Path

import BC3_assets as B
from VY_surface_first import SRC

STORE_REG = 'D:/Games/Paldea/shared-build/store/academy-area-registry@f007e02aeb/romfs/'
REG = 'world/ik_data/field/area/field_scene_area/field_scene_area_array.bin'
TRLGT = Path('D:/Games/Paldea/pc-agent-20261114/private/chatgpt/BC/inputs-bc3-01/env_bc_wrld3.trlgt')
SHA = '1331e263'


def files():
    light = TRLGT.read_bytes()
    assert hashlib.sha256(light).hexdigest().startswith(SHA), 'staged BC3 profile changed'
    reg = B.registry_with_light((Path(STORE_REG) / REG).read_bytes(), 'p1_wrlv')
    return {B.LIGHT_PATH: light, REG: reg}


if __name__ == '__main__':
    f = files()
    assert f[REG] != (Path(STORE_REG) / REG).read_bytes() and B.LIGHT.encode() in f[REG]
    if sys.argv[1:] in ([], ['--check']):
        print('VY13 env self-check passed:', {k: len(v) for k, v in f.items()})
        sys.exit()
    out = Path(sys.argv[1]); rep = {}
    for rel, body in f.items():
        d = out / 'env' / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rep[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (out / 'vy13-env.json').write_text(json.dumps({'VH_EXTRA': [str(out / 'env' / 'romfs')], 'files': rep,
        'note': 'registry overlaps the shared academy-area-registry (overlay wins); keep LARECOMP_QA_BC_WRLD=1'}, indent=1))
    print(rep)
