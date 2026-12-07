"""Assemble the closed place anchors, objective rows, and named terrain inventory."""

import hashlib
import json
import re

from O_closed_anchors import PRIVATE, write_private


def read_pinned(path, digest):
    data = (PRIVATE / path).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Changed source: {path}')
    return json.loads(data)


def terrain(inventory):
    owners = {}
    pattern = re.compile(r'arc/field_graphicterrainterrain_(\d{2}_\d{2})')
    for group in inventory['groups'].values():
        for name, _, _ in group:
            match = pattern.match(name)
            if match:
                owners.setdefault(match[1], set()).add(name)
    result = []
    for identifier, candidates in sorted(owners.items()):
        xx, yy = (int(part) for part in identifier.split('_'))
        if 0 <= xx <= 9 and yy <= 9:
            region = 'paldea'
        elif 10 <= xx <= 13 and yy <= 3:
            region = 'kitakami_catalogue_family'
        elif 20 <= xx <= 23 and yy <= 3:
            region = 'blueberry_catalogue_family'
        else:
            region = None
        bounds = [500 * xx, 500 * (xx + 1), -500 * (yy + 1), -500 * yy] if region == 'paldea' else None
        roots = sorted(name for name in candidates if name.endswith('.trtrr.trpak'))
        result.append({'tile': identifier, 'region': region, 'known_root_owners': roots,
                       'terrain_family_example': min(candidates), 'xz_bounds': bounds})
    if len(result) != 137:
        raise ValueError('Unexpected closed terrain catalogue size')
    return result


def build():
    anchors = read_pinned('chatgpt/O/closed_anchors.json',
                          'db74c39ca3fb0716112efa22ff24021f150a589ada211d76cb8f760189e98536')
    inventory = read_pinned('claude2/W4-violet-area-inventory-01.json',
                            'e9455be4e10475e0491955aefb48bb6e68c59ebc994276c53d95e767545e1720')
    source = read_pinned('chatgpt/O/map_source_01.json',
                         '0910aa81e737f9b254b00997597ab314b06edce53a19e09260d860f4686e6871')
    objectives = []
    for region in ('paldea', 'kitakami', 'blueberry'):
        table = source['tables'][region]
        for index, row in enumerate(table['data']['values']):
            objectives.append({'region': region, 'source': table['path'], 'row': index,
                               'objective': row, 'xz': None, 'tile': None,
                               'coordinate_status': 'placement_join_required'})
    if len(objectives) != 317 or len(anchors) != 3:
        raise ValueError('Input counts changed')
    return {'anchors': anchors, 'terrain': terrain(inventory), 'objective_rows': objectives,
            'unlocated_opening_route': ['Cabo Poco estate', 'Los Platos town', 'Mesagoza city proper']}


if __name__ == '__main__':
    catalogue = build()
    print(json.dumps({'counts': {name: len(rows) for name, rows in catalogue.items()},
                      'sha256': write_private('O', 'tile_catalogue_01.json', catalogue)}))
