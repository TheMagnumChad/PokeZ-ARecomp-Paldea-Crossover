"""Mount the sealed Compass Paldea encounter layer for a hidden QA capture."""

import json
from hashlib import sha256
from pathlib import Path
import sys

from PI_run import ARRIVALS as PI_ARRIVALS, PRIVATE, ll, mount_world


LAYER = 'pp_ingredient'
STAGE = PRIVATE / 'w5/wrlv-02-violet-compass'
MANIFEST_SHA = 'd4b7a36291d0887ae6b5cb1025bd9efa50c09c5832bb584adb84fd98134c13f1'
ARRIVALS = {label.replace('pi-', 'pp-', 1): position for label, position in PI_ARRIVALS.items()}


def mount(value, data):
    raw = (STAGE / 'overlay-manifest.json').read_bytes()
    if sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError('Unexpected Compass encounter stage')
    label = value['label']
    return mount_world(label, data, ARRIVALS[label], STAGE, json.loads(raw))


def run(path):
    plan = json.loads(path.read_bytes())
    label = plan['label']
    if label not in ARRIVALS or plan[LAYER] != {'label': label}:
        raise ValueError('Unknown Compass view')
    if (ll.gl.QA / label).exists() or (PRIVATE / 'runs' / f'paldea-unified-za-{label}').exists():
        raise FileExistsError(label)
    scope = ll.gl.host().runner({'LARECOMP_W5R_ZONE_LOTTERY': '1', 'LARECOMP_QA_BC_WRLD': '1'})
    scope['LAYERS'][LAYER] = 'PP_run'
    return scope['main'](path)


if __name__ == '__main__':
    raise SystemExit(run(Path(sys.argv[2])))
