"""W13: BD Poco run on the Compass AO layer (fresh label bd-poco-compass-01). Same probe as RR bd-poco-v02, but the
18 grounded Poco spawners come from the Compass Paldea point/roster tables (built-in delta on the player's Violet).

  W13_bd_compass.py control   write W13_bd-poco-compass-01.json from BD_poco_control.json + the sealed Compass poco
                              manifest SHA (refuses if it exists)
  W13_bd_compass.py check     static BD preflight on the Compass stage (no game)
  W13_bd_compass.py run       lead slot only, after RR bd-poco-v02 passes (hidden, muted, private save copy)
"""
from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

STAGE = 'ao-spawn-02-violet-compass'
MOD = 'ao-w5-violet-compass-poco'
LABEL = 'bd-poco-compass-01'
CONTROL = HERE / f'W13_{LABEL}.json'


def bd_with_compass_paths():
    import BD_poco_run as bd   # the module object the QA runner imports for the bd_poco_ingredient layer
    from AC_build_spawns import OUTPUT
    bd.LABEL, bd.CONTROL, bd.MOD = LABEL, CONTROL, MOD
    bd.ROOT = OUTPUT / STAGE / MOD
    return bd


def control():
    from AC_build_spawns import OUTPUT
    plan = json.loads((OUTPUT / STAGE / 'AO_spawn_plan.json').read_bytes())
    if not (plan.get('compass') or {}).get('delta_sha256'):
        raise ValueError('AO stage is not the Compass profile')
    manifest = OUTPUT / STAGE / MOD / 'overlay-manifest.json'
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    if digest != plan['layers'][MOD]['sha256']:
        raise ValueError('Compass poco manifest does not match its plan')
    value = json.loads((HERE / 'BD_poco_control.json').read_bytes())
    value['label'] = LABEL
    value['bd_poco_ingredient'] = {'manifest_sha256': digest}
    with CONTROL.open('x', encoding='utf-8') as f:
        f.write(json.dumps(value, indent=2) + '\n')
    return {'control': CONTROL.name, 'manifest_sha256': digest, 'compass_delta': plan['compass']['delta_sha256']}


if __name__ == '__main__':
    mode = sys.argv[1:] and sys.argv[1]
    if mode == 'control':
        print(json.dumps(control()))
        raise SystemExit(0)
    if mode in ('check', 'run'):
        bd = bd_with_compass_paths()
        sys.argv = [sys.argv[0], f'--{mode}']
        raise SystemExit(bd.main())
    raise SystemExit(__doc__)
