"""W4Z lead runner: run_unified_za_qa with the W4Z layer (Area Zero p1_az0b, hard-linked W4 assets).

  W4Z_run.py <control.json>               run (lead slot only: hidden, muted, private save copy)
  W4Z_run.py <control.json> --dry-check   static: stage manifest + travel tables
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

if __name__ == '__main__':
    path = Path(sys.argv[1])
    control = json.loads(path.read_bytes())
    if len(sys.argv) > 2 and sys.argv[2] == '--dry-check':
        import W4Z_layer
        print(W4Z_layer.dry_check(control['w4z_ingredient']))
        raise SystemExit(0)
    import run_unified_za_qa as qa
    qa.LAYERS['w4z_ingredient'] = 'W4Z_layer'
    raise SystemExit(qa.main(path))
