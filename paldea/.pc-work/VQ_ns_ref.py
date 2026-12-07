"""VQ72: NS_house.py launcher with timing switches (NS/NR/JN/MH17 files untouched).

NS_house -> NR_house.mh17 -> MH17_run -> MH_module_run.runner(env) passes only the plan's trace-module switch; this
wrapper adds, from the spec env, LARECOMP_LOG_PACE=1 and LARECOMP_VK_PROF=1 (the runtime tests both with getenv != NULL,
so only '1' is passed; any other value stops the run) and LARECOMP_RENDER_THREAD / LARECOMP_GPU_OVERLAP (0|1).
After the run it writes the pace/profile files with VQ_perf_readout over VQ_PERF_WINDOW (default '4000 9400') and
prints them. Same CLI as NS_house.py: <plan.json> [--dry-check].
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import MH_module_run  # noqa: E402

ONE_ONLY = ('LARECOMP_LOG_PACE', 'LARECOMP_VK_PROF')
BINARY = ('LARECOMP_RENDER_THREAD', 'LARECOMP_GPU_OVERLAP')
_runner = MH_module_run.runner


def extra():
    out = {}
    for k in ONE_ONLY + BINARY:
        v = os.environ.get(k)
        if v is None:
            continue
        if v not in (('1',) if k in ONE_ONLY else ('0', '1')):
            raise SystemExit(f'VQ_ns_ref: {k}={v!r} not accepted ({"1" if k in ONE_ONLY else "0|1"})')
        out[k] = v
    return out


def runner(env):
    add = extra()
    if add:
        print(f'[VQ_ns_ref] host switches passed: {add}', flush=True)
    return _runner({**env, **add})


MH_module_run.runner = runner
import NS_house  # noqa: E402


def main(argv):
    extra()                                               # refuse bad values before anything is built
    code = NS_house.main(argv)
    if argv[1:] != ['--dry-check']:
        import json
        import VQ_perf_readout as PR
        plan = json.loads(Path(argv[0]).read_bytes())
        run = MH_module_run.QA / plan['label'] if hasattr(MH_module_run, 'QA') else \
            Path('D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa') / plan['label']
        if (run / 'game.log').is_file():
            f0, f1 = (int(x) for x in (os.environ.get('VQ_PERF_WINDOW') or '4000 9400').split())
            print('[VQ_ns_ref] ' + json.dumps({'pace': PR.pace(run, f0, f1), 'prof': PR.prof(run, f0, f1)}), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
