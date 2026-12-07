"""XW: check XW_ce_tables.patch without applying it: load CE_transitions.py patched in memory, run tables() into a
D: scratch folder, and compare its registry and W7 table bytes with the sealed full stage (doors-02). Deleted after."""
import json
import shutil
import sys
import time
import types
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from XW_w12_skip_forms_check import apply  # noqa: E402

SCRATCH = Path('D:/Games/Paldea/temp/xw/ce-tables')

if __name__ == '__main__':
    src = apply((HERE / 'CE_transitions.py').read_text(encoding='utf-8'),
                (HERE / 'XW_ce_tables.patch').read_text(encoding='utf-8'))
    ce = types.ModuleType('CE_transitions')
    ce.__file__ = str(HERE / 'CE_transitions.py')
    sys.modules['CE_transitions'] = ce
    exec(compile(src, ce.__file__, 'exec'), ce.__dict__)
    shutil.rmtree(SCRATCH, ignore_errors=True)
    SCRATCH.mkdir(parents=True)
    try:
        t0 = time.monotonic()
        man = ce.tables(SCRATCH / 'doors-02-tables')
        wall = round(time.monotonic() - t0, 1)
        full = json.loads((ce.BASE / 'manifest.json').read_bytes())
        ref = {r['path']: r['sha256'] for r in full['files']}
        mine = {r['path']: r['sha256'] for r in man['files']}
        same = {p: ref.get(p) == h for p, h in mine.items()}
        print(json.dumps({'ok': all(same.values()), 'wall_s': wall, 'same_as_doors_02': same,
                          'rooms': len(man['registered_rooms']), 'full_stage_files': len(ref)}))
    finally:
        shutil.rmtree(SCRATCH, ignore_errors=True)
