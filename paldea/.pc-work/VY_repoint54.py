"""VY: re-point queued terrain specs from vy54-ground-tile to vy54-ground-tile-02 (degenerate meshes instead of empty
models; VY_ground_tile02.py) IN PLACE, same stack position (vy56 stays after it). Backup beside: <spec>.pre-vy54-02.
Atomic (tmp + os.replace). Refuses specs in the first three lines of lead-q2.txt.
Usage: VY_repoint54.py LABEL...
"""
import json, os, shutil, sys
from pathlib import Path

VH = Path('D:/Games/Paldea/temp/vh')
OLD = 'vy54-ground-tile/vy54-ground-tile.json'
NEW = 'vy54-ground-tile-02/vy54-ground-tile-02.json'
front = {Path(x.strip()).name for x in Path('D:/Games/Paldea/temp/lead-q2.txt').read_text().splitlines()[:3]}
for label in sys.argv[1:]:
    p = VH / f'vhn-{label}-spec.json'
    assert p.name not in front, f'{p.name} is in the first three queue lines'
    s = json.loads(p.read_text())
    ex = s['env']['VH_EXTRA']
    if NEW in ex:
        print(label, 'already'); continue
    assert ex.count(OLD) == 1, (label, ex.count(OLD))
    s['env']['VH_EXTRA'] = ex.replace(OLD, NEW)
    bak = p.with_name(p.name + '.pre-vy54-02')
    if not bak.exists():
        shutil.copy2(p, bak)
    tmp = p.with_name(p.name + '.tmp'); tmp.write_text(json.dumps(s, indent=1)); os.replace(tmp, p)
    print(label, 're-pointed; backup', bak.name)
