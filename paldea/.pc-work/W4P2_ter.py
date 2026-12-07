"""W4P2 terrain legs: W4T_terrain --run, refused unless p1_wrlv was composed by w4p2-st (w4t mode carries w4p2)."""
import json
import sys

import W4T_terrain as T
import W4V_layers as L

WANT = {'lod': 'pin', 'fade': 'min', 'clod_shadow': 'off'}

if __name__ == '__main__':
    if sys.argv[1:2] != ['--run'] or len(sys.argv) != 3:
        raise SystemExit('usage: W4P2_ter.py --run <plan.json>')
    man = json.loads((L.STAGING / 'p1_wrlv' / 'overlay' / 'overlay-manifest.json').read_bytes())
    mode = man.get('w4v', {}).get('plans', {}).get('w4t', {}).get('mode', {}).get('w4p2')
    if mode != WANT:
        raise SystemExit(f'p1_wrlv is not the W4P2 stage (w4t mode w4p2={mode}); run w4p2-st-spec.json first')
    if T.lint(sys.argv[2]):
        raise SystemExit('W4P2 legs failed preflight')
    T.run(sys.argv[2])
