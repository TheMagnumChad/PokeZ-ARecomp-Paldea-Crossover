"""Static Violet map sources and exact terrain tile arithmetic. Outputs stay on D:."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIVATE / 'chatgpt/O'
OWNER = 'arc/worlddatauiitem_machinelottery_ratelottery_rate_array.bin.trpak'
OWNER_EXTENT = (4_619_974_432, 420_000)
TABLES = {
    'paldea': 'ymap_destination_data',
    'kitakami': 'ymap_destination_dlc1_data',
    'blueberry': 'ymap_destination_dlc2_data',
    'place_names': 'ymap_place_name_data',
}
WORLD_PATHS = [
    f'world/data/ui/ymap/{stem}/{stem}_array' for stem in
    ('ymap_place_name_data', 'ymap_place_name_dlc1_data', 'ymap_place_name_dlc2_data')
] + [
    f'world/data/ui/map_icon_data/{stem}/{stem}_array' for stem in
    ('ui_map_icon_data', 'on_cursor_data_town', 'town_shop_tag')
] + [
    f'world/data/field/area{suffix}/field_{kind}_area{suffix}/field_{kind}_area{suffix}_array'
    for suffix in ('', '_su1', '_su2') for kind in ('main', 'sub')
]


def tile(x, z):
    if not (math.isfinite(x) and math.isfinite(z) and x >= 0 and z <= 0):
        return None
    xx, yy = math.floor(x / 500), math.floor(-z / 500)
    return f'{xx:02}_{yy:02}'


def capture(world_places=False):
    from W9_flat import Schema
    from violet_lighthouse_map_tile_owners import IMAGE, PACK_EXTENT, ROMFS_SIZE
    from violet_scene_dependencies import Archive, _Budget, archive_members, fnv

    budget = _Budget()
    budget.deadline = monotonic() + 1.45
    if IMAGE.stat().st_size != ROMFS_SIZE:
        raise ValueError('Unexpected Violet source image size')
    tables = {}
    paths = {key: f'world/data/ui/ymap/{stem}/{stem}_array' for key, stem in TABLES.items()}
    if world_places:
        paths = {path.rsplit('/', 1)[-1]: path for path in WORLD_PATHS}
        owners = archive_members(IMAGE, ROMFS_SIZE, {fnv(path + ext) for path in paths.values()
                                                   for ext in ('.bin', '.bfbs')}, budget)
    with IMAGE.open('rb') as stream:
        archive = Archive(IMAGE, stream, budget)
        if (archive.start, archive.end - archive.start) != PACK_EXTENT or archive.packs.get(fnv(OWNER)) != OWNER_EXTENT:
            raise ValueError('Unexpected Violet map owner extent')
        for key, path in paths.items():
            hashes = [fnv(path + ext) for ext in ('.bin', '.bfbs')]
            owner_pair = [OWNER, OWNER]
            if world_places:
                hits = [owners[member] for member in hashes]
                if any(len(found) != 1 for found in hits):
                    tables[key] = {'path': path, 'status': 'no_unique_data_and_schema_pair'}
                    continue
                owner_pair = [found[0] if found[0].startswith('arc/') else 'arc/' + found[0] for found in hits]
            _, data = archive.member(owner_pair[0], hashes[0], decode=True)
            _, reflection = archive.member(owner_pair[1], hashes[1], decode=True)
            if data is None or reflection is None:
                tables[key] = {'path': path, 'status': 'pair_absent_from_exact_owner'}
                continue
            schema = Schema(reflection)
            values = schema.decode(data)
            tables[key] = {
                'path': path, 'status': 'decoded', 'data_sha256': hashlib.sha256(data).hexdigest(),
                'reflection_sha256': hashlib.sha256(reflection).hexdigest(),
                'root': schema.root_name, 'schema': schema.describe(), 'data': values, 'owners': owner_pair,
            }
        for key, count in (('paldea', 150), ('kitakami', 85), ('blueberry', 82)):
            if not world_places and len(tables[key]['data']['values']) != count:
                raise ValueError(f'Unexpected sealed destination count for {key}')
    OUT.mkdir(parents=True, exist_ok=True)
    output = 'world_place_source_01.json' if world_places else 'map_source_01.json'
    with (OUT / output).open('x', encoding='utf-8') as dest:
        json.dump({'tables': tables}, dest, ensure_ascii=False, indent=2)
    print(json.dumps({key: row['status'] for key, row in tables.items()}))


def self_test():
    assert tile(2750, -750) == '05_01'
    assert tile(2500, -500) == '05_01'
    assert tile(2999.99, -999.99) == '05_01'
    assert tile(3000, -1000) == '06_02'
    assert tile(-1, -500) is None
    assert tile(2500, float('nan')) is None
    print('Terrain tile boundary checks passed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choices = parser.add_mutually_exclusive_group(required=True)
    choices.add_argument('--capture', action='store_true')
    choices.add_argument('--world-places', action='store_true')
    choices.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.capture or args.world_places:
        capture(args.world_places)
    else:
        self_test()


if __name__ == '__main__':
    main()
