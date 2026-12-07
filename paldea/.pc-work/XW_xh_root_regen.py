"""XW: regenerate the XH_root install-root patch into a NEW file (XH_root.patch stays as reviewed) and run XH_root's
--check against it on a scratch parent. Applies nothing. Usage: XW_xh_root_regen.py"""
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import XH_root as X  # noqa: E402

NEW = HERE / 'XW_xh_root-r27.patch'
SCRATCH = Path('D:/Games/Paldea/temp/xw/xh-check')

if __name__ == '__main__':
    X.PATCH = NEW
    for argv in (['--write-patch'], ['--check', str(SCRATCH)]):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        sys.argv = ['XH_root.py', *argv]
        X.main()
    shutil.rmtree(SCRATCH, ignore_errors=True)
    text = NEW.read_text(encoding='utf-8')
    files = re.findall(r'^\+\+\+ b/\.pc-work/(\S+)', text, re.M)
    old = set(re.findall(r'^\+\+\+ b/\.pc-work/(\S+)', (HERE / 'XH_root.patch').read_text(encoding='utf-8'), re.M))
    print({'files': len(files), 'new_vs_XH_root.patch': sorted(set(files) - old), 'gone': sorted(old - set(files)),
           'lines_changed': sum(1 for l in text.splitlines() if l[:1] in '+-' and l[:3] not in ('+++', '---')),
           'MH_files': [f for f in files if f.startswith('MH')]})
