"""W12: seal and mount the W12 mods into a fresh private QA data directory.

`W12_mount.py --seal` writes overlay-manifest.json (relative path, size, SHA-256 of every file) next to each
mod under D:/Games/Paldea/pc-agent-20261114/private/w12/mods. mount(data, mods) re-checks every file against
its manifest and HARD-LINKS it to data/mods/<mod>/romfs/... (plus mod.json). Refuses if the target mod folder
already exists. A copy is made (and logged) only when data is on another volume. No game launch, no lock, no saves.
A linked file shares its bytes with the sealed source, so it must never be written through. mount() therefore
guards the mounted folder (HK_mount_links.md): any write-open / truncate / copy onto a linked file in this Python
process breaks the link first (copy-on-write). Code that may run in another process calls private(path) itself.
Mount order for TR-W12-1: mount(data, ('w12-sv-pokemon', 'w12-spawn-probe')), then W16_mount.mount(data),
then W17's mount if used (it patches the QA copy of W12's personal table, so it must come last).
"""
from hashlib import sha256
import errno
import json
from pathlib import Path
import shutil
import sys
import tempfile

from sv_source import fixture_or_selected

SOURCE = fixture_or_selected()
MODS = SOURCE.workspace(Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')) / 'mods'
import os  # noqa: E402
DEFAULT = (os.environ.get('W12_MOD', 'w12-sv-pokemon'), 'w12-spawn-probe')


def _key(path):
    path = os.fsdecode(path)
    if path.startswith('\\\\?\\'):
        path = path[4:]
    return os.path.normcase(os.path.realpath(path))


def private(path):
    """Copy-on-write: give `path` its own inode if it shares one (st_nlink > 1). Call before any in-place write."""
    path = Path(path)
    try:
        links = os.stat(path).st_nlink
    except FileNotFoundError:
        return path
    if links > 1 and path.is_file():
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix='.cow')
        os.close(fd)
        try:
            shutil.copyfile(path, tmp)
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    return path


# One audit hook per process (hooks cannot be removed); the guarded set lives on sys so a re-import shares it.
_WRITE = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_TRUNC


def _audit(event, args):
    if event == 'open':
        path, flags = args[0], args[2]
        if not isinstance(flags, int) or not flags & _WRITE or flags & os.O_EXCL:
            return
    elif event in ('shutil.copyfile', '_winapi.CopyFile2'):
        path = args[1]
    elif event == 'os.truncate':
        path = args[0]
    else:
        return
    if not isinstance(path, (str, bytes, os.PathLike)):
        return
    key = _key(path)
    if any(key.startswith(root) for root in tuple(sys._w12_link_guard)):
        private(key)


def guard(root):
    """Make every later in-process write under `root` copy-on-write. For any tree that holds hard links."""
    if not hasattr(sys, '_w12_link_guard'):
        sys._w12_link_guard = set()
        sys.addaudithook(_audit)
    sys._w12_link_guard.add(_key(root) + os.sep)


def _sha_file(path):
    digest, size = sha256(), 0
    with open(path, 'rb') as stream:
        while chunk := stream.read(1 << 22):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def _link(source, target):
    """Hard-link; copy only when the two are on different volumes. Returns True when it copied."""
    try:
        os.link(source, target)
        return False
    except OSError as error:
        if getattr(error, 'winerror', None) != 17 and error.errno != errno.EXDEV:
            raise
    shutil.copyfile(source, target)
    return True


def seal(name):
    root = MODS / name
    rows = []
    for path in sorted(p for p in root.rglob('*') if p.is_file() and p.name != 'overlay-manifest.json'):
        body = path.read_bytes()
        rows.append({'relative_file': path.relative_to(root).as_posix(), 'size': len(body),
                     'sha256': sha256(body).hexdigest()})
    manifest = root / 'overlay-manifest.json'
    receipt = {'mod': name, 'files': rows}
    if SOURCE.game:
        receipt['sv_identity'] = SOURCE.identity()
    manifest.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    return {'mod': name, 'files': len(rows), 'bytes': sum(r['size'] for r in rows),
            'manifest_sha256': sha256(manifest.read_bytes()).hexdigest()}


def mount(data, mods=DEFAULT, alias=None):
    """alias {source folder: mounted name}, e.g. {'w12-sv-pokemon-02': 'w12-sv-pokemon'}: a new sealed version is
    mounted under the old name, so W17's mount, AR_apply_icons and mod order see the same layout."""
    data = Path(data)
    alias = alias or {}
    out = []
    for name in mods:
        src = MODS / name
        dst = data / 'mods' / alias.get(name, name)
        if dst.exists():
            raise ValueError('target already has mods/' + name)
        manifest = json.loads((src / 'overlay-manifest.json').read_text(encoding='utf-8'))
        if manifest.get('sv_identity') != SOURCE.identity():
            raise ValueError(f'W12 mod {name} belongs to a different SV source')
        for row in manifest['files']:
            if _sha_file(src / row['relative_file']) != (row['size'], row['sha256']):
                raise ValueError('staged file changed: %s/%s' % (name, row['relative_file']))
        if manifest.get('sv_identity') != SOURCE.identity():
            raise ValueError(f'W12 mod {name} belongs to a different SV source')
        guard(dst)
        copied = 0
        for row in manifest['files']:
            target = dst / row['relative_file']
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise ValueError('manifest lists a file twice: %s/%s' % (name, row['relative_file']))
            copied += _link(src / row['relative_file'], target)
        if copied:
            print(f'[w12-mount] {name}: {copied} file(s) COPIED, not linked ({dst} is on another volume)',
                  file=sys.stderr, flush=True)
        out.append({'mod': name, 'mounted_as': alias.get(name, name), 'files': len(manifest['files']),
                    'copied': copied})
    return out


if __name__ == '__main__':
    if '--seal' in sys.argv:
        names = sys.argv[sys.argv.index('--seal') + 1].split(',') if len(sys.argv) > sys.argv.index('--seal') + 1 else DEFAULT
        print(json.dumps([seal(n) for n in names], indent=1))
