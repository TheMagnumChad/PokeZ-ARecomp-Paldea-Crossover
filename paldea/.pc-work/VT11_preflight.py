"""VT11: preflight dispatcher. VY_preflight runs VH_nemona.shared_preflight, which is for VH (Nemona-route) plans only:
it needs RF_VARIANT=bch at import and plan['w6c_ingredient']. Specs whose runner is another module (VT4_cleaner,
...) carry their own ingredient key and their own `preflight` command; the runner (run_unified_za_qa via
<module>.run) never imports VH_nemona and never reads w6c_ingredient for them.

  VT11_preflight.py SPEC.json [...]   -> '<name>: PASS|FAIL ...' (VH specs still go to VY_preflight)
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWN = {'VT4_cleaner.py': ['preflight']}          # runner module -> its own static preflight argv
RUNNERS = {'VT12_bj_poco_run.py': '--check', 'VT12_items_shop_run.py': 'check'}


def check(spec_path):
    s = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    script = Path(s['command'][2]).name if len(s['command']) > 2 else ''
    if script in RUNNERS:                          # VT12 run twins: their own static check on the spec's control
        argv = [a if a not in ('run', '--run') else RUNNERS[script] for a in s['command'][3:]]
        if script == 'VT12_items_shop_run.py':
            argv = ['check']
        r = subprocess.run([sys.executable, '-B', str(HERE / script), *argv], cwd=HERE, capture_output=True,
                           text=True, encoding='utf-8', errors='replace', env={**os.environ, **s.get('env', {})})
        out = (r.stdout.strip() or r.stderr.strip()).splitlines()
        return ('PASS ' if r.returncode == 0 else 'FAIL ') + (out[-1][:300] if out else '')
    if script in OWN:
        r = subprocess.run([sys.executable, '-B', str(HERE / script), *OWN[script]], cwd=HERE, capture_output=True,
                           text=True, encoding='utf-8', errors='replace', env={**os.environ, **s.get('env', {})})
        label = json.loads(Path(s['command'][-1]).read_text(encoding='utf-8'))['label'].split('-')[-2]
        line = next((l for l in r.stdout.splitlines() if l.startswith(label + ':')), r.stdout.strip()[-200:])
        return ('PASS ' if r.returncode == 0 and ': OK ' in line else 'FAIL ') + line
    r = subprocess.run([sys.executable, '-B', str(HERE / 'VY_preflight.py'), spec_path], cwd=HERE, capture_output=True,
                       text=True, encoding='utf-8', errors='replace')
    return r.stdout.strip().split(': ', 1)[-1]


if __name__ == '__main__':
    bad = 0
    for p in sys.argv[1:]:
        v = check(p)
        bad |= not v.startswith('PASS')
        print(f'{Path(p).name}: {v}')
    sys.exit(bad)
