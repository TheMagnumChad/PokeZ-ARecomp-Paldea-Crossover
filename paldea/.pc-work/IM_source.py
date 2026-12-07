from pathlib import Path
import re

import HH_lua54 as lua
import W25_inventory as inventory
from sv_source import fixture_or_selected
from W9_archive import Game


def disassemble(output):
    """Extract matching Violet functions into private staging for instruction-level review."""
    with Game('sv', source=fixture_or_selected()) as game:
        root = lua.load(inventory.lua_strings(game)[0])
    gym = re.compile(r'gym_(?:mizu|normal|ghost|esper)|auction|seri_', re.I)
    count = 0
    with output.open('w', encoding='utf8') as stream:
        for path, function in lua.walk(root):
            if any(isinstance(key, str) and gym.search(key) for key in function.k):
                print(path, function.line, *lua.dis(function), sep='\n', file=stream)
                count += 1
    return count


if __name__ == '__main__':
    print(disassemble(Path('D:/Games/Paldea/temp/im-source.txt')))
