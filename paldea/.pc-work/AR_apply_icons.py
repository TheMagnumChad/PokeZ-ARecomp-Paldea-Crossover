"""Verify the AR layer and install it into a fresh, private W12 QA mount."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W16_flatwalk import Walk
from sv_source import fixture_or_selected

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SOURCE = fixture_or_selected()
W12 = SOURCE.workspace(PRIVATE / 'w12')
STAGE = W12 / 'icons-ar-01'
BASE = W12 / 'mods/w12-sv-pokemon'
QA = PRIVATE / 'unified-za-qa'
CATALOG = 'ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog'
MANIFEST = 'overlay-manifest.json'
MANIFEST_SHA = '1a41dc05abd64c6a857b0f1967fc462167f1426f043c6af707436758d319876e'
PATH_PATTERN = re.compile(r'romfs/ik_pokemon/data/(pm\d{4})/(\1_\d{2}_\d{2})/icon/\2_\d{2}_[01]\.bntx')


def catalogue(data):
    rows = {}
    for row in Walk(data).root()['f1']:
        key = row['f0']
        if not key.get('f0') or key.get('f2'):
            continue
        ident = (key['f0'], key.get('f1', 0))
        if ident in rows:
            raise ValueError(f'duplicate resource row {ident}')
        rows[ident] = row
    return rows


def paths(model, icon):
    directory, filename = icon.rsplit('/', 1)
    if model.rsplit('/', 1)[0] != directory or not filename.endswith('.bntx'):
        raise ValueError(f'icon and model directories differ: {model}, {icon}')
    return [f'romfs/ik_pokemon/data/{directory}/icon/{filename[:-5]}_{variant}.bntx' for variant in (0, 1)]


def layer():
    raw = (STAGE / MANIFEST).read_bytes()
    if not SOURCE.game and sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError('AR manifest hash mismatch')
    manifest = json.loads(raw)
    if manifest.get('sv_identity') != SOURCE.identity():
        raise ValueError('AR icon layer belongs to a different SV source')
    files = {}
    for row in manifest['files']:
        rel = row['relative_file']
        if rel in files or not PATH_PATTERN.fullmatch(rel):
            raise ValueError(f'invalid AR layer path: {rel}')
        source = STAGE / rel
        if source.resolve(strict=True) != source:
            raise ValueError(f'redirected AR layer path: {rel}')
        body = source.read_bytes()
        if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
            raise ValueError(f'AR layer file changed: {rel}')
        files[rel] = (row, body)
    return manifest, files


def apply(data, *, include_forms=False, include_custom=True):
    """Run after the W12 mount and before boot. Atomic replacements preserve hard-linked sources."""
    data = Path(data).resolve(strict=True)
    if (data.name != 'data' or data.parent.parent != QA or data.parent.name.startswith('_')
            or (data.parent / 'receipt.json').exists()):
        raise ValueError('expected a fresh private unified-za-qa/<label>/data directory')
    dest = data / 'mods' / BASE.name
    if dest.resolve(strict=True) != dest or json.loads((dest / 'mod.json').read_bytes())['name'] != BASE.name:
        raise ValueError('expected a private W12 species mount')

    manifest, files = layer()
    mounted_catalog = dest / 'romfs' / CATALOG
    catalog = catalogue(mounted_catalog.read_bytes())
    pending = {}
    unchanged = 0
    for rel, (row, body) in files.items():
        if row['group'] == 'remapped_form' and not include_forms:
            continue
        if row['group'] == 'custom' and not include_custom:
            continue
        key = (row['za_species'], row['form'])
        entry = catalog.get(key)
        if (not entry or rel not in paths(entry['f1'], entry['f6'])
                or not (dest / 'romfs/ik_pokemon/data' / entry['f1']).is_file()):
            raise ValueError(f'W12 model or icon reference missing for {key}: {rel}')
        target = dest / rel
        if target.resolve() != target:
            raise ValueError(f'redirected W12 icon target: {rel}')
        if target.is_file() and sha256(target.read_bytes()).hexdigest() == row['sha256']:
            unchanged += 1
        else:
            pending[target] = body

    for target, body in pending.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        stream = NamedTemporaryFile(dir=target.parent, suffix='.ar-tmp', delete=False)
        temporary = Path(stream.name)
        try:
            with stream:
                stream.write(body)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    return {'written': len(pending), 'already_applied': unchanged,
            'manifest_sha256': sha256((STAGE / MANIFEST).read_bytes()).hexdigest(), 'forms_included': include_forms,
            'staged_files': len(manifest['files'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true')
    action.add_argument('--data', type=Path, metavar='PRIVATE_QA_DATA')
    parser.add_argument('--include-forms', action='store_true')
    args = parser.parse_args()
    if args.check:
        manifest, files = layer()
        result = {'manifest_sha256': sha256((STAGE / MANIFEST).read_bytes()).hexdigest(),
                  'files': len(files), 'coverage': manifest['coverage']}
    else:
        result = apply(args.data, include_forms=args.include_forms)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
