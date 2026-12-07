"""W4P2: DU Cortondo gym door route (fk-gym input) on a DU stage pinned to the W4P2 p1_wrlv (FK_doors pattern)."""
import json

import DU_interiors as doors
import W4V_layers as L

doors.BASE = doors.PRIVATE / 'doors-w4p2'
doors.LABEL = 'w4p2-gym'

if __name__ == '__main__':
    man = json.loads((L.STAGING / 'p1_wrlv' / 'overlay' / 'overlay-manifest.json').read_bytes())
    if not man.get('w4v', {}).get('plans', {}).get('w4t', {}).get('mode', {}).get('w4p2'):
        raise SystemExit('p1_wrlv is not the W4P2 stage; run w4p2-st-spec.json first')
    raise SystemExit(doors.main())
