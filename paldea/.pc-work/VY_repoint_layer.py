"""VY: replace one layer manifest with another IN PLACE in queued specs (same stack position). Backup beside each:
<spec>.pre-<new layer>. Atomic (tmp + os.replace). Refuses specs in the first three lines of lead-q2.txt.
Usage: VY_repoint_layer.py OLD_DIR NEW_DIR LABEL...     (dir names under private/, manifest = <dir>/<dir>.json)
"""
import json, os, shutil, sys
from pathlib import Path

VH = Path('D:/Games/Paldea/temp/vh')
old, new = sys.argv[1], sys.argv[2]
OLD, NEW = f'/{old}/{old}.json', f'/{new}/{new}.json'
assert Path(f'D:/Games/Paldea/pc-agent-20261114/private{NEW}').exists(), NEW
front = {Path(x.strip()).name for x in Path('D:/Games/Paldea/temp/lead-q2.txt').read_text().splitlines()[:3]}
for label in sys.argv[3:]:
    p = VH / f'vhn-{label}-spec.json'
    if p.name in front:
        print(label, 'REFUSED: first three queue lines'); continue
    s = json.loads(p.read_text()); ex = s['env']['VH_EXTRA']
    if NEW in ex:
        print(label, 'already'); continue
    if ex.count(OLD) != 1:
        print(label, 'skip: old layer not in stack'); continue
    s['env']['VH_EXTRA'] = ex.replace(OLD, NEW)
    bak = p.with_name(p.name + '.pre-' + new)
    if not bak.exists():
        shutil.copy2(p, bak)
    tmp = p.with_name(p.name + '.tmp'); tmp.write_text(json.dumps(s, indent=1)); os.replace(tmp, p)
    print(label, 're-pointed; backup', bak.name)
