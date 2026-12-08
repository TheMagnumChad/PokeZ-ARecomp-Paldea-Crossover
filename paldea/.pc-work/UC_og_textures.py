"""Recover the twelve Ogerpon mask textures from the selected SV archive."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from sv_source import fixture_or_selected, PRIVATE
from W9_archive import Game
import violet_scene_dependencies as decoder

NAME = 'w12-sv-pokemon-uc-og-textures-01'
OUT = PRIVATE / 'w12/mods' / NAME
MOD_JSON = (b'{\n "name": "%s",\n "author": "W12 batch (private)",\n "version": "0.1",\n'
            b' "description": "UC Ogerpon mask-form missing-texture layer"\n}\n' % NAME.encode())
MASK_PATH = 'pokemon/data/pm1120/pm1120_11_00/'
ARCHIVE_MEMBERS = tuple(sorted(
    [f'{MASK_PATH}pm1120_11_00_body_b0{mask}_{channel}.bntx'
     for mask in (2, 3, 4) for channel in ('alb', 'nrm')]
    + [f'{MASK_PATH}pm1120_{mask}_00_body_b_{channel}.bntx'
       for mask in (12, 13, 14) for channel in ('ao', 'nrm')]
))


def file_record(relative, body):
    return {'relative_file': relative, 'size': len(body), 'sha256': sha256(body).hexdigest()}


def check(output):
    manifest = json.loads((output / 'overlay-manifest.json').read_bytes())
    rows = [file_record('mod.json', MOD_JSON)]
    if (output / 'mod.json').read_bytes() != MOD_JSON:
        raise ValueError('UC mod metadata differs')
    for member in ARCHIVE_MEMBERS:
        relative = 'romfs/ik_' + member
        body = (output / relative).read_bytes()
        if not body.startswith(b'BNTX'):
            raise ValueError(f'Invalid UC texture: {relative}')
        rows.append(file_record(relative, body))
    if manifest != {'mod': NAME, 'files': rows}:
        raise ValueError('UC texture inventory or hashes differ')
    return {row['relative_file']: row['sha256'] for row in rows[1:]}


def ensure(source, output):
    if output.exists():
        return check(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.uc-', dir=output.parent) as directory:
        stage = Path(directory) / NAME
        rows = [file_record('mod.json', MOD_JSON)]
        decoder.MAX_BYTES = 64 * 1024 * 1024
        with Game('sv', source=source) as game:
            owners = game.owners(ARCHIVE_MEMBERS)
            for member in ARCHIVE_MEMBERS:
                pack, = owners[member]
                body = game.read(member, pack=pack)
                if not body or not body.startswith(b'BNTX'):
                    raise ValueError(f'Invalid SV texture: {member}')
                relative = 'romfs/ik_' + member
                dest = stage / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(body)
                rows.append(file_record(relative, body))
        (stage / 'mod.json').write_bytes(MOD_JSON)
        (stage / 'overlay-manifest.json').write_bytes(
            json.dumps({'mod': NAME, 'files': rows}, indent=1).encode() + b'\n')
        try:
            stage.rename(output)
        except FileExistsError:
            pass
    return check(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--private-root', type=Path,
                        default=Path(os.environ.get('W21_PRIVATE_ROOT', PRIVATE)))
    args = parser.parse_args()
    source = fixture_or_selected()
    output = source.workspace(args.private_root / 'w12') / 'mods' / NAME
    hashes = check(output) if args.check else ensure(source, output)
    print(f'UC Ogerpon textures: verified {len(hashes)} files')


if __name__ == '__main__':
    main()
