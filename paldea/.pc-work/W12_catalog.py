"""W12 (SV-only Pokemon assets): read-only extraction of both games' Pokemon resource catalogues.

Z-A:    ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog
Violet: pokemon/catalog/catalog/poke_resource_table.trpmcatalog
Writes only under D:/Games/Paldea/pc-agent-20261114/private/w12. No game, no lock, no saves.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sv_source import fixture_or_selected
from W9_archive import Game  # noqa: E402

OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')
PATHS = {'za': 'ik_pokemon/catalog/catalog/poke_resource_table.trpmcatalog',
         'sv': 'pokemon/catalog/catalog/poke_resource_table.trpmcatalog'}


def main():
    for key, path in PATHS.items():
        with Game(key, source=fixture_or_selected(), output=OUT) as game:
            print(key, json.dumps(game.dump([path])))


if __name__ == '__main__':
    main()
