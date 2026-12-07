"""VT14: run a queued W6T-based runner on the <stage>-pbc1 twin of its -tf22 W6T stage (no runner is edited).

  VT14_pbc_shim.py RUNNER.py [the runner's own arguments]

Imports W6T_trainers with the runner's argv (W6T picks its stage from those flags or the control, as it always does),
refuses unless the stage is one of the 10 VT13 -tf22 stages and private/<stage>-pbc1 exists with the expected
trigger, rebinds W6T's OUT/OVERLAY/ROMFS to the twin (STAGE/MOD unchanged: VT13 built the twin that way), then runs
the runner. run_unified_za_qa loads layers with import_module, so it gets this already-imported, rebound module.
Only for runners whose sole tf22 input is the W6T stage (W6T_trainers --run, W24_sv_run over a W6T base); DK/W25/OZ
pin the W6T overlay manifest and their own -tf22 stages, so they need their own regenerated stages instead.
"""
import json
import runpy
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import VT13_w6t_pbc as V  # noqa: E402

DIRECT = {'W6T_trainers.py', 'W24_sv_run.py'}


def rebind():
    import W6T_trainers as W
    name = W.OUT.name
    if name not in V.FLAGS:
        raise SystemExit(f'REFUSED: W6T stage {name} is not a VT13 -tf22 stage')
    twin = W.OUT.with_name(name + V.SUFFIX)
    if not (twin / 'overlay' / 'overlay-manifest.json').is_file():
        raise SystemExit(f'REFUSED: {twin} is absent; queue vt13-w6t-pbc-01a/b first')
    want = json.loads(V.EXPECT.read_text(encoding='utf-8'))[name]['expected_trigger_sha256']
    hits = list((twin / 'overlay/mods').glob(f'*/romfs/{V.TRIG}'))
    got = sha256(hits[0].read_bytes()).hexdigest() if len(hits) == 1 else None
    if got is None or (want and got != want):
        raise SystemExit(f'REFUSED: {twin.name} trigger {str(got)[:12]} != expected {str(want)[:12]}')
    W.OUT, W.OVERLAY = twin, twin / 'overlay'
    W.ROMFS = W.OVERLAY / 'mods' / W.MOD / 'romfs'
    print(f'[vt14] W6T stage {name} -> {twin.name} (trigger {got[:12]})', flush=True)
    return W


def main(argv):
    runner = Path(argv[0])
    if runner.name not in DIRECT:
        raise SystemExit(f'REFUSED: {runner.name} is not a direct W6T runner ({sorted(DIRECT)})')
    sys.argv = [str(runner), *argv[1:]]
    W = rebind()
    if runner.name == 'W6T_trainers.py':
        return W.main(argv[1:])          # run_path would re-execute W6T's module code and lose the rebind
    runpy.run_path(str(runner), run_name='__main__')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
