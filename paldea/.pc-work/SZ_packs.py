"""Build the SZ cast from the selected copies in an isolated W24 cache."""
import argparse
import os
from pathlib import Path

import W24_extract as extract
from SZ_trials import CAST
from sv_source import fixture_or_selected, game_paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--tu', action='store_true')
    args = parser.parse_args()
    output = args.output
    source = fixture_or_selected()
    if source.game:
        from W9_archive import Game

        za, _ = game_paths()

        def read_za(paths):
            if not paths:
                return {}
            with Game('za', image=za.romfs) as game:
                owners = game.owners(paths)
                return {p: game.read(p, owners[p][0]) if owners[p] else None for p in paths}

        cache = output.parent / (output.name + '-sources')
        extract.SV_ROOT = cache / 'sv'
        extract.ZA_ROOT = cache / 'za'
        extract.READERS = {'sv': (extract.sv_read, extract.SV_ROOT), 'za': (read_za, extract.ZA_ROOT)}
    os.environ.update(W24_C3_OUT=output.name, W24_C3_REV='04', W24_C3_EXTRA='1', W24_OS_SVFILL='1')
    import W24_convert3 as converter

    if output.resolve() != converter.ROOT.resolve():
        raise ValueError('SZ W24 pack output must be in the private W24 root')
    cast = CAST
    if args.tu:
        from TU_trials import club

        cast = (*cast, *(row['pack'] for row in club(source)))
    keys = converter.keys()
    ordered = dict.fromkeys(k for key in cast for k in (keys[key]['base'], key) if k)
    for key in ordered:
        if (output / key / 'pack-manifest.json').exists():
            checked = converter.check(key)
            if checked['mismatched'] or checked['extra']:
                raise ValueError(f'SZ sealed W24 pack differs from the selected source: {key}')
        else:
            converter.stage(key)


if __name__ == '__main__':
    main()
