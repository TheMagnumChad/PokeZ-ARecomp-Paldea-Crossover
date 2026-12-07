"""Unqueued Paldea pin proof. Dry-check never enters the native runner."""
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import XG_region_map_qa as maps
import XG35_pin_bindings as bindings

LABEL = 'xg-map-pal-xg35'


def main(path, dry):
    plan = json.loads(path.read_bytes())
    assert plan == dict(maps.plans('paldea'), label=LABEL)
    assert bindings.read(bindings.OUT / 'pins.json') == bindings.build()['pins.json']
    assert maps.atlas.check(maps.atlas.REFERENCE_OUT) == 4
    maps.check.preflight(dict(plan, xg_cabo_ingredient={'layer': maps.cabo.LAYER.name}))
    if dry:
        print('Static preflight passed. Stateful renderer receipt is required for native replay.')
        return 0
    host = os.environ['VP_TEST_HOST']
    receipt = maps.mh.PRIVATE / host / 'xg-destination-pins-state-v2'
    if not receipt.is_file():
        raise SystemExit('Missing stateful XG pin consumer receipt')
    if maps.cabo.smoke.host_pin(host.removeprefix('za-'), os.environ['XG_PINS_BUILD_RUN']) is None:
        raise SystemExit('Missing released host receipt')
    runner = maps.mh.runner
    with patch.object(maps, 'plans', lambda _: plan), patch.object(maps.cabo, 'HOST', host), patch.object(
        maps.cabo, 'BUILD_RUN', os.environ['XG_PINS_BUILD_RUN']
    ), patch.object(maps.mh, 'runner', lambda env: runner(dict(
        env, LARECOMP_QA_MAP_PINS='1', LARECOMP_XG_DESTINATION_PINS=str(bindings.OUT / 'pins.json')
    ))):
        return maps.replay('paldea', path)


if __name__ == '__main__':
    raise SystemExit(main(Path(sys.argv[1]), sys.argv[2:] == ['--dry-check']))
