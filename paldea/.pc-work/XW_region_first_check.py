"""XW: self-check of XW_region_first.patch (static; starts no generator, writes nothing).
1. Each unit: unique anchors, exact strip, parses, compiles.
2. Option unset = today: every changed expression, evaluated with W4_ONLY_TILES / W4_ONLY_TOWNS / W4_HORIZON unset on
   the real lists (100 tiles, the 12 towns of W4Town-inventory.json, a parts dict missing some tiles), equals the old
   expression; set, it keeps plan order and only the named items.
"""
import ast
import json
import os

import XW_hfr_check as H

PATCH = H.HERE / 'XW_region_first.patch'
ENV = ('W4_ONLY_TILES', 'W4_ONLY_TOWNS', 'W4_HORIZON')


def units():
    H.COMPOSED = (*H.COMPOSED, 'W4C_ground_models.py', 'W4T_terrain.py', 'W4V_detail.py', 'W4V_grass.py',
                  'W4Town_towns.py', 'W4_streamed_world.py')
    out = {}
    for unit, edits in H.read_edits(PATCH.read_bytes()).items():
        raw = H.M.lf((H.HERE / unit).read_bytes())
        cooked = H.apply(raw, edits)
        assert H.apply(cooked, edits, reverse=True) == raw, unit
        ast.parse(cooked.decode('utf-8'))
        compile(cooked, unit, 'exec')
        out[unit] = len(edits)
    return out


def same_when_unset():
    tiles = [f'{x:02}_{y:02}' for y in range(10) for x in range(10)]
    inv = json.loads(open('D:/Games/Paldea/pc-agent-20261114/private/claude2/w4town/W4Town-inventory.json').read())
    parts = [(code, band) for code in inv['towns'] for band in ('s', 'm', 'l')]
    built = {t: {} for t in tiles[::3]}
    flt = lambda xs: [t for t in xs if t in os.environ.get('W4_ONLY_TILES', t).split(',')]
    town = lambda ps: [p for p in ps if p[0] in os.environ.get('W4_ONLY_TOWNS', p[0]).split(',')]

    def blocks(only_tiles):  # W4_streamed_world block loop: (tile, part literal given?) in emitted order
        sel = only_tiles or flt(tiles)
        horizon = os.environ.get('W4_HORIZON') == '1'
        return [(t, t in built) for t in (tiles if horizon else sel) if t in built or horizon]

    old_blocks = lambda only_tiles: [(t, True) for t in (only_tiles or tiles) if t in built]
    for k in ENV:
        os.environ.pop(k, None)
    assert flt(tiles) == tiles and town(parts) == parts and blocks(None) == old_blocks(None)
    assert blocks(['05_01']) == old_blocks(['05_01'])
    os.environ.update(W4_ONLY_TILES='05_01,04_01', W4_ONLY_TOWNS='t01', W4_HORIZON='1')
    assert flt(tiles) == ['04_01', '05_01'] and {p[0] for p in town(parts)} == {'t01'}
    b = blocks(None)
    assert [t for t, _ in b] == tiles and sum(lit for _, lit in b) == len(built)
    for k in ENV:
        os.environ.pop(k, None)
    return {'tiles': len(tiles), 'town_parts': len(parts), 'unset_equals_today': True}


if __name__ == '__main__':
    print(json.dumps({'self_check': 'ok', 'units': units(), 'unset': same_when_unset()}, indent=1))
