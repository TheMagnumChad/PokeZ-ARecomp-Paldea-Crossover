"""W17 (Pokédex conversion): read-only extraction of the Pokédex text and data of Z-A and Violet.

Pulls, for every language, the message files the Pokédex page reads (names, forms, category,
height, weight, entries A/B, UI text, habitat text) plus the dex data tables, from the private
romfs images. Exact paths resolve by FNV-1a 64 against each pack directory (W9_archive).
Every write stays under D:/Games/Paldea/pc-agent-20261114/private/w17. No game, no lock, no saves.
Usage: W17_extract.py [za|violet|both]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sv_source import fixture_or_selected
from W9_archive import Game  # noqa: E402

OUT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w17')

LANGS = {'za': ['English', 'French', 'German', 'Italian', 'JPN', 'JPN_KANJI', 'Korean', 'LATAM',
                'Simp_Chinese', 'Spanish', 'Trad_Chinese'],
         'violet': ['English', 'French', 'German', 'Italian', 'JPN', 'JPN_KANJI', 'Korean',
                    'Simp_Chinese', 'Spanish', 'Trad_Chinese']}
COMMON = ['monsname', 'zkn_form', 'zkn_height', 'zkn_type', 'zkn_weight', 'zukan_comment_A',
          'zukan_comment_B', 'pokedex', 'another_name']
VIOLET_ONLY = ['bunpu_comment_A', 'bunpu_comment_B', 'bunpu_comment_dlc1_A', 'bunpu_comment_dlc1_B',
               'bunpu_comment_dlc2_A', 'bunpu_comment_dlc2_B']
SORT = ['monsname_initial_index', 'monsname_initial_to_sort', 'monsname_sort_table']
DATA = {'za': ['avalon/data/personal_array.bin',
               'world/exl/pokedex_contents_data/pokedex_contents_data/pokedex_contents_data.bin',
               'world/exl/pokedex_contents_data/pokedex_contents_data/pokedex_contents_data.bfbs',
               'world/exl/pokemon_icon_offset/pokemon_icon_offset/pokemon_icon_offset.bin',
               'world/exl/pokedex_contents_data/pokedex_mega_contents_data/pokedex_mega_contents_data.bin',
               'world/exl/pokedex_check_has_stone_data/pokedex_check_has_stone_data/pokedex_check_has_stone_data.bin',
               'world/exl/pokedex_not_complete_target_data/pokedex_not_complete_target_data/pokedex_not_complete_target_data.bin',
               'world/exl/pokedex_sp_distribution_data/pokedex_sp_distribution_data/pokedex_sp_distribution_data.bin',
               'world/ik_data/ui/pokedex/black_list_main/black_list_main_array.bin',
               'world/ik_data/ui/pokedex/black_list_main/black_list_main_array.bfbs'],
        'violet': ['avalon/data/personal_array.bin']}


def paths(key):
    root = 'ik_message' if key == 'za' else 'message'
    names = COMMON + (VIOLET_ONLY if key == 'violet' else [])
    out = []
    for lang in LANGS[key]:
        for name in names:
            for ext in ('.dat', '.tbl'):
                out.append(f'{root}/dat/{lang}/common/{name}{ext}')
        for name in SORT:
            out.append(f'{root}/sort/{lang}/{name}.dat')
    return out + DATA[key]


def run(key):
    source = fixture_or_selected()
    wanted = paths('za' if key == 'za' else 'violet')
    with Game(key, source=source, output=OUT) as game:
        manifest = game.dump(wanted)
    found = {p: v for p, v in manifest.items() if v}
    dest = game.output / 'extract-manifest-01.json'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    print(json.dumps({'game': key, 'requested': len(wanted), 'found': len(found),
                      'missing': [p for p, v in manifest.items() if not v and 'English' in p or
                                  (not v and '/data/' in p and 'message' not in p)]}))


if __name__ == '__main__':
    import argparse
    import W17_edition

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('which', choices=('za', 'sv', 'violet', 'both'), nargs='?', default='both')
    parser.add_argument('--config')
    parser.add_argument('--launcher-root')
    args = parser.parse_args()
    W17_edition.resolve(sys.argv[1:])
    for key in (['za', 'sv'] if args.which == 'both' else ['sv' if args.which == 'violet' else args.which]):
        run(key)
