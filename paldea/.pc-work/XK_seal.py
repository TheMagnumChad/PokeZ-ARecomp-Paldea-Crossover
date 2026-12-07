"""Seal the private XK overlay and enumerate the exact locator dependency."""
import csv
from hashlib import file_digest
import json
import os
from pathlib import Path

from VZ_locators02 import rows
from W9_archive import Game

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIVATE / 'w12-xk-forms-01'
TEMP = Path('D:/Games/Paldea/temp')


def main():
    with (OUT / 'evidence.tsv').open(newline='', encoding='utf-8') as f:
        keys = [(int(r['species']), int(r['form'])) for r in csv.DictReader(f, delimiter='\t')
                if r['case'] == 'sv']
    catalogue = rows(OUT / 'romfs')
    current = PRIVATE / 'w12-locators-02/romfs'
    paths = {}
    for key in keys:
        for ref in catalogue[key]:
            folder, skel = ref.split('/')[-2:]
            path = f'ik_pokemon/data/{folder[:6]}/{folder}/locators/{Path(skel).stem}_eff.trskl'
            if not any((root / path).is_file() for root in (
                    current, OUT / 'romfs', PRIVATE / 'w12/za-root',
                    PRIVATE / 'w12/mods/w12-sv-pokemon-03-pw/romfs')):
                paths.setdefault(path, []).append(key)
    (TEMP / 'xk-locator-requests.json').write_text(json.dumps(paths, indent=2), encoding='utf-8')
    romfs = OUT / 'romfs'
    # Identical Alcremie geometry buffers can share storage under their native variant filenames.
    buffers = {}
    shared = 0
    for path in sorted((romfs / 'ik_pokemon/data/pm0925').rglob('*.trmbf')):
        with path.open('rb') as f:
            digest = file_digest(f, 'sha256').digest()
        previous = buffers.setdefault(digest, path)
        if not path.samefile(previous):
            pending = path.with_suffix('.xk-link')
            pending.unlink(missing_ok=True)
            os.link(previous, pending)
            os.replace(pending, path)
            shared += 1
    manifest = {}
    for path in sorted(romfs.rglob('*')):
        if path.is_file():
            with path.open('rb') as f:
                manifest[path.relative_to(romfs).as_posix()] = {
                    'bytes': path.stat().st_size, 'sha256': file_digest(f, 'sha256').hexdigest()}
    model_files = [name for name in manifest if name.startswith('ik_pokemon/data/')]
    with Game('za') as stock:
        overlaps = [name for name, packs in stock.owners(model_files).items() if packs]
    if overlaps:
        raise ValueError(f'Overlay asset paths also exist in the stock archive: {overlaps[:10]}')
    print(f'Zero stock archive asset collisions; {shared} identical Alcremie buffers linked')
    (OUT / (OUT.name + '.json')).write_text(json.dumps({'files': manifest}, indent=2), encoding='utf-8')
    print(f'{len(manifest)} overlay files; {len(paths)} requested effect locators')


if __name__ == '__main__':
    main()


