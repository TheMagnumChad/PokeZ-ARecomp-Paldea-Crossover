"""W16 (overworld behavior): read-only extraction of per-species overworld AI data.

Z-A:    param_chr/data/character/pokemon/wild_single/<dev>_<form>_00.{bin,bfbs} plus catalogue.
Violet: world/data/pokemon/ai/pokemon_species_table/*, .../pokemon_species_behavior_data/*,
        world/data/pokemon/wild/wild_pokemon_single_data/*, wild_pokemon_common_data.bin.

Exact paths are resolved by FNV-1a 64 against each image's directory. Every write stays under
D:/Games/Paldea/pc-agent-20261114/private/w16. No game launch, no lock, no saves.
Usage: W16_extract.py [za|violet|both|za-anime]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sv_source import fixture_or_selected

from W9_archive import Game, fnv  # noqa: E402

OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w16')

DEV_MAX = 1100
FORM_MAX = 40


def za_paths():
    base = 'param_chr/data/character/pokemon/wild_single/'
    paths = ['param_chr/catalog/bin/sources/flatbuffers/character/pokemon/wild_single.data.bin']
    for dev in range(DEV_MAX):
        for form in range(FORM_MAX):
            for ext in ('.bin', '.bfbs'):
                paths.append(f'{base}{dev:04d}_{form:02d}_00{ext}')
    return paths


def violet_paths():
    paths = ['world/data/pokemon/wild/wild_pokemon_common_data/wild_pokemon_common_data.bin',
             'world/data/pokemon/ai/pokemon_ai_nature_table/pokemon_ai_nature_table_array.bfbs']
    folders = ['world/data/pokemon/ai/pokemon_species_table/',
               'world/data/pokemon/ai/pokemon_species_behavior_data/',
               'world/data/pokemon/wild/wild_pokemon_single_data/']
    for folder in folders:
        for dev in range(DEV_MAX):
            for form in range(FORM_MAX):
                for tail in range(4):
                    paths.append(f'{folder}{dev:04d}_{form:02d}_{tail:02d}.bin')
    return paths


def run(key, paths):
    with Game(key, source=fixture_or_selected(), output=OUT) as game:
        manifest = game.dump(paths)
    found = {p: v for p, v in manifest.items() if v}
    dest = game.output / 'extract-manifest-01.json'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(found, indent=1), encoding='utf-8')
    print(json.dumps({'game': key, 'requested': len(paths), 'found': len(found), 'manifest': str(dest)}))


def main(argv):
    which = argv[1] if len(argv) > 1 else 'both'
    if which in ('za', 'both'):
        run('za', za_paths())
    if which in ('sv', 'violet', 'both'):
        run('sv', violet_paths())
    if which == 'za-anime':
        with Game('za', output=OUT) as game:
            manifest = {p: v for p, v in game.dump(za_anime_paths()).items() if v}
        (OUT / 'za' / 'extract-anime-manifest-01.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
        print(json.dumps({'game': 'za', 'anime_found': len(manifest)}))



def za_anime_paths():
    """Z-A per-species locomotion anim sets (ground/water/sky) and their catalogue + anim_param table."""
    base = 'param_chr/data/character/anime/chara_anime/'
    paths = ['param_chr/catalog/bin/sources/flatbuffers/character/anime/chara_anime.data/poke.bin',
             'param_chr/data/character/anime/anim_param/anim_param_array.bin',
             'param_chr/data/character/anime/anim_param/anim_param_array.bfbs']
    for dev in range(DEV_MAX):
        for form in range(FORM_MAX):
            for ext in ('.bin', '.bfbs'):
                paths.append(f'{base}{dev:04d}_{form:02d}_00{ext}')
    return paths



if __name__ == '__main__':
    main(sys.argv)
