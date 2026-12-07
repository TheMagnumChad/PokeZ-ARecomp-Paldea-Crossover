"""Project exact cached Violet time-of-day and weather source owners for the opening route."""

import json
import re

from G_species_asset_census import violet_owners
from O_catalogue import read_pinned
from O_closed_anchors import write_private


ROOMS = {
    'academy_lobby': 'field_graphic/indoor_shieldmap/indoor_shieldmap/env_a_sch_entrance01.trlgt',
    'academy_lobby_fel': 'env/fel/fel_a_sch_entrance01/fel_a_sch_entrance01.trlgt',
    'academy_lobby_lamp_only': 'env/fel/fel_a_sch_entrance01_lamp_only/fel_a_sch_entrance01_lamp_only.trlgt',
    'cabo_poco_indoor_i02': 'field_graphic/indoor_shieldmap/indoor_shieldmap/env_a_t01_i02.trlgt',
    'cabo_poco_bedroom_fel_candidate': 'env/fel/fel_t01_i01/fel_t01_i01.trlgt',
}
SELECTORS = {
    'world/scene/parts/field/main/field_0/field_main/resident_env_/resident_env_0.trscn',
    'world/scene/parts/field/main/field_0/field_main/resident_env_/resident_env_1.trscn',
    'world/scene/parts/env/field_env/env_area02_streaming_l_/env_area02_streaming_l_0.trscn',
    'world/scene/parts/env/field_env/env_area02_streaming_l_/env_area02_streaming_l_1.trscn',
    'env/fel/fel_objects_un_lighthouse01/fel_objects_un_lighthouse01.trlgt',
}


def tile_path(key):
    return f'field_graphic/terrain_env/env/ter_{key}.trlgt'


def build():
    route = read_pinned('chatgpt/O/tile_catalogue_01.json',
                        '755d54744da00360d88aa2677ee408e9b30807c77f6c5b688d2910af1b8bcbf2')
    anchor_tiles = {row['tile'] for row in route['anchors']}
    if anchor_tiles != {'05_01', '04_02'}:
        raise ValueError('Task O opening anchor tiles changed')
    neighboring_tiles = {'04_01', '04_03', '04_04', '05_02', '05_03', '05_04'}
    directory = read_pinned('w9/W9-violet-pack-names-01.json',
                             '2cfcaa13a8f442aed3d387b1664c6e6679e9bd550c612b3a0940b959e80d4366')
    weather_pattern = re.compile(r'arc/envoffset(weather_.*)\1\.trlgt\.trpak')
    weather = {f'env/offset/{match[1]}/{match[1]}.trlgt' for name, _, _ in directory
               if (match := weather_pattern.fullmatch(name))}
    expected = set(ROOMS.values()) | SELECTORS | weather | {tile_path(key) for key in anchor_tiles | neighboring_tiles}
    owners = violet_owners(expected)
    if set(owners) != expected or not all(len(items) == 1 for items in owners.values()) or len(weather) != 21:
        raise ValueError('Exact opening-light directory coverage changed')
    extents = {name: [offset, size] for name, offset, size in directory}

    def record(path):
        owner, = owners[path]
        return {'path': path, 'owner': owner, 'owner_extent': extents[owner]}

    return {'opening_anchor_tiles': {key: record(tile_path(key)) for key in sorted(anchor_tiles)},
            'neighboring_staged_terrain': {key: record(tile_path(key)) for key in sorted(neighboring_tiles)},
            'interiors': {key: record(path) for key, path in ROOMS.items()},
            'scene_selector_and_lighthouse_leads': [record(path) for path in sorted(SELECTORS)],
            'unresolved_resident_child_path': 'world/scene/parts/field/world_resident/outdoor_resident_/outdoor_resident.trscn',
            'stock_weather_offsets': [record(path) for path in sorted(weather)],
            'unresolved_field_anchor_names': route['unlocated_opening_route'],
            'lighting_curves': None, 'weather_and_clock_runtime_join': None,
            'source_encounter_phase_roles': ['morning', 'noon', 'evening', 'night']}


if __name__ == '__main__':
    data = build()
    print(json.dumps({'tile_files': len(data['opening_anchor_tiles']) + len(data['neighboring_staged_terrain']),
                      'room_files': len(data['interiors']), 'weather_files': len(data['stock_weather_offsets']),
                      'sha256': write_private('T', 'opening_lighting_02.json', data)}))
