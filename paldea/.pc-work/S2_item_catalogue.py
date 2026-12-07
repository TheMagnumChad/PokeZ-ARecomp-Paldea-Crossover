"""Verify which crosswalk entries have an original Z-A item catalogue row."""

from collections import Counter
from hashlib import sha256
import json

from O_catalogue import read_pinned
from O_closed_anchors import PRIVATE, write_private
from violet_scene_selector import _Budget, _Reader


SOURCE = 'mega-delibird-integration-01/source/1d68db6dde838d23.bin'
DIGEST = 'b160630d4d1ae39ee4afe48e68031778f3e6cd637a4ee1be06a70569ae2740c8'


def build():
    old = read_pinned('chatgpt/S2/item_crosswalk_01.json',
                      '673b4eb8d40626f0d0e4d2ef7f233ff98fa01809036216ed0a903e5c30210d77')
    raw = (PRIVATE / SOURCE).read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError('Exact original Z-A item catalogue changed')
    reader = _Reader(memoryview(raw), _Budget())
    items = {}
    for at in reader.root.vector(0, 600, required=True):
        row = reader.table(at)
        key = row.scalar(0, 'i', 0)
        if key in items:
            raise ValueError('Duplicate original native item ID')
        items[key] = row.scalar(11, 'i', 0)
    if len(items) != 535:
        raise ValueError('Exact original Z-A item catalogue row count changed')

    by_family = Counter()
    for item in old['rows']:
        numeric_hit = item['violet_id'] in items
        item['za_same_numeric_item_index_exists'] = numeric_hit
        item['za_same_symbol_has_stock_catalogue_row'] = item['za_id'] is not None and numeric_hit
        if item['za_same_symbol_has_stock_catalogue_row']:
            by_family[item['source_family'] or 'other'] += 1
        if item['source_family'] == 'technical_machine' and item['za_same_symbol_has_stock_catalogue_row']:
            item['za_stock_taught_move'] = items[item['za_id']]
            if not item['za_stock_taught_move']:
                raise ValueError('Stock TM record lacks a taught move')
    if by_family['technical_machine'] != 160:
        raise ValueError('Exact native TM membership changed')
    old['za_catalogue_same_symbol_matches'] = dict(by_family)
    old['za_stock_catalogue_sha256'] = DIGEST
    return old


if __name__ == '__main__':
    data = build()
    print(json.dumps({'registered': data['za_catalogue_same_symbol_matches'],
                      'sha256': write_private('S2', 'item_crosswalk_02.json', data)}))
