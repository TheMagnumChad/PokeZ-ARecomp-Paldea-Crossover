"""Verify the proposed Levincia source selection and the regional DLC roots."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from O_closed_anchors import write_private
from W4_area_import import resolve, tile_paths
from W4_city import scene_path, static_roots
from W4_scene_objects import objects
from probe_world_resources import _Budget
import violet_scene_compose as compose


def build():
    patch = Path(__file__).with_name('Y_w4_city.diff').read_text(encoding='utf-8')
    sections = re.findall(r"^\+\s+'(town_c03_\d+_field_streaming_[lms])',$", patch, re.M)
    umbrella = [f'town_c03_field_streaming_{size}' for size in 'lms']
    cities = {scene_path(scene): scene for scene in [*umbrella, *sections]}
    fields = {}
    for region, index in (('kitakami', 1), ('blueberry', 2)):
        root = f'world/scene/parts/field/main/field_{index}/field_main'
        fields[region] = [f'{root}_/field_main_0.trscn',
                          f'{root}/resident_event_/resident_event_0.trscn',
                          f'{root}/resident_env_/resident_env_0.trscn',
                          *(f'{root}/resident_event/{leaf}_/{leaf}_0.trscn'
                            for leaf in ('resident_area_collision', 'resident_map_change'))]
    terrain = {tile_paths(tile)['root']: tile for tile in ('20_03', '21_03', '99_98', '99_99')}
    paths = [*cities, *(path for paths in fields.values() for path in paths), *terrain]
    sources = resolve(paths, seconds=16, limit=16 << 20)
    compose.OBJECT_LIMIT, compose.NODE_LIMIT = 8192, 65536
    result = {}
    for path in paths:
        owner, data, refusal = sources[path]
        if refusal or data is None:
            raise ValueError(f'Original area member unavailable: {path}')
        row = {'path': path, 'pack': owner, 'bytes': len(data), 'sha256': sha256(data).hexdigest()}
        if path in cities:
            filtered, total, kept = static_roots(data, _Budget())
            tiles = Counter()
            for obj in objects(filtered) if filtered is not None else []:
                if obj['depth'] == 0 and obj.get('position') and any(obj['position']):
                    x, _, z = obj['position']
                    tiles[f'{int(x//500):02}_{int(-z//500):02}'] += 1
            row.update(total_roots=total, static_roots=kept, static_positioned_tiles=dict(tiles))
        elif path not in terrain:
            nodes = [obj for obj in objects(data) if obj['depth'] == 0]
            row.update(root_kinds=dict(Counter(obj['type'] for obj in nodes)),
                       root_names=[obj['name'] for obj in nodes if obj.get('name')])
        result[path] = row
    scene_rows = {name: result[path] for path, name in cities.items()}
    if (len(sections) != 7 or any(scene_rows[name]['total_roots'] for name in umbrella)
            or sum(scene_rows[name]['static_roots'] for name in sections) != 165
            or {tile for name in sections for tile in scene_rows[name]['static_positioned_tiles']}
            != {'08_04', '08_05'}):
        raise ValueError('Levincia donor census diverged')
    return {'levincia': scene_rows, 'dlc_fields': {region: [result[path] for path in paths]
                                                 for region, paths in fields.items()},
            'dlc_terrain_root_candidates': {tile: result[path] for path, tile in terrain.items()},
            'dlc_streaming_scene_names': None}


if __name__ == '__main__':
    result = build()
    print(json.dumps({'levincia_static_roots': 165, 'verified_dlc_fields': list(result['dlc_fields']),
                      'sha256': write_private('Y', 'place_sources_01.json', result)}))
