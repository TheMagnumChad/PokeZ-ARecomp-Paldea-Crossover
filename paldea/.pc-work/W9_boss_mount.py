"""W9: mount a staged W9 boss overlay into a fresh private QA data directory (copies only).

mount(data, name='paldea-boss-swap') copies every file listed in
D:/.../private/w9/staging/<name>/overlay/overlay-manifest.json into `data`, re-checking each SHA-256.
Refuses a directory that already has that mod, and any hash mismatch. Same row shape as the other
private mounts ('logical_path', 'relative_file', 'size', 'sha256').
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

STAGING = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w9\staging')


def mount(data, name='paldea-boss-swap'):
    data = Path(data)
    if not data.is_dir() or (data / 'mods' / name).exists():
        raise ValueError('Expected a private QA data directory without this mod')
    root = STAGING / name / 'overlay'
    report = json.loads((root / 'overlay-manifest.json').read_text(encoding='utf-8'))
    for row in report['files']:
        body = (root / row['relative_file']).read_bytes()
        if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
            raise ValueError(f"staged file changed: {row['logical_path']}")
        target = data / row['relative_file']
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / row['relative_file'], target)
    return report['files'], report


if __name__ == '__main__':
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        rows, report = mount(tmp, sys.argv[1] if len(sys.argv) > 1 else 'paldea-boss-swap')
        print(json.dumps({'mounted_files': len(rows), 'mod': report['mod'],
                          'bytes': sum(r['size'] for r in rows), 'swap': report.get('swap')}, indent=1))
