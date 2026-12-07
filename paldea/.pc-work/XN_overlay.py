"""XN: package changed pack members as a VH_EXTRA overlay (json 'files' rows + romfs/ tree, the vy9 form).
    XN_overlay.py <name> <src romfs root> <member> [<member> ...]   -> private/<name>/<name>.json"""
import hashlib, json, shutil, sys
from pathlib import Path

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
name, src, members = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
root = PRIV / name
assert members and not root.exists(), f'{root} exists or no members'
rows = {}
for m in members:
    dst = root / 'romfs' / m
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src / m, dst)
    raw = dst.read_bytes()
    rows[m] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
(root / f'{name}.json').write_text(json.dumps({'source': str(src), 'files': rows}, indent=1), encoding='utf-8')
print(root / f'{name}.json', len(rows))
