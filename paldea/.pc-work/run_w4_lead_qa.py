"""Pair W4 area controls with the existing private QA runner."""

import json
from pathlib import Path
import sys

import run_unified_za_qa as qa

qa.LAYERS['w4_area_ingredient'] = 'FT_light'


if __name__ == '__main__':
    path = Path(sys.argv[1])
    if len(sys.argv) > 2 and sys.argv[2] == '--dry-check':
        from za_w4_area_layer import route
        spec = json.loads(path.read_bytes())['w4_area_ingredient']
        print({'area': spec['area'], 'tables': len(route(spec['area'], spec['travel_position']))})
    else:
        if 'w4_cross' in json.loads(path.read_bytes()):
            # The crossing needs W4_region_cross.c in a private host (W4_region_crossing.md); the stock-host
            # runner would only mount the two regions and never request the second one.
            raise SystemExit('w4_cross control: run it on the private crossing host, not the stock runner')
        raise SystemExit(qa.main(path))
