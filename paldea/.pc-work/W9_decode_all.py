"""W9: decode every extracted <name>.bin that has a sibling <name>.bfbs into JSON (private D: only)."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import Schema

ROOT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w9')


def main(game):
    src, dst = ROOT / game / 'files', ROOT / game / 'decoded'
    ok = bad = 0
    for schema_path in sorted(src.rglob('*.bfbs')):
        binary = schema_path.with_suffix('.bin')
        if not binary.exists():
            continue
        out = dst / schema_path.relative_to(src).with_suffix('.json')
        try:
            schema = Schema(schema_path.read_bytes())
            value = schema.decode(binary.read_bytes())
        except Exception as error:  # report and continue; one odd table must not stop the batch
            bad += 1
            print('FAIL', schema_path.relative_to(src).as_posix(), type(error).__name__, error)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(value, indent=1, ensure_ascii=False), encoding='utf-8')
        out.with_suffix('.fbs.txt').write_text(schema.describe(), encoding='utf-8')
        ok += 1
    print(json.dumps({'game': game, 'decoded': ok, 'failed': bad}))


if __name__ == '__main__':
    main(sys.argv[1])
