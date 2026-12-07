"""Stage withheld Travel Spots row plans from signed Violet landings, without mounting them."""

from hashlib import sha256
import json
from math import isfinite
import re
from struct import pack

from O_catalogue import read_pinned
from O_closed_anchors import write_private
from O_tile_places import tile


SLUGS = {'Poco Path Lighthouse': 'poco_lighthouse', 'Mesagoza South': 'mesagoza_south'}
JUMP = 'world/ik_data/field/area_jump/field_area_jump_point/field_area_jump_point_array.bin'
BUILDING = 'world/exl/map_building_data/map_building_data/map_building_data.bin'


def fly_candidate(anchor):
    if anchor['kind'] != 'fly_landing' or anchor['region'] != 'paldea':
        raise ValueError('Expected a retained Paldea Fly landing')
    slug = SLUGS[anchor['name']]
    xyz = anchor['xyz']
    if len(xyz) != 3 or not all(type(x) in (float, int) and isfinite(x) and abs(x) < 100_000 for x in xyz):
        raise ValueError('Invalid original Fly coordinates')
    if tile(xyz[0], xyz[2]) != anchor['tile']:
        raise ValueError('Violet point does not match its retained terrain tile')
    point = 'p1_fly_' + slug
    label = 'PLACENAME_' + point
    return {
        'name': anchor['name'], 'terrain_tile': anchor['tile'], 'source_xyz': xyz, 'source_receipt': anchor['receipt'],
        'jump_point': {'detail_slot_0_key': point, 'detail_slot_1_area': None,
                       'detail_slot_2_native_xyz': None, 'source_xyz_f32_sha256': sha256(pack('<3f', *xyz)).hexdigest(),
                       'template': 'original_Gare_jump_row_6'},
        'map_building': {'template': 'original_Gare_map_building_row_4',
                         'replace_string_slots': {'2': label, '4': label, '9': point},
                         'icon_and_placement': None},
        'localized_place_name': None, 'violet_unlock_flag': None, 'active': False,
        'missing': ['committed_target_area_and_supported_spawn', 'point_specific_unlock',
                    'native_marker_placement_and_style', 'place_name_message_registration'],
    }


def build():
    source = read_pinned('chatgpt/O/tile_catalogue_01.json',
                         '755d54744da00360d88aa2677ee408e9b30807c77f6c5b688d2910af1b8bcbf2')
    flags = read_pinned('claude2/W7-violet-flag-inventory-01.json',
                        'c3d37c120e1f41a37e17a5e5b2058456ca3dee9ec216d211f03801ff95377e46')
    candidates = [fly_candidate(anchor) for anchor in source['anchors'] if anchor['kind'] == 'fly_landing']
    point_keys = {row['jump_point']['detail_slot_0_key'] for row in candidates}
    flag_list = sorted(x for x in flags['names'] if re.fullmatch(r'FSYS_YMAP_FLY_[A-Z0-9_]+', x))
    if set(SLUGS) != {row['name'] for row in candidates} or len(point_keys) != 2 or len(flag_list) != 65:
        raise ValueError('Admitted Fly controls or flag inventory changed')
    return {'jump_path': JUMP, 'stock_jump_rows': 83, 'map_building_path': BUILDING, 'stock_map_building_rows': 195,
            'entries': candidates, 'unjoined_source_flag_names': flag_list,
            'visited_marker_and_warp_links': None, 'mount_ready': False}


if __name__ == '__main__':
    result = build()
    print(json.dumps({'draft_rows': len(result['entries']), 'unjoined_flag_names': len(result['unjoined_source_flag_names']),
                      'active': sum(row['active'] for row in result['entries']),
                      'sha256': write_private('P', 'travel_rows_01.json', result)}))
