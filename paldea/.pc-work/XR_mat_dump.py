"""XR: dump a .trmtr to JSON (toolkit flatc) into D:/Games/Paldea/temp/XR-mtr/<tag>.json. Read-only.
Run with W12_env.PYTHON. Usage: XR_mat_dump.py tag=path.trmtr [...]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()
OUT = Path('D:/Games/Paldea/temp/XR-mtr'); OUT.mkdir(parents=True, exist_ok=True)
for a in sys.argv[1:]:
    tag, p = a.split('=', 1)
    d = json.loads(zm.to_json(p, pm.TRMTR))
    (OUT / (tag + '.json')).write_text(json.dumps(d, indent=1))
    print(tag, [m['Name'] for m in d['Materials']])
