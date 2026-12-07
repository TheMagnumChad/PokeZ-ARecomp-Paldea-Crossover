"""W16: decode every extracted Z-A wild_single record into one species/form behavior table.

Reads D:/.../private/w16/za/files (written by W16_extract.py). Writes za-wild-single-01.json there.
"""
import collections
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import Schema  # noqa: E402

OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w16')
SRC = OUT / 'za/files/param_chr/data/character/pokemon/wild_single'


def load():
    schemas = {}
    rows = {}
    for path in sorted(SRC.glob('*.bin')):
        bfbs = path.with_suffix('.bfbs')
        raw = bfbs.read_bytes() if bfbs.exists() else None
        if raw is not None:
            schemas.setdefault(hashlib.sha256(raw).hexdigest(), raw)
    if len(schemas) != 1:
        raise SystemExit(f'expected one shared wild_single schema, found {len(schemas)}')
    schema = Schema(next(iter(schemas.values())))
    for path in sorted(SRC.glob('*.bin')):
        dev, form, _ = path.stem.split('_')
        value = schema.decode(path.read_bytes())
        roots = value.get('root') or []
        if len(roots) != 1:
            raise SystemExit(f'{path.name}: {len(roots)} roots')
        rec = roots[0]
        rows[f'{int(dev)}-{int(form)}'] = {
            'dev': int(dev), 'form': int(form),
            'aiTags': rec.get('aiTags') or [],
            'reaction': rec.get('reaction') or {},
            'homerange': rec.get('homerange'),
            'version': rec.get('version'),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    return schema, rows


def main():
    schema, rows = load()
    (OUT / 'za/za-wild-single-01.json').write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding='utf-8')
    (OUT / 'za/wild_single.fbs.txt').write_text(schema.describe(), encoding='utf-8')
    tags = collections.Counter(t for r in rows.values() for t in r['aiTags'])
    combos = collections.Counter(tuple(r['aiTags']) for r in rows.values())
    react = collections.Counter((r['reaction'].get('viewingHorizontalAngle'), r['reaction'].get('viewingRange'),
                                 r['reaction'].get('hearingRange'), r['homerange']) for r in rows.values())
    print('records', len(rows), 'species', len({r['dev'] for r in rows.values()}))
    print('tags', tags.most_common())
    print('combos', len(combos)); [print('  ', n, list(c)) for c, n in combos.most_common(60)]
    print('reaction', react.most_common(30))


if __name__ == '__main__':
    main()
