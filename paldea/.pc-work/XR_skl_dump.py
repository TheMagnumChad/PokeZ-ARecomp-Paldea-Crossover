"""XR: dump .trskl to JSON (toolkit flatc) into D:/Games/Paldea/temp/XR-skl/<tag>.json. Read-only.
Run with W12_env.PYTHON. Usage: XR_skl_dump.py tag=path.trskl [...]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
zm, pm = W12_env.toolkit()
OUT = Path('D:/Games/Paldea/temp/XR-skl'); OUT.mkdir(parents=True, exist_ok=True)
for a in sys.argv[1:]:
    tag, p = a.split('=', 1)
    (OUT / (tag + '.json')).write_text(zm.to_json(p, pm.TRANM if p.endswith(".tranm") else pm.TRSKL))
    print(tag, 'ok')
