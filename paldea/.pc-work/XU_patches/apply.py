"""Lead only: apply the XU height patches (git apply from the repo root). Not run by XU.
Usage: python .pc-work/XU_patches/apply.py [--check]"""
import subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent
root = here.parent.parent
for p in sorted(here.glob('*.patch')):
    cmd = ['git', '-c', 'protocol.allow=never', 'apply'] + (['--check'] if '--check' in sys.argv else []) + [str(p)]
    r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
    print(p.name, 'ok' if r.returncode == 0 else 'FAIL ' + r.stderr.strip()[:200])
