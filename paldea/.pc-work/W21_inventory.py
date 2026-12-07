"""Publish and verify immutable, ordered install layers on the private D: volume."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile


# The installer reads and composes through extended paths; staged sources run past MAX_PATH. The game does not get
# this: the installed layout is checked against GAME_LIMIT (it silently drops files at 260).
LONG = 240              # directory creation already fails at 248
GAME_LIMIT = 250        # an installed path of this length or more is refused
ASSUMED_ROOT = 60       # the longest install root a release supports


def long_name(path):
    name = os.path.abspath(path)
    return '\\\\?\\' + name if os.name == 'nt' and not name.startswith('\\\\?\\') else name


def fit(path):
    """path, in extended form only when it is too long for plain Windows calls."""
    return Path(long_name(path)) if len(os.path.abspath(path)) >= LONG else Path(path)


def check_path_lengths(rels, root):
    """rels: mount-relative paths. Judged at the assumed root length, or the actual one if it is longer."""
    length = max(ASSUMED_ROOT, len(os.path.abspath(root)))
    head = length + len('/mount/')
    long = sorted(((head + len(str(rel)), str(rel)) for rel in rels if head + len(str(rel)) >= GAME_LIMIT),
                  reverse=True)
    if long:
        shown = '\n  '.join(f'{n}: {rel}' for n, rel in long[:10])
        raise ValueError(f'{len(long)} installed paths reach {GAME_LIMIT}+ characters at a {length}-character '
                         f'install root:\n  {shown}')


def digest(path):
    with fit(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def members(root):
    base = long_name(root)
    if not os.path.isdir(base) or Path(os.path.realpath(base)) != Path(base):
        raise ValueError(f'Expected a private directory: {root}')
    pending = [base]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                rel = Path(entry.path[len(base) + 1:])
                if entry.is_symlink() or os.path.isjunction(entry.path):
                    raise ValueError(f'Redirected layer member: {root / rel}')
                if entry.is_dir(follow_symlinks=False):
                    pending.append(entry.path)
                elif entry.is_file(follow_symlinks=False):
                    yield rel, fit(root / rel)
                else:
                    raise ValueError(f'Unsupported layer member: {root / rel}')


def verify(root, seal):
    inventory = root / 'inventory.json'
    if digest(inventory) != seal:
        raise ValueError('Install inventory digest changed')
    record = json.loads(inventory.read_bytes())
    actual = {str(rel): digest(path) for rel, path in members(root / 'mount')}
    if not actual or record['files'] != actual:
        raise ValueError('Install files changed')
    return record


def _publish(root, layers, host, validate_mount):
    if root.exists():
        raise FileExistsError(root)
    selected = {}
    for layer in layers:
        selected.update(members(layer))
    if not selected:
        raise ValueError('Empty install')
    staging = Path(tempfile.mkdtemp(dir=root.parent))
    try:
        files = {}
        for rel, source in selected.items():
            target = fit(staging / 'mount' / rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
            files[str(rel)] = digest(target)
        if validate_mount is not None:
            validate_mount(staging / 'mount')
        inventory = staging / 'inventory.json'
        inventory.write_text(json.dumps(dict(files=files, host=host), sort_keys=True), encoding='utf8')
        seal = digest(inventory)
        verify(staging, seal)
        staging.rename(root)
        return seal
    finally:
        if staging.exists():
            shutil.rmtree(long_name(staging))


def publish(root, layers, host, *, validate_mount=None):
    if root.resolve().drive.upper() != 'D:' or root.resolve() != root.absolute():
        raise ValueError('Install root must be private on D:')
    return _publish(root, layers, host, validate_mount)


def check():
    with tempfile.TemporaryDirectory(dir='D:/Games/Paldea/temp') as temp:
        base = Path(temp)
        layers = [base / 'one', base / 'two']
        for directory in layers:
            directory.mkdir()
            (directory / 'shared').write_text(directory.name)
        root = base / 'install'
        seal = publish(root, layers, {'job': 'fixture'})
        assert (root / 'mount/shared').samefile(layers[-1] / 'shared')
        verify(root, seal)
        (root / 'mount/extra').touch()
        try:
            verify(root, seal)
        except ValueError:
            return
        raise AssertionError('Unexpected member accepted')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    check()
    print('Hard-link overlay and inventory checks passed')
