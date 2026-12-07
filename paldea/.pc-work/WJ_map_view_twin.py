"""WJ twin of XG_map_view_49.py (unchanged, imported): same probe, but the Paldea page uses a WJ atlas.

Env:
  WJ_MAP_ATLAS     world | ring   (private/wj-map-atlas-02 or -02r/host/map/paldea.bc1, built by WJ_map_atlas2.py)
  WJ_MAP_HOST_PIN  host pin label replacing XG's 'mh-70' check (a host whose role 2 hash is the WJ atlas fast hash:
                   world 2b6bf5bc928eba0a, ring 29f42e761b8a266b; the ring one also needs the ring pin math)
  VP_TEST_HOST     that host's test label (XG's check against cabo.HOST follows it)
The other regions keep TC's atlases. Not queued; spec: D:/Games/Paldea/temp/wj/map/wj-map-pal-view-a01-spec.json.
"""
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XG_map_view_49 as xg      # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
ATLAS = {'world': PRIVATE / 'wj-map-atlas-02/host/map/paldea.bc1',
         'ring': PRIVATE / 'wj-map-atlas-02r/host/map/paldea.bc1'}


def main(plan):
    atlas = ATLAS[os.environ['WJ_MAP_ATLAS']]
    pin = os.environ['WJ_MAP_HOST_PIN']
    assert atlas.is_file() and atlas.stat().st_size == 4096 * 4096 // 2, atlas
    base = xg.base
    runner, host_pin = base.mh.runner, base.cabo.smoke.host_pin

    def wj_runner(env):
        return runner(dict(env, LARECOMP_QA_MAP_ATLAS_PALDEA=str(atlas)))

    with patch.object(base.mh, 'runner', wj_runner), patch.object(base.cabo, 'HOST', os.environ['VP_TEST_HOST']), \
            patch.object(base.cabo.smoke, 'host_pin', lambda label, run: host_pin(pin if label == 'mh-70' else label, run)):
        return xg.replay(Path(plan))


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1]))
