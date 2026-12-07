"""XW: measure the three guessed boot-set steps (slot jobs, fixture image; no game launch). Writes only the timing file
D:/Games/Paldea/temp/xw/timing/<job>.json and, for ch, one new CH stage with an XW name that is deleted at the end.
  XW_timing2.py compass    W13_compass_delta.py --check: re-derives the whole applied stage in memory and compares
                           it with the stage on D: (writes nothing) = the apply's work without its writes
  XW_timing2.py ch         CH_services.py stage (W21 argv, stock, fixture) into chatgpt/CH/stock-xw-time-01, then
                           deleted; the real CH stages are not touched
  XW_timing2.py handoff    the handoff's own verification (W21 verify_output deep=True: manifest, sizes, SHA-256)
                           over the boot set's outputs, then over every active step's (the full-handoff bound); the
                           BH compose of hard links is not timed here (production handoff refuses the fixture)
(XW_timing.py is used by queued specs and is left unchanged.)
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TIMING = Path('D:/Games/Paldea/temp/xw/timing')
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', BX_SV_FIXTURE='1')
ENV.pop('AY_CONFIG', None)


def timed(argv):
    t0 = time.monotonic()
    done = subprocess.run([sys.executable, '-B', *argv], cwd=HERE, env=ENV, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')
    return {'argv': argv, 'rc': done.returncode, 'wall_s': round(time.monotonic() - t0, 1),
            'tail': (done.stdout + done.stderr).strip()[-600:]}


def handoff():
    import argparse
    import W21_install as W
    _, steps = W.load_steps()
    class Args(argparse.Namespace):  # (W21's CLI defaults: every other option unset)
        def __getattr__(self, name):
            return None
    inp = W.resolve_inputs(Args(fixture=True, command='status', compass_partial=False))
    boot = json.loads((HERE / 'XW_boot_steps.json').read_text(encoding='utf-8'))['steps']
    out = {}
    for name, ids in (('boot', [s for s in boot if s in steps]), ('all', list(steps))):
        t0, files, bad = time.monotonic(), 0, []
        for sid in ids:
            if W.active(steps[sid], inp) is not None:
                continue
            for o in W.outputs(steps[sid], inp):
                r = W.verify_output(o, deep=True)
                files += len(r.get('files', ())) if isinstance(r.get('files'), (list, dict)) else 0
                if not r.get('ok'):
                    bad.append(sid)
        out[name] = {'steps': len(ids), 'wall_s': round(time.monotonic() - t0, 1), 'not_ok': sorted(set(bad))[:20]}
    return out


def main(job):
    TIMING.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    if job == 'compass':
        out = timed(['W13_compass_delta.py', '--check'])
    elif job == 'ch':
        name = 'stock-xw-time-01'
        target = PRIVATE / 'chatgpt/CH' / name
        if target.exists():
            raise SystemExit(f'{target} exists')
        try:
            out = timed(['CH_services.py', 'stage', '--stock', '--flags',
                         str(PRIVATE / 'claude2/w7-sv-flags-01/mods/w7-sv-flags/romfs/ik_event/bin/flag/system_flag.bin'),
                         '--w19', str(PRIVATE / 'w19/vb/items-07'), '--install-name', name, '--fixture'])
        finally:
            shutil.rmtree(target, ignore_errors=True)
    elif job == 'handoff':
        out = handoff()
    else:
        raise SystemExit(__doc__)
    result = {'job': job, 'wall_s': round(time.monotonic() - t0, 1), **out}
    (TIMING / f'{job}.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    print(json.dumps({'job': job, 'wall_s': result['wall_s']}))


if __name__ == '__main__':
    main(sys.argv[1])
