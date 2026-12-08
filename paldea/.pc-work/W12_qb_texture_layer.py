"""Build and mount only the 27 QB-restored W12 texture assets from the private source overlay."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sys

HERE = Path(__file__).resolve().parent
from W12_mount import MODS
from sv_source import PRIVATE

SOURCE = PRIVATE / 'w12/mods/w12-sv-pokemon-qb-01'
OUTPUT = MODS / 'w12-sv-pokemon-qb-textures-01'
REFS = Path(os.environ.get('PALDEA_QB_REFS', PRIVATE.parent.parent / 'temp/qb-refs.tsv'))
SOURCE_MANIFEST_SHA = 'b570a4305afc681e3a511a0223d7623681aef20db937dfe2c41f29d6afb3d723'
LAYER_MANIFEST_SHA = '5ee5a86e77334c5005e3246d91b658de2d4189dfdabc9ff3915ad99a1387541d'
MOD_JSON = (b'{\n "name": "w12-sv-pokemon-qb-textures-01",\n "author": "W12 batch (private)",\n'
            b' "version": "0.1",\n "description": "QB missing-texture repair layer"\n}\n')


def sha_file(path):
    h = sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def inventory():
    raw = (SOURCE / 'overlay-manifest.json').read_bytes()
    if sha256(raw).hexdigest() != SOURCE_MANIFEST_SHA:
        raise ValueError('QB source overlay manifest changed; review and repin before use')
    source = json.loads(raw)
    by_path = {row['relative_file']: row for row in source['files']}
    assets = set()
    with REFS.open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            match = re.match(r'([^ ]+) -> ([^ ]+)', row['ref'])
            if match:
                assets.add('romfs/' + (Path(match.group(1)).parent / match.group(2)).as_posix())
    if len(assets) != 27 or any(not p.endswith('.bntx') for p in assets):
        raise ValueError('QB references no longer resolve to exactly 27 texture assets')
    rows = []
    for rel in sorted(assets):
        row = by_path.get(rel)
        path = SOURCE / rel
        if not row or not path.is_file() or (path.stat().st_size, sha_file(path)) != (row['size'], row['sha256']):
            raise ValueError('QB texture asset does not match its source manifest: ' + rel)
        rows.append({'relative_file': rel, 'size': row['size'], 'sha256': row['sha256']})
    return rows


def layer_manifest(rows):
    files = [{'relative_file': 'mod.json', 'size': len(MOD_JSON), 'sha256': sha256(MOD_JSON).hexdigest()}, *rows]
    return json.dumps({'mod': OUTPUT.name, 'source_manifest_sha256': SOURCE_MANIFEST_SHA, 'files': files},
                      indent=1).encode('utf-8') + b'\n'


def check():
    rows = inventory()
    raw = (OUTPUT / 'overlay-manifest.json').read_bytes()
    if sha256(raw).hexdigest() != LAYER_MANIFEST_SHA:
        raise ValueError('QB texture layer manifest is not pinned')
    if raw != layer_manifest(rows):
        raise ValueError('QB texture layer inventory differs from the reviewed source paths')
    for row in [{'relative_file': 'mod.json', 'size': len(MOD_JSON), 'sha256': sha256(MOD_JSON).hexdigest()}, *rows]:
        path = OUTPUT / row['relative_file']
        if not path.is_file() or (path.stat().st_size, sha_file(path)) != (row['size'], row['sha256']):
            raise ValueError('QB texture layer file changed: ' + row['relative_file'])
    return {'files': 28, 'textures': len(rows), 'manifest_sha256': LAYER_MANIFEST_SHA}


def build():
    rows = inventory()
    if OUTPUT.exists():
        return check()
    tmp = OUTPUT.with_name(OUTPUT.name + '.building')
    if tmp.exists():
        shutil.rmtree(tmp)
    (tmp / 'romfs').mkdir(parents=True)
    (tmp / 'mod.json').write_bytes(MOD_JSON)
    for row in rows:
        src, dst = SOURCE / row['relative_file'], tmp / row['relative_file']
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    (tmp / 'overlay-manifest.json').write_bytes(layer_manifest(rows))
    os.replace(tmp, OUTPUT)
    return {'files': 28, 'textures': len(rows), 'manifest_sha256': sha_file(OUTPUT / 'overlay-manifest.json')}


def mount(data):
    result = check()
    target = Path(data) / 'mods' / OUTPUT.name
    target.mkdir(parents=True, exist_ok=False)
    for row in [{'relative_file': 'mod.json'}, *inventory()]:
        src, dst = OUTPUT / row['relative_file'], target / row['relative_file']
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(src, dst)
        except OSError:
            shutil.copyfile(src, dst)
    shutil.copyfile(OUTPUT / 'overlay-manifest.json', target / 'overlay-manifest.json')
    return {'mod': OUTPUT.name, **result}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--ensure', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        print(json.dumps(build() if args.ensure else check()))
    except Exception as exc:
        print(f'W12 QB texture layer: {exc}', file=sys.stderr)
        raise SystemExit(1)
