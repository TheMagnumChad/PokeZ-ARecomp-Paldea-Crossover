"""LX runner: GO_run's Pokedex Habitat plan on the merged MH host that carries `ct-habitat` (mh-32).

Same layers as GO_run (W17 views env, W12 -02, GE delta, EZ, GO_layer.habitat) but the executable is za-mh-32's
lasrecomp.exe (MH_module_run.select pins it to the passing mh-32 build) and LARECOMP_W17_HABITAT=1 enables the module.
usage: LX_run.py <plan.json>          lead slot: launches the hidden game under the shared lock
       LX_run.py <plan.json> check    static: plan, pins, host receipt (reports 'not built yet'). No game, no lock.
"""
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

HOST_DIR, HOST_JOB = 'za-mh-32', 'mh-32'
ENV = 'LARECOMP_W17_HABITAT'


def configure():
    import GO_run
    import MH_module_run as mh
    mh.HOST_DIR, mh.HOST_JOB = HOST_DIR, HOST_JOB
    mh.INSTALL_LINES['ct-habitat'] = r'\[ct-habitat\] installed'
    mh.VALUES[ENV] = {'1'}
    return GO_run, mh


def hosted(go, mh):
    host_of = lambda view: (go.full.OUT, go.full.BUILD_JOB, {ENV: '1'})   # OUT/JOB are unused once select is replaced
    return patch.object(go, 'host_of', host_of), patch.object(go.base, 'select', lambda stock, section: mh.select(stock))


def run(path):
    go, mh = configure()
    plan = json.loads(Path(path).read_bytes())
    go.GO_layer.require(plan['go_dex']['view'] == 'habitat', 'LX_run is the habitat runner')
    a, b = hosted(go, mh)
    with a, b:
        return go.run(path)


def check(path):
    go, mh = configure()
    plan = json.loads(Path(path).read_bytes())
    go.GO_layer.require(plan['go_dex']['view'] == 'habitat', 'LX_run is the habitat runner')
    import MH_build as build
    go.GO_layer.require(HOST_JOB in build.BUILD_LABELS and 'ct-habitat' in [m.key for m in build.modules_for(HOST_JOB)],
                        'mh-32 does not carry ct-habitat')
    a, b = hosted(go, mh)
    try:
        with a, b:
            go.check(path)          # prints the GO_run report (pins, W16/GE files, host hash once built)
    except ValueError as error:
        print(json.dumps({'label': plan['label'], 'host': f'{HOST_DIR} not ready: {error}'}))


if __name__ == '__main__':
    if sys.argv[2:] == ['check']:
        check(sys.argv[1])
    else:
        path, = sys.argv[1:]
        raise SystemExit(run(path))
