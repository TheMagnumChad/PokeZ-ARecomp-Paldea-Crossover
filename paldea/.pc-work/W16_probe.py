"""W16 (overworld behavior): read-only probe of Z-A per-species wild character packs.

Decodes the members of a few param_chr wild packs and tries candidate resource paths.
Writes only under D:/Games/Paldea/pc-agent-20261114/private/w16. No game, no lock, no saves.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W9_archive  # noqa: E402
from W9_archive import Game, fnv  # noqa: E402

OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w16')
W9_archive.OUT = OUT  # keep every write inside the W16 folder
PACKS = ['arc/param_chrdatacharacterpokemonwild_single0001_00_00.bin.trpak',
         'arc/param_chrdatacharacterpokemonwild_single0001_00_00.bfbs.trpak',
         'arc/param_chrdatacharacterpokemonwild_single0003_01_00.bin.trpak']


def candidates(stem, ext):
    bases = ['param_chr/data/character/pokemon/wild_single/', 'param_chr/data/character/pokemon/wild/single/',
             'param_chr/data/character/pokemon_wild/single/', 'param_chr/data/character/pokemon/wild/single_',
             'param_chr/data/character/pokemon/wild_single']
    return [b + stem + ext for b in bases]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    with Game('za') as game:
        for pack in PACKS:
            stem = pack.split('single')[1].split('.')[0]
            ext = '.' + pack.split('.')[-2]
            report[pack] = game.dump_pack(pack, candidates(stem, ext))
    (OUT / 'W16-probe-01.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
