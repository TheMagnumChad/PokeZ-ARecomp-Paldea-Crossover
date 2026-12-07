"""Materialize the checked EF14 and PG overlays together under private ET staging."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import PG_progression as pg
import W25_combined as gyms


def assemble(root, profile, gate, event=None):
    name = f'{profile}-{gate}'
    lower = root / name
    overlay = root / ('pg2' if pg.w.TF20 else 'pg') / name
    manifest = json.loads((lower / 'manifest.json').read_bytes())
    progression = json.loads((overlay / 'manifest.json').read_bytes())
    if progression['w25_sha256'] != pg.w.sha((lower / 'manifest.json').read_bytes()):
        raise ValueError('PG input differs from selected gym stage')
    event = event or pg.w.PRIVATE / f'chatgpt/CH/{profile}-04-gated/mods/ch-paldea-services/romfs' / gyms.menu.EVENT
    final = root / ('effective2' if pg.w.TF20 else 'effective') / name
    final.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=final.parent) as scratch:
        stage = Path(scratch) / 'stage'
        for key in sorted(manifest['files'].keys() | progression['files'].keys()):
            upper = progression['files'].get(key)
            source = pg.g._long((overlay if upper else lower) / 'romfs' / key)
            previous = manifest['files'].get(key, {})
            if upper:
                if previous and upper['before'] != previous['sha256']:
                    raise ValueError(f'Conflicting PG member {key}')
                manifest['files'][key] = dict(previous, bytes=upper['bytes'], sha256=upper['sha256'])
            dest = pg.g._long(stage / 'romfs' / key)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.hardlink_to(source)
        for key, meta in progression['boss']['files'].items():
            source = pg.g._long(overlay / 'boss/romfs' / key)
            if pg.w.sha(source.read_bytes()) != meta['sha256']:
                raise ValueError(f'Changed boss member {key}')
            dest = pg.g._long(stage / 'boss/romfs' / key)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.hardlink_to(source)
        manifest['progression'] = progression
        (stage / 'manifest.json').write_bytes(pg.cl.json_bytes(manifest))
        gyms.check(stage, event, profile)
        if final.exists():
            if (final / 'manifest.json').read_bytes() != (stage / 'manifest.json').read_bytes():
                raise ValueError('Existing ET stage differs')
            gyms.check(final, event, profile)
        else:
            stage.rename(final)


if __name__ == '__main__':
    import sys
    root = 'chatgpt/ET/r1' + (pg.w.TALK_SUFFIX if pg.w.TF20 else '')
    assemble(pg.w.PRIVATE / root, pg.w.PROFILE, sys.argv[-1])
