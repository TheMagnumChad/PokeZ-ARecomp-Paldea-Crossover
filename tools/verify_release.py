"""Check an authored launcher source ZIP against reviewed local files."""
import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = {'Open Crossover.cmd', 'tools/crossover.py', 'tools/crossover_game_paths.py',
         'tools/BH_stack.py', 'tools/verify_release.py'}


def file_hash(stream):
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        digest.update(block)
    return digest


def allowed(name):
    if name not in FILES:
        raise ValueError(f'Unapproved archive path: {name}')


def verify(path):
    with ZipFile(path) as archive:
        names = archive.namelist()
        for name in names:
            allowed(name)
        if len(names) != len(FILES) or set(names) != FILES:
            raise ValueError('Missing or duplicate archive members')
        for name in names:
            source = ROOT / name
            info = archive.getinfo(name)
            if info.file_size != source.stat().st_size or info.external_attr >> 28 == 10:
                raise ValueError(f'Invalid member: {name}')
            with archive.open(info) as member, source.open('rb') as original:
                if file_hash(member).digest() != file_hash(original).digest():
                    raise ValueError(f'Changed content: {name}')


def require_authored_members(recipe, expected):
    manifest = ROOT / 'tools/release-manifests' / (recipe + '.json')
    for name, digest in json.loads(manifest.read_text()).items():
        if expected.get(name) != digest:
            raise ValueError(f'Missing or changed reviewed release member: {name}')


EF15_RECIPES = ('windows', 'macos-app')


def reviewed_inventory(recipe):
    path = ROOT / 'tools/release-manifests' / (recipe + '.inventory.json')
    if not path.is_file():
        raise ValueError(f'Missing reviewed release inventory: {path.name}')
    entries = json.loads(path.read_text(encoding='utf-8'))
    require_authored_members(recipe, entries)
    return entries


def verify_tree(root, recipe):
    # Manifests are reviewed release inputs stored outside the staged payload.
    manifest = Path(os.environ['PALDEA_RELEASE_ALLOWLISTS']) / (recipe + '.json')
    expected = json.loads(manifest.read_text(encoding='utf-8'))
    if not isinstance(expected, dict) or not expected or not root.is_dir() or root.is_symlink():
        raise ValueError('Missing release tree or reviewed allowlist')
    if recipe in EF15_RECIPES and expected != reviewed_inventory(recipe):
        raise ValueError(f'Staging allowlist differs from reviewed inventory: {recipe}')
    pending = [root]
    seen = set()
    while pending:
        for path in pending.pop().iterdir():
            name = path.relative_to(root).as_posix()
            if name not in expected:
                raise ValueError(f'Unapproved release member: {name}')
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                if recipe in ('windows', 'za-windows'):
                    raise ValueError(f'Unsupported Windows release link: {name}')
                value = 'link:' + os.readlink(path)
            elif getattr(path, 'is_junction', lambda: False)():
                raise ValueError(f'Unexpected junction: {name}')
            elif stat.S_ISDIR(mode):
                value = 'dir'
                pending.append(path)
            elif stat.S_ISREG(mode):
                with path.open('rb') as member:
                    value = file_hash(member).hexdigest()
            else:
                raise ValueError(f'Unsupported release member: {name}')
            if expected[name] != value:
                raise ValueError(f'Changed release member: {name}')
            seen.add(name)
    if seen != set(expected):
        raise ValueError('Missing release members: ' + ', '.join(sorted(set(expected) - seen)))


def check_recipes():
    pack = re.compile(r'\b(?:zip -[a-z]*q|tar.exe -a -cf|dpkg-deb .*--build|hdiutil create|Compress-Archive|APPIMAGE_EXTRACT_AND_RUN=1 ARCH=)', re.I)
    missing = []
    for path in [ROOT / 'Makefile', *(ROOT / 'tools').rglob('*.sh'), *(ROOT / 'tools').rglob('*.ps1')]:
        lines = path.read_text(encoding='utf-8').splitlines()
        for i, line in enumerate(lines):
            if line.lstrip().startswith('#') or not pack.search(line):
                continue
            # The Windows Make recipe has two archivers in the same guarded branch.
            previous = i - (2 if line.lstrip().startswith('else /c/Windows/System32/tar.exe') else 1)
            if previous < 0 or 'tools/verify_release.py --tree' not in lines[previous]:
                missing.append(f'{path.relative_to(ROOT)}:{i + 1}')
    bundle = (ROOT / 'tools/bundle_macos.sh').read_text()
    if '--recipe macos-app' not in bundle:
        missing.append('tools/bundle_macos.sh')
    if missing:
        raise ValueError('Uncovered release recipes: ' + ', '.join(missing))


def check():
    for recipe in ('windows', 'macos-app'):
        manifest = ROOT / 'tools/release-manifests' / (recipe + '.json')
        entries = json.loads(manifest.read_text())
        require_authored_members(recipe, entries)
        entries.pop(next(iter(entries)))
        try:
            require_authored_members(recipe, entries)
        except ValueError:
            pass
        else:
            raise AssertionError('Missing authored member passed')

    for name in FILES:
        if not (ROOT / name).is_file():
            raise ValueError(name)
    for forbidden in ('tools/helper/romfs/file', 'tools/helper/prod.keys', '../tools/crossover.py'):
        try:
            allowed(forbidden)
        except ValueError:
            continue
        raise AssertionError(forbidden)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true')
    action.add_argument('--archive', type=Path)
    action.add_argument('--tree', type=Path)
    parser.add_argument('--recipe', choices=('windows', 'macos-app', 'macos-dmg', 'linux-appimage', 'za-windows', 'za-appimage', 'za-linux-zip', 'za-deb'))
    args = parser.parse_args()
    if args.tree:
        if not args.recipe:
            parser.error('--tree requires --recipe')
        verify_tree(args.tree, args.recipe)
    if args.check:
        check_recipes()
        for recipe in EF15_RECIPES:
            reviewed_inventory(recipe)
            stage = os.environ.get('PALDEA_RELEASE_TREES')
            if not stage:
                parser.error('--check requires PALDEA_RELEASE_TREES with staged recipe directories')
            verify_tree(Path(stage) / recipe, recipe)
    check()
    if args.archive:
        verify(args.archive)
    print('Release allowlist check passed.')
